---
title: "Métricas y health checks"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, metricas, micrometer, prometheus, dropwizard, health-check]
aliases: [IMetricsTracker, MetricsTrackerFactory, PoolStats, metricRegistry, healthCheckRegistry, CodahaleHealthChecker]
summary: "El SPI de métricas (MetricsTrackerFactory → IMetricsTracker + PoolStats), cuándo se registra cada evento, y los nombres exactos de las métricas en las cuatro implementaciones incluidas: Dropwizard/Codahale, Dropwizard 5, Micrometer y Prometheus (summary e histogram), más los dos health checks de Dropwizard."
---

# Métricas y health checks

> HikariCP publica dos tipos de datos: **eventos** (tiempo de adquisición, tiempo de uso, tiempo de creación, timeouts), que el pool envía a un `IMetricsTracker`, y **gauges** del estado del pool, que el *tracker* lee de un objeto `PoolStats`. Un `MetricsTrackerFactory` une ambas cosas. Hay implementaciones para Dropwizard (Codahale), Dropwizard 5, Micrometer y Prometheus.

## SPI

| Tipo | Contenido |
|------|-----------|
| `MetricsTrackerFactory` | `IMetricsTracker create(String poolName, PoolStats poolStats)` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/MetricsTrackerFactory.java` |
| `IMetricsTracker` | Métodos `default` vacíos: `recordConnectionCreatedMillis(long)`, `recordConnectionAcquiredNanos(long)`, `recordConnectionUsageMillis(long)`, `recordConnectionTimeout()`, `close()` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/IMetricsTracker.java` |
| `PoolStats` | Clase abstracta con `getTotalConnections()`, `getIdleConnections()`, `getActiveConnections()`, `getPendingThreads()`, `getMaxConnections()`, `getMinConnections()` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/PoolStats.java` |
| `MetricsTracker` | Clase vacía marcada `@Deprecated` que implementa `IMetricsTracker` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/MetricsTracker.java` |

`PoolStats` cachea: cada *getter* llama a `shouldLoad()`, que solo dispara `update()` cuando ha vencido el plazo `timeoutMs` (CAS sobre `reloadAt`). `HikariPool.getPoolStats()` lo instancia con **1 segundo**, y su `update()` copia los contadores del bag y `maximumPoolSize`/`minimumIdle` de la configuración. Los gauges, por tanto, tienen una resolución de 1 s. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`

## Cuándo se registra cada evento

`PoolBase` interpone un `IMetricsTrackerDelegate`: `MetricsTrackerDelegate` cuando hay *tracker*, `NopMetricsTrackerDelegate` (todo vacío) cuando no. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`

| Evento | Momento | Valor |
|--------|---------|-------|
| `recordConnectionAcquiredNanos` | Préstamo con éxito, **y también** cuando `getConnection()` agota el timeout | ns desde el inicio de `getConnection()` |
| `recordConnectionUsageMillis` | `HikariPool.recycle()` | ms desde `lastBorrowed` |
| `recordConnectionCreatedMillis` | `finally` de `newConnection()`, con éxito o con fallo | ms de la creación |
| `recordConnectionTimeout` | `createTimeoutException()` | contador |
| `close` | Final de `shutdown()` | — |

## Selección del *tracker*

En el constructor del pool: si hay `metricsTrackerFactory` se usa; si no, `setMetricRegistry(config.getMetricRegistry())` elige fábrica según el tipo del objeto (comprobado por nombre de clase, sin dependencia dura):

| Tipo de `metricRegistry` | Fábrica instanciada por reflexión |
|--------------------------|-----------------------------------|
| `com.codahale.metrics.MetricRegistry` | `CodahaleMetricsTrackerFactory` |
| `io.dropwizard.metrics5.MetricRegistry` | `Dropwizard5MetricsTrackerFactory` |
| `io.micrometer.core.instrument.MeterRegistry` | `MicrometerMetricsTrackerFactory` |
| otro o `null` | ninguno (`NopMetricsTrackerDelegate`) |

`HikariConfig` impide usar `metricRegistry` y `metricsTrackerFactory` a la vez (`IllegalStateException`), acepta un `String` como nombre JNDI del registro y rechaza tipos distintos de los tres anteriores (`IllegalArgumentException`). Prometheus no se detecta por registro: hay que pasar su fábrica con `setMetricsTrackerFactory()`. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`

## Dropwizard / Codahale y Dropwizard 5

Nombres `MetricRegistry.name(poolName, "pool", <métrica>)`, es decir `<poolName>.pool.<métrica>`. Las constantes están en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/DropwizardCommon.java`.

| Métrica | Tipo |
|---------|------|
| `Wait` | Timer (ns) |
| `Usage` | Histogram (ms) |
| `ConnectionCreation` | Histogram (ms) |
| `ConnectionTimeoutRate` | Meter |
| `TotalConnections`, `IdleConnections`, `ActiveConnections`, `PendingConnections`, `MaxConnections`, `MinConnections` | Gauge&lt;Integer&gt; |

`close()` elimina las diez del registro. `CodaHaleMetricsTracker` y `Dropwizard5MetricsTracker` son equivalentes línea a línea salvo por el paquete de las clases de métricas (`com.codahale.metrics` frente a `io.dropwizard.metrics5`). Ambos exponen `getConnectionAcquisitionTimer()`, `getConnectionDurationHistogram()` y `getConnectionCreationHistogram()`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/CodaHaleMetricsTracker.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/Dropwizard5MetricsTracker.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/CodahaleMetricsTrackerFactory.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/Dropwizard5MetricsTrackerFactory.java`

## Micrometer

Todas con la etiqueta `pool=<poolName>`; prefijo `hikaricp` (`HIKARI_METRIC_NAME_PREFIX`). `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/micrometer/MicrometerMetricsTracker.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/micrometer/MicrometerMetricsTrackerFactory.java`

| Métrica | Tipo | Descripción registrada |
|---------|------|------------------------|
| `hikaricp.connections.acquire` | Timer | Connection acquire time |
| `hikaricp.connections.usage` | Timer | Connection usage time |
| `hikaricp.connections.creation` | Timer | Connection creation time |
| `hikaricp.connections.timeout` | Counter | Connection timeout total count |
| `hikaricp.connections` | Gauge | Total connections |
| `hikaricp.connections.idle` | Gauge | Idle connections |
| `hikaricp.connections.active` | Gauge | Active connections |
| `hikaricp.connections.pending` | Gauge | Pending threads |
| `hikaricp.connections.max` | Gauge | Max connections |
| `hikaricp.connections.min` | Gauge | Min connections |

El *tracker* guarda en un campo una referencia a `poolStats` que no usa; el comentario del código exige mantenerla como referencia fuerte (`DO NOT REMOVE`). `close()` elimina los diez medidores del registro.

## Prometheus

Dos fábricas, ambas con constructor sin argumentos (`CollectorRegistry.defaultRegistry`) o con un registro explícito:

| Fábrica | Tiempos como | Detalle |
|---------|--------------|---------|
| `PrometheusMetricsTrackerFactory` | `Summary` | Cuantiles 0.5 (error 0.05), 0.95 (0.01), 0.99 (0.001); `maxAgeSeconds` = 5 min; 5 *age buckets* |
| `PrometheusHistogramMetricsTrackerFactory` | `Histogram` | 11 *buckets* exponenciales de factor 2; inicio en 1000 para la métrica en ns y en 1 para las de ms |

Métricas de eventos (etiqueta `pool`), con los mismos nombres en ambas variantes:

- `hikaricp_connection_timeout_total` (Counter)
- `hikaricp_connection_acquired_nanos`
- `hikaricp_connection_usage_millis`
- `hikaricp_connection_creation_millis`

Gauges, publicados por `HikariCPCollector` a partir de un mapa `poolName → PoolStats`: `hikaricp_active_connections`, `hikaricp_idle_connections`, `hikaricp_pending_threads`, `hikaricp_connections`, `hikaricp_max_connections`, `hikaricp_min_connections`.

Los colectores son estáticos y compartidos entre pools; cada clase mantiene un mapa estático `CollectorRegistry → REGISTERED` para registrarlos una sola vez por registro. `close()` elimina el pool del colector y las series con su etiqueta. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/prometheus/PrometheusMetricsTracker.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/prometheus/PrometheusMetricsTrackerFactory.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/prometheus/PrometheusHistogramMetricsTracker.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/prometheus/PrometheusHistogramMetricsTrackerFactory.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/prometheus/HikariCPCollector.java`

## Health checks (Dropwizard)

Si hay `healthCheckRegistry` (debe ser `com.codahale.metrics.health.HealthCheckRegistry`, o un nombre JNDI), el pool invoca por reflexión `CodahaleHealthChecker.registerHealthChecks(pool, config, registry)`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/CodahaleHealthChecker.java`, `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`

| Check | Nombre | Lógica | Propiedad (`healthCheckProperties`) |
|-------|--------|--------|-------------------------------------|
| `ConnectivityHealthCheck` | `<poolName>.pool.ConnectivityCheck` | Pide una conexión con `pool.getConnection(checkTimeoutMs)`; sano si la obtiene | `connectivityCheckTimeoutMs`; por defecto `connectionTimeout`. Si el valor es `<= 0` o `Integer.MAX_VALUE`, se usan 10 s |
| `Connection99Percent` | `<poolName>.pool.Connection99Percent` | Sano si el percentil 99 del timer `Wait` (en ms) es `<=` al esperado | `expected99thPercentileMs`; por defecto `0` |

`Connection99Percent` solo se registra si `expected99thPercentileMs > 0`, el `metricRegistry` es un `com.codahale.metrics.MetricRegistry` y ya existe el timer `<poolName>.pool.Wait`. Como el constructor del pool configura las métricas antes que los *health checks*, el timer existe cuando se usa un registro Codahale.

## See Also

- [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)) — origen de las métricas de espera y timeout
- [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)) — métrica de tiempo de creación
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — orden de inicialización y restricción de "una sola vez"
- [[apagado-del-pool|Apagado del pool]] ([Apagado del pool](../concepts/apagado-del-pool.md)) — `metricsTracker.close()`
- [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) — la otra vía de observación
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — `metricRegistry`, `metricsTrackerFactory`, `healthCheckRegistry`, `healthCheckProperties`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general
- [[hikaricp-mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/hikaricp-mapa-de-paquetes-y-clases.md)) — ubicación de las clases de métricas
- [[clocksource|ClockSource]] ([ClockSource](../concepts/clocksource.md)) — el reloj con el que se miden los tiempos

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
