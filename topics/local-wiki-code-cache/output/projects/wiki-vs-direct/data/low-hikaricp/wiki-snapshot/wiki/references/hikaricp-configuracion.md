---
title: "Configuración de HikariCP"
category: reference
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, configuracion, parametros, valores-por-defecto, propiedades-de-sistema]
aliases: [HikariConfig, parámetros de configuración, propiedades, valores por defecto, system properties]
summary: "Referencia de todos los parámetros de HikariConfig con su tipo, valor por defecto y validación en el setter; las reglas de validate() y validateNumerics() con sus umbrales exactos; y las propiedades de sistema que ajustan el comportamiento interno."
---

# Configuración de HikariCP

> Tabla de consulta de `HikariConfig`. Los nombres de propiedad son los que se usan en un fichero `.properties` o en un `Properties` (derivados de los *setters*; ver [[carga-de-propiedades|Carga de propiedades]] ([Carga de propiedades](../concepts/carga-de-propiedades.md))). Salvo que se indique otra fuente, todo procede de `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`.

## Constantes

| Constante | Valor |
|-----------|-------|
| `CONNECTION_TIMEOUT` | 30 000 ms (30 s) |
| `VALIDATION_TIMEOUT` | 5 000 ms (5 s) |
| `SOFT_TIMEOUT_FLOOR` | 250 ms; propiedad de sistema `com.zaxxer.hikari.timeoutMs.floor` |
| `IDLE_TIMEOUT` | 600 000 ms (10 min) |
| `MAX_LIFETIME` | 1 800 000 ms (30 min) |
| `DEFAULT_KEEPALIVE_TIME` | 120 000 ms (2 min) |
| `DEFAULT_POOL_SIZE` | 10 |

## Parámetros modificables en caliente

Declarados en `HikariConfigMXBean`; sus *setters* no comprueban el sellado. Detalle de cuándo surten efecto en [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)).

| Propiedad | Tipo | Por defecto | Validación en el *setter* |
|-----------|------|-------------|---------------------------|
| `connectionTimeout` | long (ms) | 30 000 | `0` se convierte en `Integer.MAX_VALUE` (sin límite); `< 250` → `IllegalArgumentException("connectionTimeout cannot be less than 250ms")` |
| `validationTimeout` | long (ms) | 5 000 | `< 250` → `IllegalArgumentException` |
| `idleTimeout` | long (ms) | 600 000 | `< 0` → `IllegalArgumentException("idleTimeout cannot be negative")` |
| `leakDetectionThreshold` | long (ms) | 0 (desactivado) | — |
| `maxLifetime` | long (ms) | 1 800 000 | — |
| `maximumPoolSize` | int | 10 | `< 1` → `IllegalArgumentException("maxPoolSize cannot be less than 1")` |
| `minimumIdle` | int | -1 (→ `maximumPoolSize` al validar) | `< 0` → `IllegalArgumentException("minimumIdle cannot be negative")`. El *setter* no lo compara con `maximumPoolSize`; eso lo hace `validate()`, que lanza si es mayor |
| `username` | String | `null` | — |
| `password` | String | `null` | — |
| `credentials` | `Credentials` | `Credentials.of(null, null)` | — |
| `catalog` | String | `null` | — |

## Parámetros fijados al arrancar

Sus *setters* llaman a `checkIfSealed()`, salvo los tres marcados con †.

| Propiedad | Tipo | Por defecto | Notas |
|-----------|------|-------------|-------|
| `jdbcUrl` | String | `null` | |
| `driverClassName` | String | `null` | El *setter* carga e instancia la clase de inmediato; si falla, `RuntimeException("Failed to load driver class …")` |
| `dataSourceClassName` | String | `null` | |
| `dataSource` | `DataSource` | `null` | Solo programático |
| `dataSourceJNDI` | String | `null` | |
| `dataSourceProperties` | `Properties` | vacío | `setDataSourceProperties` hace `putAll` (acumula); `addDataSourceProperty(nombre, valor)`; claves `dataSource.*` en ficheros |
| `autoCommit` | boolean | `true` | |
| `readOnly` | boolean | `false` | |
| `transactionIsolation` | String | `null` (el del driver) | Nombre de `IsolationLevel` (sin distinguir mayúsculas) o su valor entero |
| `schema` | String | `null` | |
| `connectionTestQuery` | String | `null` (usa `Connection.isValid()`) | |
| `connectionInitSql` | String | `null` | |
| `isolateInternalQueries` | boolean | `false` | |
| `initializationFailTimeout` | long (ms) | 1 | Ver [[arranque-y-fail-fast\|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) |
| `keepaliveTime` † | long (ms) | 120 000 | Solo se lee al crear cada conexión |
| `allowPoolSuspension` | boolean | `false` | |
| `registerMbeans` | boolean | `false` | |
| `poolName` | String | `HikariPool-<n>` generado | |
| `threadFactory` | `ThreadFactory` | `null` (interno, hilos *daemon*) | |
| `scheduledExecutor` | `ScheduledExecutorService` | `null` (interno) | |
| `metricsTrackerFactory` † | `MetricsTrackerFactory` | `null` | Incompatible con `metricRegistry` (`IllegalStateException`) |
| `metricRegistry` † | Object | `null` | Instancia de Codahale, Dropwizard 5 o Micrometer, o `String` JNDI; otro tipo → `IllegalArgumentException` |
| `healthCheckRegistry` | Object | `null` | `HealthCheckRegistry` de Codahale o `String` JNDI |
| `healthCheckProperties` | `Properties` | vacío | `addHealthCheckProperty(clave, valor)`; claves reconocidas: `connectivityCheckTimeoutMs`, `expected99thPercentileMs` |
| `exceptionOverrideClassName` / `exceptionOverride` | String / `SQLExceptionOverride` | `null` | |
| `credentialsProviderClassName` / `credentialsProvider` | String / `HikariCredentialsProvider` | `null` | |

Tras el arranque, `HikariDataSource` permite asignar `metricRegistry`, `metricsTrackerFactory` y `healthCheckRegistry` una sola vez. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java`

### Niveles de aislamiento admitidos

| Nombre | Valor |
|--------|-------|
| `TRANSACTION_NONE` | 0 |
| `TRANSACTION_READ_UNCOMMITTED` | 1 |
| `TRANSACTION_READ_COMMITTED` | 2 |
| `TRANSACTION_CURSOR_STABILITY` | 3 |
| `TRANSACTION_REPEATABLE_READ` | 4 |
| `TRANSACTION_LAST_COMMITTED` | 5 |
| `TRANSACTION_SERIALIZABLE` | 8 |
| `TRANSACTION_SQL_SERVER_SNAPSHOT_ISOLATION_LEVEL` | 4096 |

`UtilityElf.getTransactionIsolation()` devuelve `-1` si el nombre es `null`, y lanza `IllegalArgumentException("Invalid transaction isolation value: …")` si no es ni un nombre ni un entero de la tabla. Se evalúa al construir el pool, no en el *setter*. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/IsolationLevel.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/UtilityElf.java`

## Reglas de `validate()`

Se ejecuta antes de construir el pool.

1. **Nombre.** Si `poolName` es `null` se genera `HikariPool-<n>`, donde `n` es un contador guardado en la propiedad de sistema `com.zaxxer.hikari.pool_number` (global a la JVM, sincronizado sobre `System.getProperties()`). Si un `SecurityManager` lo impide, se usa `HikariPool-` más 4 caracteres alfanuméricos aleatorios. Si `registerMbeans` y el nombre contiene `:` → `IllegalArgumentException("poolName cannot contain ':' when used with JMX")`.
2. **Cadenas vacías.** `catalog`, `connectionInitSql`, `connectionTestQuery`, `transactionIsolation`, `dataSourceClassName`, `dataSourceJNDI`, `driverClassName` y `jdbcUrl` se recortan (`trim`) y pasan a `null` si quedan vacías.
3. **Origen de datos.**

| Situación | Resultado |
|-----------|-----------|
| `dataSource` + `dataSourceClassName` | Aviso; se usa `dataSource` |
| `dataSourceClassName` + `driverClassName` | `IllegalStateException("cannot use driverClassName and dataSourceClassName together.")` (un comentario advierte de que Spring Boot depende de este texto) |
| `dataSourceClassName` + `jdbcUrl` | Aviso; se ignora `jdbcUrl` |
| `jdbcUrl` o `dataSourceJNDI` | Correcto |
| Solo `driverClassName` | `IllegalArgumentException("jdbcUrl is required with driverClassName.")` |
| Nada | `IllegalArgumentException("dataSource or dataSourceClassName or jdbcUrl is required.")` |

4. **Numéricos** (`validateNumerics()`), en este orden. Todas corrigen el valor (con un aviso, salvo donde se indica) en lugar de fallar, excepto `minimumIdle > maximumPoolSize`, que lanza una excepción:

| Condición | Corrección |
|-----------|------------|
| `maxLifetime != 0` y `< 30 000` | `maxLifetime = 1 800 000` |
| `keepaliveTime != 0` y `< 30 000` | `keepaliveTime = 0` (desactivado) |
| `keepaliveTime != 0`, `maxLifetime != 0` y `keepaliveTime >= maxLifetime` | `keepaliveTime = 0` |
| `leakDetectionThreshold > 0` y (`< 2 000` o `> maxLifetime` con `maxLifetime > 0`) | `leakDetectionThreshold = 0` |
| `connectionTimeout < 250` | `connectionTimeout = 30 000` |
| `validationTimeout < 250` | `validationTimeout = 5 000` |
| `minimumIdle > maximumPoolSize` | `IllegalStateException("<poolName> - minimumIdle cannot be greater than maximumPoolSize")`; no se corrige |
| `minimumIdle < 0` (el valor por defecto, -1) | `minimumIdle = maximumPoolSize` (sin aviso) |
| `idleTimeout + 1 000 > maxLifetime`, `maxLifetime > 0` y `minimumIdle < maximumPoolSize` | `idleTimeout = 0` |
| si no: `idleTimeout != 0`, `< 10 000` y `minimumIdle < maximumPoolSize` | `idleTimeout = 600 000` |
| si no: `idleTimeout` distinto de 0 y del valor por defecto, con `minimumIdle == maximumPoolSize` | Solo aviso: no tiene efecto en un pool de tamaño fijo |

El valor `250` es `SOFT_TIMEOUT_FLOOR` y cambia con su propiedad de sistema. `validate()` no comprueba que `validationTimeout` sea menor que `connectionTimeout`.

Valores `0` con significado propio: `maxLifetime = 0` (sin caducidad), `idleTimeout = 0` (las ociosas no se retiran), `keepaliveTime = 0` y `leakDetectionThreshold = 0` (desactivados), `connectionTimeout = 0` (espera ilimitada).

## Propiedades de sistema

| Propiedad | Por defecto | Efecto | Fuente |
|-----------|-------------|--------|--------|
| `hikaricp.configurationFile` | — | Fichero de propiedades que carga el constructor de `HikariConfig` | `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java` |
| `com.zaxxer.hikari.timeoutMs.floor` | 250 | Mínimo de `connectionTimeout` y `validationTimeout` | `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java` |
| `com.zaxxer.hikari.pool_number` | 0 | Contador para nombres de pool (lo escribe HikariCP) | `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java` |
| `com.zaxxer.hikari.aliveBypassWindowMs` | 500 | Ventana tras el último uso en la que no se valida al prestar | `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java` |
| `com.zaxxer.hikari.housekeeping.periodMs` | 20 000 | Periodo del HouseKeeper | `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java` |
| `com.zaxxer.hikari.lifeTimeVarianceFactor` | 4 (acotado a 2–40) | Varianza de `maxLifetime` = 100 / factor % | `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java` |
| `com.zaxxer.hikari.enableRequestBoundaries` | `false` | Llama a `beginRequest()`/`endRequest()` | `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java` |
| `com.zaxxer.hikari.blockUntilFilled` | `false` | Espera al llenado inicial (requiere `initializationFailTimeout > 1`) | `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java` |
| `com.zaxxer.hikari.minimumLoginTimeoutSecs` | 1 | Mínimo del *login timeout* del datasource | `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java` |
| `com.zaxxer.hikari.legacy.supportUserPassDataSourceOverride` | `false` | Credenciales vía `getUsername()`/`getPassword()` | `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java` |
| `hikaricp.jmx.register2.0` | — | Formato alternativo de `ObjectName` (solo el valor `true`) | `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java` |
| `com.zaxxer.hikari.useWeakReferences` | automático | Fuerza o impide referencias débiles en el `ConcurrentBag` | `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/ConcurrentBag.java` |
| `com.zaxxer.hikari.throwIfSuspended` | `false` | `getConnection()` lanza en vez de esperar si el pool está suspendido | `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/SuspendResumeLock.java` |

Las propiedades leídas en campos de instancia o estáticos (`aliveBypassWindowMs`, `housekeeping.periodMs`, `lifeTimeVarianceFactor`, `enableRequestBoundaries`, `timeoutMs.floor`, `minimumLoginTimeoutSecs`, `legacy.…`) se fijan al cargar la clase o al crear el pool; `throwIfSuspended` se consulta en cada adquisición bloqueada.

## See Also

- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general
- [[hikaricp-mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/hikaricp-mapa-de-paquetes-y-clases.md)) — dónde está cada clase
- [[carga-de-propiedades|Carga de propiedades (PropertyElf)]] ([Carga de propiedades (PropertyElf)](../concepts/carga-de-propiedades.md)) — formato de valores y duraciones
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — `initializationFailTimeout` y sellado
- [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) — efecto de los cambios en ejecución
- [[origen-de-datos-y-credenciales|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) — parámetros de conexión
- [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)) — `minimumIdle`, `maximumPoolSize`
- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — `idleTimeout`, `maxLifetime`, `keepaliveTime`
- [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)) — `validationTimeout`, `connectionTestQuery`, `connectionInitSql`
- [[deteccion-de-fugas|Detección de fugas]] ([Detección de fugas](../concepts/deteccion-de-fugas.md)) — `leakDetectionThreshold`
- [[suspension-del-pool|Suspensión del pool]] ([Suspensión del pool](../concepts/suspension-del-pool.md)) — `allowPoolSuspension`
- [[evaluacion-de-excepciones-sql|Evaluación de excepciones SQL]] ([Evaluación de excepciones SQL](../concepts/evaluacion-de-excepciones-sql.md)) — `exceptionOverride`
- [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)) — registros y propiedades de *health check*
- [[integraciones-jndi-e-hibernate|Integraciones JNDI e Hibernate]] ([Integraciones JNDI e Hibernate](../concepts/integraciones-jndi-e-hibernate.md)) — configuración desde contenedores e Hibernate

- [[hikaricp-historial-de-cambios|Historial de cambios del código]] ([Historial de cambios del código](../references/hikaricp-historial-de-cambios.md)) — cambios de valores por defecto y de reglas de validación

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
