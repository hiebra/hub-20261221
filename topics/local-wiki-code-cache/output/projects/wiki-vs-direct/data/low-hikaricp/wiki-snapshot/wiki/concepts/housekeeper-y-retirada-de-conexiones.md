---
title: "HouseKeeper y retirada de conexiones"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, housekeeper, idle-timeout, max-lifetime, keepalive, eviction]
aliases: [HouseKeeper, idleTimeout, maxLifetime, keepaliveTime, soft eviction, expulsión suave, MaxLifetimeTask, KeepaliveTask]
summary: "Cómo decrece el pool: la tarea periódica HouseKeeper (cada 20 s) retira conexiones ociosas y detecta saltos de reloj; MaxLifetimeTask y KeepaliveTask actúan por conexión; todas se apoyan en la expulsión suave (marcar y cerrar cuando la conexión esté libre)."
---

# HouseKeeper y retirada de conexiones

> Las conexiones salen del pool por cinco vías: `idleTimeout` (HouseKeeper), `maxLifetime` (tarea por conexión), keepalive fallido, validación fallida al prestar y expulsión explícita. Todas terminan en `HikariPool.closeConnection()`, y casi todas pasan por la *expulsión suave*, que nunca interrumpe a quien está usando la conexión. Código en `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`.

## Expulsión suave

```java
softEvictConnection(poolEntry, reason, owner):
    poolEntry.markEvicted()
    if (owner || connectionBag.reserve(poolEntry)) { closeConnection(poolEntry, reason); return true; }
    return false
```

- Siempre marca la entrada (`evict = true`).
- Si la entrada está libre, `reserve()` la aparta y se cierra en el acto.
- Si está prestada, `reserve()` falla y solo queda marcada: se cerrará cuando la aplicación la devuelva (`recycle()` la cierra con `(connection was evicted)`) o, como red de seguridad, al intentar prestarla de nuevo.

`softEvictConnections()` (expuesto por JMX) aplica esto a todas las entradas con el motivo `(connection evicted)`.

## `closeConnection(poolEntry, reason)`

1. `connectionBag.remove(poolEntry)`; si devuelve `false` no hace nada más.
2. `poolEntry.close()` cancela las tareas de fin de vida y keepalive, pone `connection = null` y devuelve la conexión física. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolEntry.java`
3. En `closeConnectionExecutor`: `quietlyCloseConnection()` —que fija antes un *network timeout* de 15 s para que el cierre no se cuelgue— y, si el pool sigue en `POOL_NORMAL`, `fillPool(false)` para reponer. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`

## La tarea HouseKeeper

Se programa en el constructor con `scheduleWithFixedDelay(new HouseKeeper(), 100 ms, housekeepingPeriodMs)`. El periodo es de 20 s por defecto (`SECONDS.toMillis(20)`) y se cambia con la propiedad de sistema `com.zaxxer.hikari.housekeeping.periodMs`. En cada ejecución:

1. **Refresca valores modificables por JMX**: `connectionTimeout`, `validationTimeout`, el umbral de detección de fugas y, si cambió y no es `null`, el `catalog` (ver [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md))).
2. **Detecta saltos de reloj** comparando con la ejecución anterior:
   - *Retroceso*: si `now + 128 ms < previous + periodo` registra `Retrograde clock change detected`, hace `softEvictConnections()` y **termina el ciclo** (128 ms es la tolerancia que el comentario del código atribuye a NTP).
   - *Avance*: si `now > previous + 1,5 × periodo` registra `Thread starvation or clock leap detected` y continúa; no expulsa nada porque un salto adelante solo acelera la retirada.
3. **Retira ociosas** solo si `idleTimeout > 0` y `minimumIdle < maximumPoolSize`:
   - toma `connectionBag.values(STATE_NOT_IN_USE)` y calcula `maxToRemove = ociosas - minimumIdle`;
   - cierra con `(connection has passed idleTimeout)` cada entrada que lleve más de `idleTimeout` sin usarse (`lastAccessed`) y que consiga `reserve()`, hasta agotar `maxToRemove`.
4. **Rellena**: `fillPool(true)`.

Cualquier excepción se registra como error (`Unexpected exception in housekeeping task`) sin detener la planificación.

Consecuencia: con un pool de tamaño fijo (`minimumIdle == maximumPoolSize`, que es el valor por defecto) `idleTimeout` no tiene efecto.

## `MaxLifetimeTask`

Tarea de un solo disparo, programada al crear la conexión a `maxLifetime` menos una varianza aleatoria (ver [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md))). Ejecuta `softEvictConnection(poolEntry, "(connection has passed maxLifetime)", false)` y, si la conexión se cerró en el acto, llama a `addBagItem(waitingThreadCount)` para reponerla si hay hilos esperando. Una conexión en uso nunca se corta: se retira al devolverla.

## `KeepaliveTask`

Tarea periódica por conexión, activa cuando `keepaliveTime > 0`:

1. `connectionBag.reserve(poolEntry)`; si la conexión está en uso, no hace nada en este ciclo.
2. Si `isConnectionDead()` → expulsión suave como propietario con `(connection is dead)` y `addBagItem(waitingThreadCount)`.
3. Si está viva → `unreserve()` y mensaje *debug* `keepalive: connection … is alive`.

La comprobación es la misma que al prestar (ver [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md))).

## Motivos de cierre que aparecen en el log

| Motivo | Origen |
|--------|--------|
| `(connection has passed idleTimeout)` | HouseKeeper |
| `(connection has passed maxLifetime)` | `MaxLifetimeTask` |
| `(connection is dead)` | Validación al prestar o keepalive |
| `(connection was evicted)` | Entrada marcada, cerrada al prestar o reciclar |
| `(connection evicted)` | `softEvictConnections()` |
| `(connection evicted by user)` | `HikariDataSource.evictConnection()` |
| `(connection is broken)` | `ProxyConnection.checkException()` |
| `(exception closing Statements during Connection.close())` | `ProxyConnection.closeStatements()` |
| `(connection aborted during shutdown)` | Apagado |
| `(initialization check complete and minimumIdle is zero)` | *Fail-fast* |

`hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyConnection.java`

## See Also

- [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)) — `fillPool()` y la programación de las tareas
- [[concurrentbag|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)) — `reserve()`, `unreserve()`, `remove()`
- [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)) — `isConnectionDead()`
- [[evaluacion-de-excepciones-sql|Evaluación de excepciones SQL]] ([Evaluación de excepciones SQL](../concepts/evaluacion-de-excepciones-sql.md)) — expulsión por conexión rota
- [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) — valores que refresca el HouseKeeper
- [[apagado-del-pool|Apagado del pool]] ([Apagado del pool](../concepts/apagado-del-pool.md)) — expulsión masiva final
- [[clocksource|ClockSource]] ([ClockSource](../concepts/clocksource.md)) — el reloj usado para detectar saltos
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — `idleTimeout`, `maxLifetime`, `keepaliveTime`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general
- [[suspension-del-pool|Suspensión del pool]] ([Suspensión del pool](../concepts/suspension-del-pool.md)) — qué sigue funcionando con el pool suspendido

- [[hikaricp-historial-de-cambios|Historial de cambios del código]] ([Historial de cambios del código](../references/hikaricp-historial-de-cambios.md)) — el periodo por defecto pasó de 30 s a 20 s

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
