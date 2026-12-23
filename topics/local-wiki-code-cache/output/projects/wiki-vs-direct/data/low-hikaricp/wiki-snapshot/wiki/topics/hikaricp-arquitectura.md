---
title: "Arquitectura de HikariCP"
category: topic
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, arquitectura, connection-pool, jdbc]
aliases: [HikariCP, arquitectura general, flujo principal]
summary: "Visión general del pool de conexiones HikariCP: las capas (HikariDataSource, HikariPool/PoolBase, ConcurrentBag, proxies JDBC), los hilos que mantiene y el recorrido completo de una conexión desde getConnection() hasta close()."
---

# Arquitectura de HikariCP

> HikariCP es un pool de conexiones JDBC organizado en cuatro capas: una fachada `DataSource` que además es la configuración (`HikariDataSource extends HikariConfig`), el pool propiamente dicho (`HikariPool extends PoolBase`), un contenedor concurrente sin bloqueos para las entradas (`ConcurrentBag<PoolEntry>`) y una familia de proxies JDBC generados en tiempo de compilación que envuelven la conexión física. Este artículo recorre las piezas y el flujo principal; cada mecanismo tiene su propio artículo enlazado.

## Capas y responsabilidades

| Capa | Clases | Papel |
|------|--------|-------|
| Fachada y configuración | `HikariDataSource`, `HikariConfig`, `HikariConfigMXBean` | `HikariDataSource` hereda de `HikariConfig` e implementa `DataSource` y `Closeable`; crea el `HikariPool` y delega en él. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java` |
| Pool | `HikariPool`, `PoolBase`, `PoolEntry` | `PoolBase` sabe crear, preparar, validar y cerrar conexiones físicas; `HikariPool` añade la política: préstamo, llenado, retirada, suspensión, apagado. `PoolEntry` asocia una conexión física con su estado en el bag y sus tareas programadas. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolEntry.java` |
| Contenedor | `ConcurrentBag`, `FastList`, `SuspendResumeLock` | Estructura de préstamo/devolución con caché por hilo, lista compartida y cola de traspaso directo. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/ConcurrentBag.java` |
| Proxies JDBC | `ProxyConnection`, `ProxyStatement`, `ProxyPreparedStatement`, `ProxyCallableStatement`, `ProxyResultSet`, `ProxyDatabaseMetaData`, `ProxyFactory` | Lo que recibe la aplicación. Rastrean estado, sentencias abiertas y excepciones. Las subclases concretas `HikariProxy*` las genera Javassist en el build. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyConnection.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/JavassistProxyFactory.java` |
| Periféricos | `metrics.*`, `hibernate.*`, `HikariJNDIFactory`, `util.*` | Métricas, integraciones y utilidades. |

El módulo JPMS se llama `com.zaxxer.hikari`; requiere `java.sql`, `java.management`, `java.naming` y `org.slf4j`, y declara como `requires static` (opcionales) Hibernate, Prometheus simpleclient, Dropwizard metrics/healthchecks, Dropwizard 5, Micrometer y Javassist. Exporta todos sus paquetes, incluidos `pool` y `util`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/module-info.java`

## Hilos y ejecutores

Cada `HikariPool` mantiene estos ejecutores (hilos *daemon* cuando no se configura un `ThreadFactory` propio):

| Ejecutor | Nombre de hilo | Configuración | Uso |
|----------|----------------|---------------|-----|
| `houseKeepingExecutorService` | `<poolName>:housekeeper` | `ScheduledThreadPoolExecutor(1)`, `DiscardPolicy`, `removeOnCancelPolicy=true`; sustituible con `scheduledExecutor` | HouseKeeper, tareas de `maxLifetime`, keepalive y detección de fugas |
| `addConnectionExecutor` | `<poolName>:connection-adder` | 1 hilo, cola `LinkedBlockingQueue` de tamaño `maximumPoolSize`, `CustomDiscardPolicy` (descarta en silencio) | Crear conexiones |
| `closeConnectionExecutor` | `<poolName>:connection-closer` | 1 hilo, cola de tamaño `maximumPoolSize`, `CallerRunsPolicy` | Cerrar conexiones físicas |
| `netTimeoutExecutor` | `<poolName>:network-timeout-executor` | *cached thread pool* con keep-alive de 15 s; ejecutor síncrono si el driver es MySQL | `Connection.setNetworkTimeout()` |

Los ejecutores de 1 hilo se crean con `core=1`, `max=1`, keep-alive de 5 s y `allowCoreThreadTimeOut(true)`. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/UtilityElf.java`

## Flujo principal de una conexión

1. **Arranque.** `new HikariDataSource(config)` valida la configuración, copia su estado, construye el `HikariPool` y sella la configuración. El constructor sin argumentos difiere la creación del pool al primer `getConnection()`. El constructor de `HikariPool` inicializa el `DataSource` subyacente, hace la comprobación *fail-fast*, registra métricas y MBeans, crea los ejecutores y programa el HouseKeeper. Ver [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) y [[origen-de-datos-y-credenciales|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)).
2. **Llenado.** El HouseKeeper (primera ejecución a los 100 ms) y cada cierre de conexión llaman a `fillPool()`, que encola creadores en `addConnectionExecutor` hasta alcanzar `minimumIdle`. Ver [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)).
3. **Préstamo.** `HikariPool.getConnection()` adquiere el `SuspendResumeLock`, pide una entrada al `ConcurrentBag` con el `connectionTimeout`, descarta las expulsadas o muertas, y devuelve un `ProxyConnection` con su tarea de detección de fugas. Ver [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)), [[concurrentbag|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)), [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)), [[deteccion-de-fugas|Detección de fugas]] ([Detección de fugas](../concepts/deteccion-de-fugas.md)) y [[suspension-del-pool|Suspensión del pool]] ([Suspensión del pool](../concepts/suspension-del-pool.md)).
4. **Uso.** La aplicación trabaja contra los proxies, que anotan qué estado se modificó (*dirty bits*), qué sentencias siguen abiertas y si hay una transacción sin confirmar; las `SQLException` pasan por `checkException()`, que puede marcar la conexión como rota. Ver [[proxies-jdbc|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)), [[evaluacion-de-excepciones-sql|Evaluación de excepciones SQL]] ([Evaluación de excepciones SQL](../concepts/evaluacion-de-excepciones-sql.md)) y [[generacion-de-proxies-javassist|Generación de proxies con Javassist]] ([Generación de proxies con Javassist](../concepts/generacion-de-proxies-javassist.md)).
5. **Devolución.** `ProxyConnection.close()` cierra sentencias, hace *rollback* si procede, restaura el estado y llama a `PoolEntry.recycle()` → `HikariPool.recycle()`, que registra el tiempo de uso y devuelve la entrada al bag con `requite()` (o la cierra si estaba marcada para expulsión).
6. **Mantenimiento.** El HouseKeeper retira conexiones ociosas cada 20 s; cada entrada lleva además una tarea de fin de vida (`maxLifetime`) y, opcionalmente, una de keepalive. Ver [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)).
7. **Apagado.** `HikariDataSource.close()` → `HikariPool.shutdown()`. Ver [[apagado-del-pool|Apagado del pool]] ([Apagado del pool](../concepts/apagado-del-pool.md)).

## Estado del pool

`HikariPool.poolState` es un entero volátil con tres valores: `POOL_NORMAL = 0`, `POOL_SUSPENDED = 1`, `POOL_SHUTDOWN = 2`. Los creadores de conexiones solo trabajan en `POOL_NORMAL`, y `HikariDataSource.isRunning()` devuelve `pool != null && pool.poolState == POOL_NORMAL`. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java`

## Observabilidad y gestión

- Métricas con Dropwizard (Codahale 3/4 y 5), Micrometer y Prometheus, más *health checks* de Dropwizard: [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)).
- JMX: `HikariConfigMXBean` (cambios en caliente) y `HikariPoolMXBean` (contadores, expulsión suave, suspender/reanudar): [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)).
- Tiempo interno abstraído con [[clocksource|ClockSource]] ([ClockSource](../concepts/clocksource.md)).

## See Also

- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — todos los parámetros, valores por defecto y reglas de validación
- [[hikaricp-mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/hikaricp-mapa-de-paquetes-y-clases.md)) — dónde vive cada clase
- [[concurrentbag|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)) — la estructura central de préstamo
- [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)) — el camino caliente
- [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)) — cómo crece el pool
- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — cómo decrece
- [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)) — qué se hace con cada conexión física
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — construcción
- [[apagado-del-pool|Apagado del pool]] ([Apagado del pool](../concepts/apagado-del-pool.md)) — destrucción
- [[proxies-jdbc|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) — lo que ve la aplicación
- [[evaluacion-de-excepciones-sql|Evaluación de excepciones SQL]] ([Evaluación de excepciones SQL](../concepts/evaluacion-de-excepciones-sql.md)) — detección de conexiones rotas
- [[generacion-de-proxies-javassist|Generación de proxies con Javassist]] ([Generación de proxies con Javassist](../concepts/generacion-de-proxies-javassist.md)) — paso de build
- [[deteccion-de-fugas|Detección de fugas]] ([Detección de fugas](../concepts/deteccion-de-fugas.md)) — `leakDetectionThreshold`
- [[suspension-del-pool|Suspensión del pool]] ([Suspensión del pool](../concepts/suspension-del-pool.md)) — `allowPoolSuspension`
- [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)) — observabilidad
- [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) — gestión en ejecución
- [[origen-de-datos-y-credenciales|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) — de dónde salen las conexiones físicas
- [[carga-de-propiedades|Carga de propiedades (PropertyElf)]] ([Carga de propiedades (PropertyElf)](../concepts/carga-de-propiedades.md)) — ficheros `.properties`
- [[integraciones-jndi-e-hibernate|Integraciones JNDI e Hibernate]] ([Integraciones JNDI e Hibernate](../concepts/integraciones-jndi-e-hibernate.md)) — puntos de entrada alternativos
- [[clocksource|ClockSource]] ([ClockSource](../concepts/clocksource.md)) y [[fastlist|FastList]] ([FastList](../concepts/fastlist.md)) — utilidades de bajo nivel

- [[hikaricp-historial-de-cambios|Historial de cambios del código]] ([Historial de cambios del código](../references/hikaricp-historial-de-cambios.md)) — qué ha cambiado en el código desde el baseline

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
