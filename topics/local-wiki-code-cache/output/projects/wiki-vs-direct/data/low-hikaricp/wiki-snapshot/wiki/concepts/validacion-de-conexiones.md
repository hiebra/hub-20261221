---
title: "Validación y preparación de conexiones"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, validacion, network-timeout, jdbc, connection-setup]
aliases: [isConnectionDead, setupConnection, connectionTestQuery, validationTimeout, connectionInitSql, isolateInternalQueries]
summary: "Qué hace PoolBase con cada conexión física: la prepara al crearla (readOnly, autoCommit, aislamiento, catalog, schema, connectionInitSql), detecta una vez las capacidades del driver y la valida con Connection.isValid() o connectionTestQuery bajo validationTimeout."
---

# Validación y preparación de conexiones

> `PoolBase` concentra el trato directo con la conexión física: la preparación inicial (`setupConnection`), la detección de qué soporta el driver, y la comprobación de vida (`isConnectionDead`) que se usa al prestar y en el keepalive. Todo en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`.

## Preparación: `setupConnection(connection)`

En este orden:

1. **Network timeout**: la primera vez (`networkTimeout == UNINITIALIZED`, es decir, -1) lee el valor original del driver y fija `validationTimeout`; en las siguientes solo fija `validationTimeout`.
2. `setReadOnly(isReadOnly)` y `setAutoCommit(isAutoCommit)`, cada uno solo si el valor actual difiere.
3. `checkDriverSupport()` (una sola vez por pool, ver abajo).
4. `setTransactionIsolation()` si el nivel configurado difiere del nivel por defecto del driver.
5. `setCatalog()` y `setSchema()` si están configurados.
6. Ejecuta `connectionInitSql` (si existe) y confirma con `commit()` cuando `isolateInternalQueries` está activo y `autoCommit` es `false`.
7. Restaura el *network timeout* original.

Cualquier `SQLException` se envuelve en `ConnectionSetupException`, que el arranque trata como error definitivo (ver [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md))).

## Detección de capacidades del driver

`checkDriverSupport()` se ejecuta con la primera conexión (`isValidChecked`):

- **Validación**: si no hay `connectionTestQuery` llama a `connection.isValid(max(1, validationTimeout en s))`; si la hay, la ejecuta (y hace `rollback()` cuando se aíslan las consultas internas). Un fallo —incluido `AbstractMethodError` de drivers antiguos— se registra como error y se relanza.
- **Aislamiento por defecto**: guarda `connection.getTransactionIsolation()`; si no se configuró nivel (`transactionIsolation == -1`) adopta ese. Si la consulta falla, registra un aviso y solo relanza cuando el `SQLState` no es `null` y **no** empieza por `08`.

Dos indicadores de tres estados (`UNINITIALIZED = -1`, `FALSE = 0`, `TRUE = 1`) recuerdan el soporte:

| Indicador | Se decide en | Si no hay soporte |
|-----------|--------------|-------------------|
| `isNetworkTimeoutSupported` | `getAndSetNetworkTimeout()` | Log informativo; aviso adicional si `validationTimeout < 1 s` o no es múltiplo de 1 s, porque no podrá respetarse |
| `isQueryTimeoutSupported` | `setQueryTimeout()` | Log informativo |

Una vez marcado `FALSE`, no se vuelve a intentar. `setNetworkTimeout()` solo actúa cuando el indicador es `TRUE`.

### Ejecutor del network timeout

`createNetworkTimeoutExecutor()` elige un ejecutor **síncrono** (`SynchronousExecutor`, ejecuta en el hilo que llama) cuando el nombre de la clase del datasource contiene `Mysql` o la URL contiene `mysql` —un apaño que el código atribuye al bug 75615 de MySQL—. En el resto de casos crea un *cached thread pool* con hilos `<poolName>:network-timeout-executor`, keep-alive de 15 s y `allowCoreThreadTimeOut(true)`.

## Comprobación de vida: `isConnectionDead(connection)`

1. Fija el *network timeout* a `validationTimeout`.
2. Calcula `validationSeconds = max(1000, validationTimeout) / 1000` (mínimo 1 s).
3. Si `isUseJdbc4Validation` (no hay `connectionTestQuery`): devuelve `!connection.isValid(validationSeconds)`.
4. Si hay consulta de prueba: crea un `Statement`, le pone *query timeout* solo si el driver no soporta *network timeout*, y ejecuta la consulta.
5. `finally`: restaura el *network timeout* original y hace `rollback()` si `isolateInternalQueries && !autoCommit`.
6. Cualquier excepción: se guarda en `lastConnectionFailure`, se registra el aviso `Failed to validate connection … Possibly consider using a shorter maxLifetime value.` y se devuelve `true` (muerta).

Se invoca desde [[adquisicion-de-conexiones|la adquisición]] ([la adquisición](../concepts/adquisicion-de-conexiones.md)) (si la conexión lleva más de 500 ms ociosa) y desde el `KeepaliveTask` de [[housekeeper-y-retirada-de-conexiones|retirada de conexiones]] ([retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)).

## Restauración de estado al devolver

`resetConnectionState(connection, proxyConnection, dirtyBits)` deshace solo lo que la aplicación cambió, comparando el estado que recuerda el proxy con el configurado:

| Bit | Condición para restaurar | Acción |
|-----|--------------------------|--------|
| `DIRTY_BIT_READONLY` | estado del proxy ≠ `isReadOnly` | `setReadOnly` |
| `DIRTY_BIT_AUTOCOMMIT` | estado del proxy ≠ `isAutoCommit` | `setAutoCommit` |
| `DIRTY_BIT_ISOLATION` | estado del proxy ≠ `transactionIsolation` | `setTransactionIsolation` |
| `DIRTY_BIT_CATALOG` | `catalog != null` y distinto | `setCatalog` |
| `DIRTY_BIT_NETTIMEOUT` | estado del proxy ≠ `networkTimeout` | `setNetworkTimeout` |
| `DIRTY_BIT_SCHEMA` | `schema != null` y distinto | `setSchema` |

Si se restauró algo, se registra en *debug* `Reset (<lista>) on connection …` con los nombres `readOnly, autoCommit, isolation, catalog, netTimeout, schema`. Si no hay `catalog` o `schema` configurados, un cambio hecho por la aplicación **no** se deshace. El lado del proxy está en [[proxies-jdbc|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)).

## Cierre

`quietlyCloseConnection(connection, reason)` registra el motivo en *debug*, fija un *network timeout* de 15 s si la conexión no está ya cerrada y la cierra con *try-with-resources*, tragándose cualquier excepción.

## Login timeout

`setLoginTimeout(dataSource)` se aplica al inicializar el datasource, salvo que `connectionTimeout == Integer.MAX_VALUE` (lo que ocurre al configurar `connectionTimeout = 0`): `max(MINIMUM_LOGIN_TIMEOUT, segundos(connectionTimeout + 500 ms))`. `MINIMUM_LOGIN_TIMEOUT` vale 1 s y se cambia con `com.zaxxer.hikari.minimumLoginTimeoutSecs`. Si el datasource no lo admite, solo se registra un mensaje informativo.

## See Also

- [[proxies-jdbc|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) — quién fija los *dirty bits*
- [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)) — validación al prestar
- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — validación por keepalive
- [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)) — `newConnection()`
- [[origen-de-datos-y-credenciales|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) — el datasource subyacente
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — `validationTimeout`, `connectionTestQuery`, `connectionInitSql`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — efecto de `ConnectionSetupException` al arrancar

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
