---
title: "Apagado del pool"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, shutdown, apagado, connection-pool]
aliases: [shutdown, close, connection-assassinator, abortActiveConnections]
summary: "Secuencia de HikariPool.shutdown(): cambio de estado, cancelación del HouseKeeper, expulsión suave, parada de los ejecutores y aborto de las conexiones en uso con Connection.abort() durante un máximo de 10 segundos."
---

# Apagado del pool

> `HikariDataSource.close()` es idempotente y delega en `HikariPool.shutdown()`, que primero deja de aceptar trabajo, después intenta cerrar todas las conexiones —abortando las que siguen prestadas— durante un máximo de 10 s, y finalmente desregistra MBeans y métricas.

## `HikariDataSource.close()`

- `isShutdown.getAndSet(true)`: la segunda llamada no hace nada.
- Si el pool existe: registra `Shutdown initiated...`, llama a `shutdown()` y registra `Shutdown completed.`
- Una `InterruptedException` se registra como aviso y se restaura el flag de interrupción.
- `isClosed()` devuelve ese mismo flag; tras cerrar, `getConnection()` lanza `SQLException`.

`hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java`

## `HikariPool.shutdown()` paso a paso

El método es `synchronized`. Todo en `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`:

1. `poolState = POOL_SHUTDOWN`. Los creadores de conexiones dejan de trabajar y los cierres ya no rellenan el pool.
2. Si `addConnectionExecutor` es `null` (el pool no llegó a arrancar), termina.
3. Registra el estado (`Before shutdown`).
4. Cancela la tarea HouseKeeper (`cancel(false)`).
5. `softEvictConnections()`: cierra las ociosas y marca las prestadas.
6. `addConnectionExecutor.shutdown()` y espera `getLoginTimeout()` segundos; si no termina, aviso `Timed-out waiting for add connection executor to shutdown`. `getLoginTimeout()` devuelve el del datasource subyacente, o 5 s si no hay datasource o falla la consulta. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`
7. Destruye el ejecutor de mantenimiento con `shutdownNow()`, **solo si lo creó el pool** (no si se configuró `scheduledExecutor`).
8. `connectionBag.close()`.
9. Crea un ejecutor `<poolName>:connection-assassinator` y repite, mientras queden conexiones y no hayan pasado **10 s**:
   - `abortActiveConnections()`: para cada entrada `STATE_IN_USE`, `poolEntry.close()` y `connection.abort(assassinExecutor)`; si `abort` lanza cualquier `Throwable`, cierre directo con `(connection aborted during shutdown)`. En el `finally` quita la entrada del bag.
   - `softEvictConnections()`.
10. Apaga el ejecutor asesino y espera hasta 10 s.
11. `shutdownNetworkTimeoutExecutor()` (hace `shutdownNow()` si es un `ThreadPoolExecutor`) y `closeConnectionExecutor.shutdown()`, esperando hasta 10 s.
12. `finally`: registra el estado (`After  shutdown`), desregistra los MBeans (`handleMBeans(this, false)`) y cierra el *tracker* de métricas.

## Efecto sobre la aplicación

Una conexión prestada durante el apagado se aborta: la conexión física se cierra por debajo del proxy. Si la aplicación llama después a `close()` sobre el proxy, las excepciones que surjan al restaurar el estado no se propagan porque la entrada ya está marcada como expulsada (`ProxyConnection.close()` solo relanza si `!poolEntry.isMarkedEvicted()`). `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyConnection.java`

## See Also

- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — el proceso inverso
- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — expulsión suave y `closeConnection()`
- [[concurrentbag|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)) — `close()` y `remove()`
- [[proxies-jdbc|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) — comportamiento de `close()` tras un aborto
- [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)) — qué elimina `metricsTracker.close()`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
