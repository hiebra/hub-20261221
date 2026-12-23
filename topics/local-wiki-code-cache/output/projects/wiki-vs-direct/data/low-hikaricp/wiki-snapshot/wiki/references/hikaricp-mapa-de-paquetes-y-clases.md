---
title: "Mapa de paquetes y clases"
category: reference
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, paquetes, clases, mapa-de-codigo]
aliases: [mapa de código, índice de clases, estructura de paquetes]
summary: "Índice de las 49 unidades de código de producción de HikariCP (src/main), agrupadas por paquete, con una línea de propósito, la ruta citable y el artículo del wiki que explica cada una."
---

# Mapa de paquetes y clases

> Inventario de `src/main/java` en el commit de referencia: 48 ficheros Java en ocho paquetes más `module-info.java`. Cada fila da el papel de la clase y el artículo donde se explica. El directorio `src/test` (72 rutas, también listado en el manifiesto) no se ha compilado en artículos.

## Módulo

`module com.zaxxer.hikari` — `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/module-info.java`

- `requires`: `java.sql`, `java.management`, `java.naming`, `org.slf4j`.
- `requires static` (opcionales): `org.hibernate.orm.core`, `simpleclient`, `metrics.core`, `metrics.healthchecks`, `io.dropwizard.metrics5`, `micrometer.core`, `org.javassist`.
- `exports`: `com.zaxxer.hikari`, `.hibernate`, `.metrics`, `.metrics.dropwizard`, `.metrics.micrometer`, `.metrics.prometheus`, `.pool`, `.util`.

## `com.zaxxer.hikari` — API pública

| Clase | Papel | Artículo |
|-------|-------|----------|
| `HikariConfig` `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java` | Configuración, valores por defecto, validación, sellado | [[hikaricp-configuracion\|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) |
| `HikariDataSource` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java` | `DataSource` + `Closeable`; extiende `HikariConfig`; crea y posee el pool | [[arranque-y-fail-fast\|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) |
| `HikariConfigMXBean` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariConfigMXBean.java` | Parámetros modificables en caliente | [[jmx-y-cambios-en-caliente\|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) |
| `HikariPoolMXBean` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariPoolMXBean.java` | Contadores y operaciones del pool | [[jmx-y-cambios-en-caliente\|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) |
| `HikariCredentialsProvider` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariCredentialsProvider.java` | SPI de credenciales dinámicas | [[origen-de-datos-y-credenciales\|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) |
| `SQLExceptionOverride` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/SQLExceptionOverride.java` | SPI para decidir si una excepción expulsa la conexión | [[evaluacion-de-excepciones-sql\|Evaluación de excepciones SQL]] ([Evaluación de excepciones SQL](../concepts/evaluacion-de-excepciones-sql.md)) |
| `HikariJNDIFactory` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariJNDIFactory.java` | `ObjectFactory` JNDI | [[integraciones-jndi-e-hibernate\|Integraciones JNDI e Hibernate]] ([Integraciones JNDI e Hibernate](../concepts/integraciones-jndi-e-hibernate.md)) |

## `com.zaxxer.hikari.pool` — núcleo

| Clase | Papel | Artículo |
|-------|-------|----------|
| `HikariPool` `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java` | Política del pool; clases internas `PoolEntryCreator`, `HouseKeeper`, `MaxLifetimeTask`, `KeepaliveTask`, `PoolInitializationException` | [[hikaricp-arquitectura\|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) |
| `PoolBase` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java` | Trato con el datasource y las conexiones físicas; clases internas `ConnectionSetupException`, `SynchronousExecutor`, `IMetricsTrackerDelegate`, `MetricsTrackerDelegate`, `NopMetricsTrackerDelegate` | [[validacion-de-conexiones\|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)) |
| `PoolEntry` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolEntry.java` | Entrada del bag: conexión, estado, marcas de tiempo, tareas programadas, sentencias abiertas | [[concurrentbag\|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)) |
| `ProxyConnection` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyConnection.java` | Proxy de `Connection` | [[proxies-jdbc\|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) |
| `ProxyStatement` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyStatement.java` | Proxy de `Statement` | [[proxies-jdbc\|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) |
| `ProxyPreparedStatement` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyPreparedStatement.java` | Proxy de `PreparedStatement` | [[proxies-jdbc\|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) |
| `ProxyCallableStatement` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyCallableStatement.java` | Proxy de `CallableStatement` | [[proxies-jdbc\|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) |
| `ProxyResultSet` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyResultSet.java` | Proxy de `ResultSet` | [[proxies-jdbc\|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) |
| `ProxyDatabaseMetaData` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyDatabaseMetaData.java` | Proxy de `DatabaseMetaData` | [[proxies-jdbc\|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) |
| `ProxyFactory` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyFactory.java` | Fábrica estática cuyos cuerpos se inyectan en el build | [[generacion-de-proxies-javassist\|Generación de proxies con Javassist]] ([Generación de proxies con Javassist](../concepts/generacion-de-proxies-javassist.md)) |
| `ProxyLeakTask` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyLeakTask.java` | Temporizador de fuga por préstamo | [[deteccion-de-fugas\|Detección de fugas]] ([Detección de fugas](../concepts/deteccion-de-fugas.md)) |
| `ProxyLeakTaskFactory` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyLeakTaskFactory.java` | Crea y programa los `ProxyLeakTask` | [[deteccion-de-fugas\|Detección de fugas]] ([Detección de fugas](../concepts/deteccion-de-fugas.md)) |

Las clases `HikariProxyConnection`, `HikariProxyStatement`, `HikariProxyPreparedStatement`, `HikariProxyCallableStatement`, `HikariProxyResultSet` y `HikariProxyDatabaseMetaData` pertenecen a este paquete pero no existen como código fuente: se generan en el build.

## `com.zaxxer.hikari.util` — utilidades

| Clase | Papel | Artículo |
|-------|-------|----------|
| `ConcurrentBag` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/ConcurrentBag.java` | Contenedor concurrente; interfaces internas `IConcurrentBagEntry`, `IBagStateListener` | [[concurrentbag\|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)) |
| `FastList` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/FastList.java` | Lista sin comprobación de rango | [[fastlist\|FastList]] ([FastList](../concepts/fastlist.md)) |
| `SuspendResumeLock` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/SuspendResumeLock.java` | Semáforo de suspensión | [[suspension-del-pool\|Suspensión del pool]] ([Suspensión del pool](../concepts/suspension-del-pool.md)) |
| `ClockSource` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/ClockSource.java` | Abstracción de tiempo | [[clocksource\|ClockSource]] ([ClockSource](../concepts/clocksource.md)) |
| `DriverDataSource` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/DriverDataSource.java` | Adaptador `Driver` → `DataSource` | [[origen-de-datos-y-credenciales\|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) |
| `Credentials` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/Credentials.java` | Par inmutable usuario/contraseña | [[origen-de-datos-y-credenciales\|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) |
| `PropertyElf` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/PropertyElf.java` | Propiedades → *setters* por reflexión | [[carga-de-propiedades\|Carga de propiedades (PropertyElf)]] ([Carga de propiedades (PropertyElf)](../concepts/carga-de-propiedades.md)) |
| `IsolationLevel` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/IsolationLevel.java` | Enum de niveles de aislamiento | [[hikaricp-configuracion\|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) |
| `JavassistProxyFactory` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/JavassistProxyFactory.java` | Generador de proxies (programa de build) | [[generacion-de-proxies-javassist\|Generación de proxies con Javassist]] ([Generación de proxies con Javassist](../concepts/generacion-de-proxies-javassist.md)) |
| `UtilityElf` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/UtilityElf.java` | Utilidades varias (ver abajo) | — |

### `UtilityElf`

| Miembro | Función |
|---------|---------|
| `maskPasswordInJdbcUrl(url)` | Sustituye el valor de parámetros `…password=` por `<masked>` |
| `getNullIfEmpty(text)` | `trim()` y `null` si queda vacío |
| `quietlySleep(millis)` | `Thread.sleep` que, si lo interrumpen, restaura el flag de interrupción |
| `safeIsAssignableFrom(obj, className)` | Comprueba tipo por nombre; `false` si la clase no está en el *classpath* |
| `createInstance(className, clazz, args…)` | Carga con el *context classloader* y después con el propio; elige el primer constructor público con el mismo número de parámetros y tipos asignables; `null` si `className` es `null` |
| `createThreadPoolExecutor(queueSize \| queue, threadName, threadFactory, policy)` | Ejecutor `core=1`, `max=1`, keep-alive 5 s, `allowCoreThreadTimeOut(true)` |
| `getTransactionIsolation(name)` | Nombre o entero → nivel JDBC; `-1` si `null` |
| `CustomDiscardPolicy` | `RejectedExecutionHandler` vacío |
| `DefaultThreadFactory` | Hilos *daemon* con nombre fijo |

## `com.zaxxer.hikari.metrics` y subpaquetes

Todas se explican en [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)).

| Paquete | Clases |
|---------|--------|
| `metrics` | `IMetricsTracker` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/IMetricsTracker.java`, `MetricsTrackerFactory` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/MetricsTrackerFactory.java`, `PoolStats` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/PoolStats.java`, `MetricsTracker` (obsoleta) `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/MetricsTracker.java` |
| `metrics.dropwizard` | `CodaHaleMetricsTracker` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/CodaHaleMetricsTracker.java`, `CodahaleMetricsTrackerFactory` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/CodahaleMetricsTrackerFactory.java`, `Dropwizard5MetricsTracker` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/Dropwizard5MetricsTracker.java`, `Dropwizard5MetricsTrackerFactory` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/Dropwizard5MetricsTrackerFactory.java`, `DropwizardCommon` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/DropwizardCommon.java`, `CodahaleHealthChecker` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/dropwizard/CodahaleHealthChecker.java` |
| `metrics.micrometer` | `MicrometerMetricsTracker` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/micrometer/MicrometerMetricsTracker.java`, `MicrometerMetricsTrackerFactory` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/micrometer/MicrometerMetricsTrackerFactory.java` |
| `metrics.prometheus` | `PrometheusMetricsTracker` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/prometheus/PrometheusMetricsTracker.java`, `PrometheusMetricsTrackerFactory` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/prometheus/PrometheusMetricsTrackerFactory.java`, `PrometheusHistogramMetricsTracker` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/prometheus/PrometheusHistogramMetricsTracker.java`, `PrometheusHistogramMetricsTrackerFactory` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/prometheus/PrometheusHistogramMetricsTrackerFactory.java`, `HikariCPCollector` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/prometheus/HikariCPCollector.java` |

Nótese la diferencia de mayúsculas: `CodaHaleMetricsTracker` frente a `CodahaleMetricsTrackerFactory` y `CodahaleHealthChecker`.

## `com.zaxxer.hikari.hibernate`

| Clase | Papel | Artículo |
|-------|-------|----------|
| `HikariConnectionProvider` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/hibernate/HikariConnectionProvider.java` | `ConnectionProvider` de Hibernate (obsoleto para 4.3.6+) | [[integraciones-jndi-e-hibernate\|Integraciones JNDI e Hibernate]] ([Integraciones JNDI e Hibernate](../concepts/integraciones-jndi-e-hibernate.md)) |
| `HikariConfigurationUtil` `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/hibernate/HikariConfigurationUtil.java` | Traduce propiedades `hibernate.hikari.*` | [[integraciones-jndi-e-hibernate\|Integraciones JNDI e Hibernate]] ([Integraciones JNDI e Hibernate](../concepts/integraciones-jndi-e-hibernate.md)) |

## Dependencias entre paquetes

- `com.zaxxer.hikari` → `pool` (crea `HikariPool`), `util`, `metrics`.
- `pool` → `util`, `metrics` y de vuelta a `com.zaxxer.hikari` (`HikariConfig`, MXBeans, SPI).
- `util` → `pool` solo en `JavassistProxyFactory` (referencia las clases `Proxy*`) y → `com.zaxxer.hikari` en `PropertyElf` (trato especial de `HikariConfig`).
- `metrics.dropwizard` → `pool` (`CodahaleHealthChecker` usa `HikariPool`).
- Las implementaciones de métricas se cargan por reflexión desde `HikariPool`, por nombre de clase, para no exigir sus bibliotecas en el *classpath*.

## See Also

- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — cómo colaboran estas clases
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — parámetros de `HikariConfig`
- [[generacion-de-proxies-javassist|Generación de proxies con Javassist]] ([Generación de proxies con Javassist](../concepts/generacion-de-proxies-javassist.md)) — las clases que no están en el código fuente
- [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)) — paquetes `metrics.*`
- [[integraciones-jndi-e-hibernate|Integraciones JNDI e Hibernate]] ([Integraciones JNDI e Hibernate](../concepts/integraciones-jndi-e-hibernate.md)) — paquete `hibernate` y fábrica JNDI
- [[clocksource|ClockSource]] ([ClockSource](../concepts/clocksource.md)) y [[fastlist|FastList]] ([FastList](../concepts/fastlist.md)) — utilidades con artículo propio

- [[hikaricp-historial-de-cambios|Historial de cambios del código]] ([Historial de cambios del código](../references/hikaricp-historial-de-cambios.md)) — qué ficheros han cambiado desde el baseline

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
