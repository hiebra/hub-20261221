---
title: "Adquisición de conexiones"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, getconnection, connection-timeout, connection-pool]
aliases: [getConnection, préstamo de conexiones, connectionTimeout, aliveBypassWindowMs]
summary: "Qué ocurre dentro de HikariPool.getConnection(): bloqueo de suspensión, préstamo del ConcurrentBag, descarte de entradas expulsadas o muertas, ventana de 500 ms sin validación y la SQLTransientConnectionException al agotar connectionTimeout."
---

# Adquisición de conexiones

> `getConnection()` es el camino caliente del pool. Pide una entrada al [[concurrentbag|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)) con un plazo igual a `connectionTimeout`, descarta las que están marcadas para expulsión o no superan la validación, y envuelve la primera válida en un `ProxyConnection`. Si el plazo se agota lanza `SQLTransientConnectionException`.

## Entrada por `HikariDataSource`

`HikariDataSource.getConnection()`:

1. Si el datasource está cerrado lanza `SQLException("HikariDataSource … has been closed.")`.
2. Si existe `fastPathPool` (pool creado en el constructor con `HikariConfig`) delega directamente, sin leer el campo volátil.
3. Si no, inicializa el pool de forma perezosa con *double-checked locking* sobre el campo volátil `pool` (ver [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md))).

`getConnection(String username, String password)` lanza siempre `SQLFeatureNotSupportedException`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java`

## `HikariPool.getConnection(hardTimeout)`

`getConnection()` sin argumentos usa el campo `connectionTimeout` del pool (refrescado por el HouseKeeper desde la configuración). El algoritmo, en `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`:

1. `suspendResumeLock.acquire()`. **El reloj del timeout arranca después** de adquirirlo (`startTime = currentTime()`), así que el tiempo bloqueado por una [[suspension-del-pool|suspensión del pool]] ([suspensión del pool](../concepts/suspension-del-pool.md)) no cuenta.
2. Bucle `do … while (timeout > 0)`:
   - `connectionBag.borrow(timeout, MILLISECONDS)`; si devuelve `null`, sale del bucle (timeout).
   - Si la entrada está marcada como expulsada (`isMarkedEvicted()`), **o** lleva más de `aliveBypassWindowMs` sin usarse y `isConnectionDead()` da `true`, se cierra con el motivo `(connection was evicted)` o `(connection is dead)` y se recalcula `timeout = hardTimeout - elapsedMillis(startTime)`.
   - En caso contrario: se registran las métricas de préstamo (que además fijan `poolEntry.lastBorrowed`), se llama a `connection.beginRequest()` si están activados los *request boundaries*, y se devuelve `poolEntry.createProxyConnection(leakTaskFactory.schedule(poolEntry))`.
3. Si el bucle termina sin conexión: `recordBorrowTimeoutStats` y `throw createTimeoutException(startTime)`.
4. `InterruptedException` → se restaura el flag de interrupción y se lanza `SQLException("<pool> - Interrupted during connection acquisition")`.
5. `finally`: `suspendResumeLock.release()`.

### Ventana sin validación

`aliveBypassWindowMs` vale 500 ms por defecto y se cambia con la propiedad de sistema `com.zaxxer.hikari.aliveBypassWindowMs`. Una conexión devuelta hace menos de ese tiempo (`lastAccessed`) se entrega sin validar. El detalle de `isConnectionDead()` está en [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)).

### Request boundaries

Si la propiedad de sistema `com.zaxxer.hikari.enableRequestBoundaries` es `true`, el pool llama a `Connection.beginRequest()` al prestar y a `Connection.endRequest()` al reciclar. Un fallo en cualquiera de las dos solo genera un aviso en el log.

## La excepción de timeout

`createTimeoutException()` registra el estado del pool en *debug* (`Timeout failure`), incrementa la métrica de timeouts y construye:

```
SQLTransientConnectionException:
<poolName> - Connection is not available, request timed out after <N>ms (total=…, active=…, idle=…, waiting=…)
```

Si el último fallo de creación de conexión (`lastConnectionFailure`) es una `SQLException`, se copian su `SQLState` y su código de error, se usa como causa y se encadena también con `setNextException`.

## Devolución

El camino inverso (`ProxyConnection.close()` → `PoolEntry.recycle()` → `HikariPool.recycle()`):

- `PoolEntry.recycle()` actualiza `lastAccessed` y delega en el pool solo si la conexión no es `null`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolEntry.java`
- `HikariPool.recycle()` registra el tiempo de uso; si la entrada está marcada como expulsada la cierra, y si no llama a `endRequest()` (si procede) y a `connectionBag.requite()`.

## Expulsión por la aplicación

`HikariDataSource.evictConnection(connection)` solo actúa si el pool existe, no está cerrado y el nombre de la clase de la conexión empieza por `com.zaxxer.hikari`. `HikariPool.evictConnection()` cancela la tarea de fugas y hace una expulsión suave con el motivo `(connection evicted by user)`; se trata al llamante como propietario si la conexión aún no está cerrada, por lo que se cierra inmediatamente. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java`

## See Also

- [[concurrentbag|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)) — el `borrow()`/`requite()` subyacente
- [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)) — `isConnectionDead()`
- [[suspension-del-pool|Suspensión del pool]] ([Suspensión del pool](../concepts/suspension-del-pool.md)) — el bloqueo previo al préstamo
- [[deteccion-de-fugas|Detección de fugas]] ([Detección de fugas](../concepts/deteccion-de-fugas.md)) — la tarea que acompaña a cada préstamo
- [[proxies-jdbc|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) — lo que se devuelve y cómo se cierra
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — inicialización perezosa
- [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)) — de dónde sale `lastConnectionFailure`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general
- [[clocksource|ClockSource]] ([ClockSource](../concepts/clocksource.md)) — el reloj con el que se mide el timeout
- [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)) — métricas de espera, uso y timeout

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
