---
title: "JMX y cambios en caliente"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, jmx, mbeans, runtime-configuration]
aliases: [HikariConfigMXBean, HikariPoolMXBean, registerMbeans, MBeans, cambios en ejecución]
summary: "Los dos MXBeans de HikariCP: HikariConfigMXBean (once valores modificables con el pool en marcha) y HikariPoolMXBean (contadores y operaciones). Explica los ObjectName, cuándo surte efecto cada cambio y qué setters no pasan por la validación."
---

# JMX y cambios en caliente

> HikariCP expone dos interfaces de gestión. `HikariConfigMXBean` permite cambiar un conjunto reducido de parámetros con el pool en marcha; `HikariPoolMXBean` da contadores y operaciones de control. Ambas se pueden usar por JMX (si `registerMbeans` es `true`) o directamente en código mediante `HikariDataSource.getHikariConfigMXBean()` y `getHikariPoolMXBean()`, sin registrar nada.

## Registro

`PoolBase.handleMBeans(pool, register)` no hace nada si `registerMbeans` es `false` (valor por defecto). Se llama al construir el pool y en el `finally` del apagado. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`

| Propiedad de sistema `hikaricp.jmx.register2.0` | `ObjectName` de configuración | `ObjectName` del pool |
|---|---|---|
| no definida (o distinta de `true`) | `com.zaxxer.hikari:type=PoolConfig (<poolName>)` | `com.zaxxer.hikari:type=Pool (<poolName>)` |
| `true` | `com.zaxxer.hikari:type=PoolConfig,name=<poolName>` | `com.zaxxer.hikari:type=Pool,name=<poolName>` |

- El objeto registrado como configuración es el propio `HikariConfig` (en la práctica, el `HikariDataSource`); el del pool es el `HikariPool`.
- Si el nombre de configuración ya está registrado, se registra el error `JMX name (<poolName>) is already registered.` y no se registra ninguno de los dos.
- Cualquier excepción solo produce un aviso (`Failed to register/unregister management beans.`).
- `validate()` rechaza un `poolName` que contenga `:` cuando `registerMbeans` está activo. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`

## `HikariConfigMXBean`

Interfaz en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariConfigMXBean.java`; los campos correspondientes de `HikariConfig` son `volatile`.

| Propiedad | Validación en el *setter* | Cuándo surte efecto |
|-----------|---------------------------|---------------------|
| `connectionTimeout` | `0` → `Integer.MAX_VALUE`; menor que el suelo (250 ms) → `IllegalArgumentException` | Siguiente ciclo del HouseKeeper (copia el valor al pool) |
| `validationTimeout` | Menor que el suelo → `IllegalArgumentException` | Siguiente ciclo del HouseKeeper |
| `leakDetectionThreshold` | Ninguna | Siguiente ciclo del HouseKeeper; préstamos posteriores |
| `catalog` | Ninguna | Siguiente ciclo del HouseKeeper, solo si no es `null` y cambió; afecta a conexiones nuevas y a la restauración de estado |
| `idleTimeout` | Negativo → `IllegalArgumentException` | Siguiente ciclo del HouseKeeper (lo lee directamente de la configuración) |
| `minimumIdle` | Negativo → `IllegalArgumentException` | Inmediato: se lee en cada `fillPool()` y `shouldContinueCreating()` |
| `maximumPoolSize` | Menor que 1 → `IllegalArgumentException` | Inmediato para la creación; no cierra conexiones sobrantes por sí mismo |
| `maxLifetime` | Ninguna | Solo conexiones creadas después |
| `username`, `password`, `credentials` | Ninguna | Conexiones creadas después |
| `poolName` | Solo lectura | — |

El HouseKeeper se ejecuta cada 20 s por defecto (ver [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md))). `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`

**Los cambios en caliente no pasan por `validateNumerics()`**: las reglas cruzadas de `validate()` (por ejemplo `minimumIdle <= maximumPoolSize`, `maxLifetime >= 30 s` o los límites de `leakDetectionThreshold`) solo se aplican al arrancar (`hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`). En el arranque, `minimumIdle > maximumPoolSize` hace que `validate()` lance `IllegalStateException("<pool> - minimumIdle cannot be greater than maximumPoolSize")`; tras un cambio por JMX, en cambio, es posible dejar `minimumIdle` por encima de `maximumPoolSize` sin error; `fillPool()` sigue limitado por `getTotalConnections() < maximumPoolSize`.

Dos límites del tamaño de las colas: `addConnectionExecutor` y `closeConnectionExecutor` se crean con capacidad igual al `maximumPoolSize` **inicial** y no se redimensionan al cambiar el valor.

Para que las conexiones existentes adopten credenciales, catálogo o `maxLifetime` nuevos hay que retirarlas, por ejemplo con `softEvictConnections()`.

## `HikariPoolMXBean`

Interfaz en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariPoolMXBean.java`, implementada por `HikariPool`:

| Operación | Implementación |
|-----------|----------------|
| `getIdleConnections()` | `connectionBag.getCount(STATE_NOT_IN_USE)` |
| `getActiveConnections()` | `connectionBag.getCount(STATE_IN_USE)` |
| `getTotalConnections()` | `connectionBag.size()` |
| `getThreadsAwaitingConnection()` | `connectionBag.getWaitingThreadCount()` |
| `softEvictConnections()` | Cierra las ociosas y marca las prestadas para cerrarlas al devolverlas |
| `suspendPool()` / `resumePool()` | Ver [[suspension-del-pool\|Suspensión del pool]] ([Suspensión del pool](../concepts/suspension-del-pool.md)) |

Los contadores se calculan recorriendo la lista compartida en el momento de la llamada, sin bloqueo, así que `idle + active` puede no coincidir exactamente con `total` bajo carga (las entradas reservadas no cuentan en ninguno de los dos).

## Línea de estado en el log

`logPoolState()` escribe en *debug*: `<pool> - <prefijo>stats (total=<t>/<maximumPoolSize>, idle=<i>/<minimumIdle>, active=<a>, waiting=<w>)`. Los prefijos indican el momento: `Before cleanup`, `After  cleanup`, `Pool`, `After adding`, `Connection not added,`, `Timeout failure`, `Before shutdown`, `After  shutdown`.

## See Also

- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — quién propaga los cambios
- [[suspension-del-pool|Suspensión del pool]] ([Suspensión del pool](../concepts/suspension-del-pool.md)) — `suspendPool()`/`resumePool()`
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — sellado de la configuración
- [[origen-de-datos-y-credenciales|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) — rotación de credenciales
- [[deteccion-de-fugas|Detección de fugas]] ([Detección de fugas](../concepts/deteccion-de-fugas.md)) — umbral modificable
- [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)) — la otra vía de observación
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — columna "en caliente"
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
