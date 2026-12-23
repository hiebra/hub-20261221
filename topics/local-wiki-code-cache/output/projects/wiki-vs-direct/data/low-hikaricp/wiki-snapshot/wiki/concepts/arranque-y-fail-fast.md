---
title: "Arranque del pool y fail-fast"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, arranque, fail-fast, inicializacion, sealed-config]
aliases: [initializationFailTimeout, checkFailFast, PoolInitializationException, seal, configuración sellada, blockUntilFilled]
summary: "Las dos formas de arrancar un HikariDataSource (inmediata con HikariConfig o perezosa en el primer getConnection), la secuencia del constructor de HikariPool, la comprobación fail-fast gobernada por initializationFailTimeout y el sellado de la configuración."
---

# Arranque del pool y fail-fast

> Un `HikariDataSource` puede crear su pool en el constructor o en la primera petición de conexión. En ambos casos el constructor de `HikariPool` intenta obtener una conexión de prueba (*fail-fast*) según `initializationFailTimeout`, y al terminar la configuración queda **sellada**: los *setters* que no son modificables en caliente lanzan `IllegalStateException`.

## Dos modos de construcción

| Constructor | Comportamiento |
|-------------|----------------|
| `HikariDataSource(HikariConfig configuration)` | `configuration.validate()`, `configuration.copyStateTo(this)`, crea el pool (`pool = fastPathPool = new HikariPool(this)`) y llama a `seal()`. Registra `Starting...` y `Start completed.` |
| `HikariDataSource()` | Deja `fastPathPool = null`. El pool se crea en el primer `getConnection()` dentro de un bloque `synchronized` con doble comprobación: `validate()`, `new HikariPool(this)`, `seal()`. |

En el modo perezoso, si el constructor del pool lanza `PoolInitializationException` cuya causa es una `SQLException`, `getConnection()` relanza esa `SQLException`; en otro caso relanza la excepción original. En el modo inmediato la `PoolInitializationException` (que es `RuntimeException`) sale del constructor tal cual. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java`

`copyStateTo()` copia por reflexión todos los campos no finales de `HikariConfig`, traslada el contenido de los `AtomicReference` finales (las credenciales) y deja `other.sealed = false`. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`

## Secuencia del constructor de `HikariPool`

1. `super(config)` → `PoolBase` copia los valores inmutables y ejecuta `initializeDataSource()` (ver [[origen-de-datos-y-credenciales|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md))).
2. Crea el `ConcurrentBag` y el `SuspendResumeLock` (o `FAUX_LOCK` si `allowPoolSuspension` es `false`).
3. Crea el ejecutor de mantenimiento (`initializeHouseKeepingExecutorService()`), o usa el `scheduledExecutor` configurado.
4. **`checkFailFast()`**.
5. Configura métricas: `metricsTrackerFactory` si existe, si no `metricRegistry`; después el `healthCheckRegistry`.
6. `handleMBeans(this, true)`.
7. Crea `addConnectionExecutor` y `closeConnectionExecutor`, ambos con cola de tamaño `maximumPoolSize`.
8. Crea el `ProxyLeakTaskFactory` con `leakDetectionThreshold`.
9. Programa el HouseKeeper (retardo inicial de 100 ms).
10. Si procede, espera al llenado inicial (`com.zaxxer.hikari.blockUntilFilled`; ver [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md))).

`hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`

Como el paso 4 ocurre antes del 5, la primera conexión se crea sin *tracker* de métricas (`metricsTracker` es `null` y `newConnection()` lo comprueba).

## `checkFailFast()`

```
si initializationFailTimeout < 0: volver            // sin comprobación
repetir:
    poolEntry = createPoolEntry()
    si poolEntry != null:
        si minimumIdle > 0: añadir al bag ("Added connection …")
        si no: cerrarla ("initialization check complete and minimumIdle is zero")
        volver
    si el último fallo es ConnectionSetupException: lanzar PoolInitializationException(causa)
    dormir 1 s
mientras elapsed < initializationFailTimeout
si initializationFailTimeout > 0: lanzar PoolInitializationException(último fallo)
```

Efecto según el valor de `initializationFailTimeout`:

| Valor | Efecto |
|-------|--------|
| `< 0` | No se intenta ninguna conexión; el pool arranca siempre y se llena en segundo plano. |
| `0` | Un único intento. Si falla al **obtener** la conexión, el pool arranca igualmente; si falla al **prepararla** (`ConnectionSetupException`: SQL de inicialización, consulta de prueba, aislamiento…), el arranque falla. |
| `1` (por defecto) | Un intento; si falla, tras dormir 1 s se lanza `PoolInitializationException`. |
| `> 1` | Reintentos cada segundo hasta agotar el plazo. |

`throwPoolInitializationException()` destruye antes el ejecutor de mantenimiento (solo si lo creó el pool). El mensaje de la excepción es `Failed to initialize pool: <mensaje de la causa>`.

## Validación previa y nombre del pool

`HikariConfig.validate()` se ejecuta antes de construir el pool: genera el nombre (`HikariPool-<n>`, con un contador global en la propiedad de sistema `com.zaxxer.hikari.pool_number`), normaliza cadenas vacías a `null`, comprueba la combinación de origen de datos y ajusta los valores numéricos. Casi todos los ajustes numéricos corrigen el valor con un aviso, pero `minimumIdle > maximumPoolSize` lanza `IllegalStateException("<pool> - minimumIdle cannot be greater than maximumPoolSize")`, de modo que el pool no llega a construirse (`hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`). Las reglas completas están en [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)).

## Sellado

`seal()` pone `sealed = true`. A partir de ahí, `checkIfSealed()` hace que la mayoría de los *setters* lancen:

```
IllegalStateException: The configuration of the pool is sealed once started. Use HikariConfigMXBean for runtime changes.
```

Los *setters* que **no** comprueban el sellado son los de `HikariConfigMXBean` (`connectionTimeout`, `validationTimeout`, `idleTimeout`, `leakDetectionThreshold`, `maxLifetime`, `minimumIdle`, `maximumPoolSize`, `username`, `password`, `credentials`, `catalog`) y además `keepaliveTime`, `metricRegistry` y `metricsTrackerFactory`. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`

`HikariDataSource` sobrescribe `setMetricRegistry`, `setMetricsTrackerFactory` y `setHealthCheckRegistry`: con el pool ya creado solo permiten asignarlos **una vez** (si ya había valor lanzan `IllegalStateException("… can only be set one time")`) y propagan el cambio al pool. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java`

## See Also

- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — reglas de `validate()`
- [[origen-de-datos-y-credenciales|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) — `initializeDataSource()`
- [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)) — `createPoolEntry()` y llenado bloqueante
- [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)) — origen de `ConnectionSetupException`
- [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) — lo que sí se puede cambiar tras sellar
- [[apagado-del-pool|Apagado del pool]] ([Apagado del pool](../concepts/apagado-del-pool.md)) — el proceso inverso
- [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)) — inicialización perezosa desde `getConnection()`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general
- [[carga-de-propiedades|Carga de propiedades (PropertyElf)]] ([Carga de propiedades (PropertyElf)](../concepts/carga-de-propiedades.md)) — cómo se puebla la configuración antes de validar
- [[integraciones-jndi-e-hibernate|Integraciones JNDI e Hibernate]] ([Integraciones JNDI e Hibernate](../concepts/integraciones-jndi-e-hibernate.md)) — otras vías que construyen el datasource
- [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)) — registro de métricas durante la construcción

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
