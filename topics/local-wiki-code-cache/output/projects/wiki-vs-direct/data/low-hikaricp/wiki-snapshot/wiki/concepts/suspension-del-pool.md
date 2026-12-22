---
title: "Suspensión del pool"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, suspend-resume, semaphore, jmx]
aliases: [SuspendResumeLock, allowPoolSuspension, suspendPool, resumePool, FAUX_LOCK, throwIfSuspended]
summary: "Con allowPoolSuspension activado, suspendPool() acapara los 10 000 permisos de un semáforo justo y bloquea todas las llamadas nuevas a getConnection() hasta resumePool(). Sin la opción se usa un bloqueo vacío sin coste."
---

# Suspensión del pool

> La suspensión permite pausar la entrega de conexiones sin cerrar el pool, por ejemplo para cambiar credenciales o conmutar a otra base de datos. Las conexiones ya prestadas no se ven afectadas; las llamadas nuevas a `getConnection()` se quedan bloqueadas hasta que se reanuda.

## `SuspendResumeLock`

En `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/SuspendResumeLock.java`:

- Un `Semaphore` **justo** con `MAX_PERMITS = 10000` permisos.
- `acquire()`: intenta `tryAcquire()`; si no hay permiso y la propiedad de sistema `com.zaxxer.hikari.throwIfSuspended` es `true`, lanza `SQLTransientException("The pool is currently suspended and configured to throw exceptions upon acquisition")`; si no, espera con `acquireUninterruptibly()`.
- `release()`: devuelve un permiso.
- `suspend()`: `acquireUninterruptibly(MAX_PERMITS)` — espera a que todos los `getConnection()` en curso suelten su permiso y se queda con todos.
- `resume()`: `release(MAX_PERMITS)`.

`FAUX_LOCK` es una instancia sin semáforo cuyos cuatro métodos están vacíos. `HikariPool` la usa cuando `allowPoolSuspension` es `false` (valor por defecto), de modo que el camino caliente no paga nada por una función desactivada. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`

## En `HikariPool`

- `getConnection()` hace `suspendResumeLock.acquire()` al entrar y `release()` en el `finally`. El permiso se mantiene solo durante la **adquisición**, no mientras la aplicación usa la conexión. El cronómetro de `connectionTimeout` empieza después de adquirir el permiso, así que el tiempo de suspensión no consume el timeout.
- `suspendPool()` (sincronizado): si el bloqueo es `FAUX_LOCK` lanza `IllegalStateException("<pool> - is not suspendable")`; si el pool no está ya suspendido, llama a `suspend()` y pone `poolState = POOL_SUSPENDED`.
- `resumePool()` (sincronizado): si el estado es `POOL_SUSPENDED`, lo pasa a `POOL_NORMAL`, llama a `fillPool(false)` y después a `resume()`.

Ambos métodos forman parte de `HikariPoolMXBean`, por lo que se pueden invocar por JMX o a través de `HikariDataSource.getHikariPoolMXBean()`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariPoolMXBean.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java`

## Efectos secundarios durante la suspensión

- Los creadores de conexiones no trabajan: `shouldContinueCreating()` exige `POOL_NORMAL`.
- Los cierres de conexión no rellenan el pool (`closeConnection()` solo llama a `fillPool` en `POOL_NORMAL`).
- El HouseKeeper, las tareas de `maxLifetime` y los keepalive siguen ejecutándose, de modo que las conexiones pueden seguir retirándose.
- `HikariDataSource.isRunning()` devuelve `false`.

Combinando estas piezas se puede hacer la secuencia `suspendPool()` → cambiar credenciales con `HikariConfigMXBean` → `softEvictConnections()` → `resumePool()`. (Es una inferencia a partir de las operaciones disponibles; el código no prescribe ese procedimiento.)

## Discrepancia entre Javadoc y código

El Javadoc de `HikariPoolMXBean.suspendPool()` dice que el método "no tiene efecto" si `allowPoolSuspension` no está activado y que los hilos quedan bloqueados "sin timeout". El código, en cambio, lanza `IllegalStateException` en ese caso; `resumePool()` sí es inocuo porque el estado nunca llega a `POOL_SUSPENDED`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariPoolMXBean.java`, `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`

## See Also

- [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)) — dónde se toma y se suelta el permiso
- [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) — `HikariPoolMXBean` y cambio de credenciales
- [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)) — condiciones de `shouldContinueCreating()`
- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — `softEvictConnections()`
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — `allowPoolSuspension`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
