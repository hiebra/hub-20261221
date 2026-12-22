---
title: "Creación de conexiones y llenado del pool"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, connection-pool, pool-sizing, backoff]
aliases: [PoolEntryCreator, fillPool, createPoolEntry, minimumIdle, maximumPoolSize, connection-adder]
summary: "Cómo crece el pool: fillPool() y addBagItem() encolan PoolEntryCreator en un ejecutor de un solo hilo; cada creador reintenta con backoff exponencial de 10 ms a 5 s, y cada conexión nueva recibe sus tareas de maxLifetime (con varianza aleatoria) y keepalive."
---

# Creación de conexiones y llenado del pool

> Todas las conexiones se crean de forma asíncrona en `addConnectionExecutor`, un ejecutor de un único hilo (`<poolName>:connection-adder`). Dos disparadores encolan trabajo en él: `fillPool()`, que mantiene `minimumIdle`, y `addBagItem()`, que responde a hilos esperando en el [[concurrentbag|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)). Todo el código está en `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java` salvo donde se indique.

## Disparadores

| Disparador | Cuándo | Qué encola |
|------------|--------|------------|
| `fillPool(true)` | Al final de cada ciclo del HouseKeeper | `postFillPoolEntryCreator` (prefijo de log `"After adding "`) |
| `fillPool(false)` | Tras cerrar cualquier conexión (si el pool está en `POOL_NORMAL`) y en `resumePool()` | `poolEntryCreator` |
| `addBagItem(waiting)` | Desde `ConcurrentBag.borrow()`, y tras una expulsión por `maxLifetime` o un keepalive fallido | `poolEntryCreator`, solo si `waiting > addConnectionExecutor.getQueue().size()` |

`fillPool()` es `synchronized` y solo actúa si `getTotalConnections() < maximumPoolSize && idle < minimumIdle`; en ese caso encola `minimumIdle - idle` creadores.

La cola del ejecutor tiene capacidad `maximumPoolSize` y su política de rechazo es `CustomDiscardPolicy`, cuyo `rejectedExecution` está vacío: las peticiones sobrantes se descartan sin error. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/UtilityElf.java`

## `PoolEntryCreator.call()`

Cada creador intenta añadir **una** conexión:

```
backoffMs = 10
mientras shouldContinueCreating():
    poolEntry = createPoolEntry()
    si poolEntry != null:
        connectionBag.add(poolEntry); dormir 30 ms; salir
    si no:
        dormir backoffMs
        backoffMs = min(5000, backoffMs * 2)
```

`shouldContinueCreating()` (sincronizado) exige a la vez:

- `poolState == POOL_NORMAL`,
- que el hilo no esté interrumpido,
- `getTotalConnections() < maximumPoolSize`,
- y `getIdleConnections() < minimumIdle` **o** `waitingThreadCount > getIdleConnections()`.

El creador devuelve siempre `Boolean.FALSE`. Al terminar registra el estado del pool en *debug* (`"After adding "` o `"Connection not added, "`).

## `createPoolEntry()`

1. `newPoolEntry(getTotalConnections() == 0)` crea y prepara la conexión física (ver [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md))). El argumento indica si el pool está vacío, lo que afecta al registro de errores.
2. **Fin de vida.** Si `maxLifetime > 0`, programa un `MaxLifetimeTask` a `maxLifetime - variance` ms, con `variance = random(0, maxLifetime / lifeTimeVarianceFactor)` cuando `maxLifetime > 10 000` ms (0 en otro caso).
3. **Keepalive.** Si `keepaliveTime > 0`, programa un `KeepaliveTask` con `scheduleWithFixedDelay` cada `keepaliveTime - random(0, keepaliveTime / 5)` ms (hasta un 20 % menos).
4. Cualquier excepción se registra en *debug* (solo si el pool está en `POOL_NORMAL`, para no inundar el log durante el apagado) y el método devuelve `null`.

`lifeTimeVarianceFactor` sale de la propiedad de sistema `com.zaxxer.hikari.lifeTimeVarianceFactor` (por defecto 4) acotada a `[2, 40]`: la varianza máxima es `100 / factor` %, es decir, 25 % por defecto, entre 2,5 % y 50 %. La varianza evita que todas las conexiones creadas a la vez caduquen a la vez.

Las tareas se guardan en la entrada con `setFutureEol()` y `setKeepalive()`, y `PoolEntry.close()` las cancela. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolEntry.java`

## Creación física y registro de fallos

`PoolBase.newConnection(isEmptyPool)`:

- Obtiene credenciales y llama a `dataSource.getConnection()` si el usuario es `null`, o a `getConnection(username, password)` en otro caso. Un resultado `null` se convierte en `SQLTransientConnectionException("DataSource returned null unexpectedly")`.
- Tras `setupConnection()` con éxito limpia `lastConnectionFailure` y `connectionFailureTimestamp`.
- Si falla: guarda el instante del primer fallo (`compareAndSet(0, start)`); si el pool está vacío y los fallos duran **más de 1 minuto**, emite el aviso `Pool is empty, failed to create/setup connection` y reinicia el contador. Cierra la conexión a medio preparar, guarda la excepción en `lastConnectionFailure` y la relanza.
- En el `finally` registra la métrica de tiempo de creación (también para los intentos fallidos), salvo durante la comprobación *fail-fast*, cuando el *tracker* aún es `null`.

`hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`

`lastConnectionFailure` es lo que después aparece como causa de la excepción de timeout de [[adquisicion-de-conexiones|adquisición]] ([adquisición](../concepts/adquisicion-de-conexiones.md)).

## Llenado bloqueante al arrancar

Con la propiedad de sistema `com.zaxxer.hikari.blockUntilFilled=true` **y** `initializationFailTimeout > 1`, el constructor del pool sube temporalmente el ejecutor de creación a `min(16, availableProcessors)` hilos y espera, en pasos de 100 ms, a que `getTotalConnections() >= minimumIdle` o a que transcurra `initializationFailTimeout`; después lo devuelve a 1 hilo.

## See Also

- [[concurrentbag|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)) — `add()` y el callback `addBagItem`
- [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)) — `setupConnection()`
- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — qué hacen `MaxLifetimeTask` y `KeepaliveTask`
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — la primera conexión
- [[origen-de-datos-y-credenciales|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) — el `DataSource` que se invoca
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — `minimumIdle`, `maximumPoolSize`, `maxLifetime`, `keepaliveTime`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general
- [[suspension-del-pool|Suspensión del pool]] ([Suspensión del pool](../concepts/suspension-del-pool.md)) — la creación se detiene mientras el pool está suspendido
- [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)) — el consumidor que dispara `addBagItem`
- [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)) — métrica de tiempo de creación

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
