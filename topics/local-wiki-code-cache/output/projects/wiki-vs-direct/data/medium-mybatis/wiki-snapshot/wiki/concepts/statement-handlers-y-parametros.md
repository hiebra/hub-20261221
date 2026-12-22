---
title: "StatementHandlers y enlace de parámetros"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, statement-handler, parameter-handler, jdbc, timeout]
aliases: [StatementHandler, RoutingStatementHandler, BaseStatementHandler, PreparedStatementHandler, SimpleStatementHandler, CallableStatementHandler, StatementUtil, ParameterHandler, DefaultParameterHandler]
confidence: medium-high
volatility: warm
summary: "Cómo MyBatis crea, configura y ejecuta el Statement JDBC (RoutingStatementHandler y sus tres delegados), cómo se calculan timeout y fetchSize, y el orden exacto en que DefaultParameterHandler resuelve el valor, el TypeHandler y el jdbcType de cada parámetro."
---

# StatementHandlers y enlace de parámetros

> El `StatementHandler` es la pieza que, por encargo de un executor, crea el `java.sql.Statement`, le aplica timeout y fetchSize, enlaza los parámetros (delegando en un `ParameterHandler`) y lo ejecuta, entregando el resultado al `ResultSetHandler` y al `KeyGenerator`. Es el punto donde el modelo de mapeo (`MappedStatement`, `BoundSql`) se convierte en llamadas JDBC concretas, por lo que aquí se deciden detalles como qué `prepareStatement` se usa, qué timeout gana o qué tipo JDBC se envía con un `null`.

## Contrato `StatementHandler`

La interfaz define ocho métodos. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/StatementHandler.java`

| Método | Función |
|---|---|
| `prepare(Connection, Integer transactionTimeout)` | Crea el `Statement` y le aplica timeout y fetchSize |
| `parameterize(Statement)` | Enlaza los parámetros |
| `batch(Statement)` | Añade la sentencia al lote JDBC |
| `update(Statement)` | Ejecuta una escritura y devuelve el número de filas |
| `query(Statement, ResultHandler)` | Ejecuta y devuelve una `List` mapeada |
| `queryCursor(Statement)` | Ejecuta y devuelve un `Cursor` |
| `getBoundSql()` | `BoundSql` en uso |
| `getParameterHandler()` | `ParameterHandler` en uso |

El uso típico desde un executor es `prepare` seguido de `parameterize`: `SimpleExecutor.prepareStatement` obtiene la conexión, llama a `handler.prepare(connection, transaction.getTimeout())` y después a `handler.parameterize(stmt)`; luego invoca `update`, `query` o `queryCursor`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` Véase [[executors|Executors]] ([Executors](../concepts/executors.md)).

## Creación y enrutamiento

`Configuration.newStatementHandler` siempre construye un `RoutingStatementHandler` y lo pasa por `interceptorChain.pluginAll`, de modo que los plugins envuelven al enrutador y no a los delegados. Lo mismo ocurre con `newParameterHandler` (que pide el handler al `LanguageDriver` del statement con `mappedStatement.getLang().createParameterHandler(...)`) y con `newResultSetHandler` (que crea un `DefaultResultSetHandler`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` Véase [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)).

El `XMLLanguageDriver` devuelve un `DefaultParameterHandler`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLLanguageDriver.java`

`RoutingStatementHandler` no hace nada propio: en el constructor elige un delegado según `ms.getStatementType()` y reenvía todos los métodos. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/RoutingStatementHandler.java`

| `StatementType` | Delegado |
|---|---|
| `STATEMENT` | `SimpleStatementHandler` |
| `PREPARED` | `PreparedStatementHandler` |
| `CALLABLE` | `CallableStatementHandler` |
| otro valor | `ExecutorException("Unknown statement type: " + tipo)` |

El tipo por defecto de un `MappedStatement` es `StatementType.PREPARED` y su `resultSetType` por defecto es `ResultSetType.DEFAULT`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java`

## `BaseStatementHandler`: lo común a los tres

### Constructor

El constructor guarda `configuration`, `executor`, `mappedStatement`, `rowBounds`, el `TypeHandlerRegistry` y el `ObjectFactory`. Después: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java`

1. Si el `boundSql` recibido es `null`, llama primero a `generateKeys(parameterObject)` y **después** calcula `boundSql = mappedStatement.getBoundSql(parameterObject)` (comentario del código: "issue #435, get the key before calculating the statement"). Así un `<selectKey order="BEFORE">` puede rellenar el parámetro antes de que se evalúe el SQL.
2. Crea el `ParameterHandler` con `configuration.newParameterHandler(mappedStatement, parameterObject, boundSql)`.
3. Crea el `ResultSetHandler` con `configuration.newResultSetHandler(executor, mappedStatement, rowBounds, parameterHandler, resultHandler, boundSql)`.

`generateKeys` invoca `keyGenerator.processBefore(executor, mappedStatement, null, parameter)` (el `Statement` es `null` en ese momento) rodeado de `ErrorContext.instance().store()` y `recall()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java`

Consecuencia: `processBefore` solo se ejecuta cuando el handler se crea sin `BoundSql`. `SimpleExecutor.doUpdate` pasa `null` como `boundSql` (y `RowBounds.DEFAULT`, `resultHandler` `null`), mientras que `doQuery` y `doQueryCursor` pasan el `BoundSql` ya calculado. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` Véase [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)).

### `prepare`

`prepare(connection, transactionTimeout)` registra el SQL en `ErrorContext`, llama al método abstracto `instantiateStatement(connection)`, luego a `setStatementTimeout` y a `setFetchSize`, y devuelve el statement. Si algo falla cierra el statement (ignorando la `SQLException` del cierre) y: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java`

- una `SQLException` se relanza tal cual;
- cualquier otra `Exception` se envuelve en `ExecutorException("Error preparing statement.  Cause: " + e)`.

### Timeout

`setStatementTimeout` calcula el `queryTimeout` con esta prioridad: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java`

1. `mappedStatement.getTimeout()` si no es `null`;
2. si no, `configuration.getDefaultStatementTimeout()` si no es `null`;
3. si no, queda `null` y no se llama a `stmt.setQueryTimeout`.

`defaultStatementTimeout` no tiene valor inicial (`Integer` nulo) en `Configuration`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

A continuación siempre se llama a `StatementUtil.applyTransactionTimeout(stmt, queryTimeout, transactionTimeout)`, cuya lógica es: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/StatementUtil.java`

| Condición | Efecto |
|---|---|
| `transactionTimeout == null` | No hace nada |
| `queryTimeout == null` | `stmt.setQueryTimeout(transactionTimeout)` |
| `queryTimeout == 0` | `stmt.setQueryTimeout(transactionTimeout)` |
| `transactionTimeout < queryTimeout` | `stmt.setQueryTimeout(transactionTimeout)` |
| en otro caso (`queryTimeout` distinto de `null` y de 0, y `transactionTimeout >= queryTimeout`) | Se conserva el `queryTimeout` ya aplicado |

Es decir, el timeout de la transacción solo recorta: gana el menor de los dos, y un `queryTimeout` de 0 (sin límite) se sustituye por el de la transacción. El `transactionTimeout` lo aporta el executor con `transaction.getTimeout()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` Véase [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)).

### Fetch size

`setFetchSize` usa `mappedStatement.getFetchSize()` si no es `null`; si lo es, usa `configuration.getDefaultFetchSize()` si no es `null`; si ambos son `null` no toca el statement. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java` `defaultFetchSize` tampoco tiene valor inicial. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

## Los tres delegados

### Qué statement JDBC se instancia

| Handler | `resultSetType == DEFAULT` | Otro `resultSetType` |
|---|---|---|
| `SimpleStatementHandler` | `connection.createStatement()` | `connection.createStatement(tipo, ResultSet.CONCUR_READ_ONLY)` |
| `PreparedStatementHandler` | `connection.prepareStatement(sql)` | `connection.prepareStatement(sql, tipo, ResultSet.CONCUR_READ_ONLY)` |
| `CallableStatementHandler` | `connection.prepareCall(sql)` | `connection.prepareCall(sql, tipo, ResultSet.CONCUR_READ_ONLY)` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/SimpleStatementHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/PreparedStatementHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/CallableStatementHandler.java`

Los valores de `ResultSetType` son `DEFAULT(-1)`, `FORWARD_ONLY`, `SCROLL_INSENSITIVE` y `SCROLL_SENSITIVE` (estos tres con la constante `ResultSet.TYPE_*` correspondiente). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultSetType.java`

`PreparedStatementHandler.instantiateStatement` comprueba **antes** el generador de claves: si `mappedStatement.getKeyGenerator() instanceof Jdbc3KeyGenerator`, ignora el `resultSetType` y usa `prepareStatement(sql, Statement.RETURN_GENERATED_KEYS)` cuando `getKeyColumns()` es `null`, o `prepareStatement(sql, keyColumnNames)` cuando hay columnas de clave. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/PreparedStatementHandler.java`

### Ejecución

| Operación | `SimpleStatementHandler` | `PreparedStatementHandler` | `CallableStatementHandler` |
|---|---|---|---|
| `parameterize` | No hace nada (`// N/A`) | `parameterHandler.setParameters(ps)` | `registerOutputParameters(cs)` y después `parameterHandler.setParameters(cs)` |
| `batch` | `statement.addBatch(sql)` | `ps.addBatch()` | `cs.addBatch()` |
| `query` | `statement.execute(sql)` + `handleResultSets` | `ps.execute()` + `handleResultSets` | `cs.execute()` + `handleResultSets` + `handleOutputParameters` |
| `queryCursor` | `statement.execute(sql)` + `handleCursorResultSets` | `ps.execute()` + `handleCursorResultSets` | `cs.execute()` + `handleCursorResultSets` + `handleOutputParameters` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/SimpleStatementHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/PreparedStatementHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/CallableStatementHandler.java`

Todos usan `execute()` (no `executeQuery`/`executeUpdate`) y, en `update`, obtienen las filas con `getUpdateCount()`. El parámetro `resultHandler` de `query` no se usa en ningún delegado: el `ResultHandler` efectivo es el que se pasó al constructor y quedó dentro del `ResultSetHandler`. Véase [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) y [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)).

`update` difiere en el tratamiento de las claves generadas:

- `SimpleStatementHandler.update`: si el generador es `instanceof Jdbc3KeyGenerator` ejecuta `statement.execute(sql, Statement.RETURN_GENERATED_KEYS)` y llama a `processAfter`; si es `instanceof SelectKeyGenerator` ejecuta `statement.execute(sql)` y llama a `processAfter`; con cualquier otro generador ejecuta `statement.execute(sql)` y **no** llama a `processAfter`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/SimpleStatementHandler.java`
- `PreparedStatementHandler.update`: `ps.execute()`, `getUpdateCount()` y siempre `keyGenerator.processAfter(executor, mappedStatement, ps, boundSql.getParameterObject())`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/PreparedStatementHandler.java`
- `CallableStatementHandler.update`: igual que el anterior y además `resultSetHandler.handleOutputParameters(cs)` después del generador de claves. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/CallableStatementHandler.java`

### Parámetros de salida de `CallableStatementHandler`

`registerOutputParameters` recorre `boundSql.getParameterMappings()` y, para cada mapping con modo `OUT` o `INOUT` (posición JDBC `i + 1`): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/CallableStatementHandler.java`

- si `getJdbcType()` es `null` lanza `ExecutorException("The JDBC Type must be specified for output parameter.  Parameter: " + property)`;
- si `getNumericScale() != null` y el tipo es `JdbcType.NUMERIC` o `JdbcType.DECIMAL`: `registerOutParameter(i + 1, TYPE_CODE, numericScale)`;
- si no, y `getJdbcTypeName()` es `null`: `registerOutParameter(i + 1, TYPE_CODE)`;
- si no: `registerOutParameter(i + 1, TYPE_CODE, jdbcTypeName)`.

## `ParameterHandler` y `DefaultParameterHandler`

La interfaz `ParameterHandler` tiene dos métodos: `getParameterObject()` y `setParameters(PreparedStatement)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/parameter/ParameterHandler.java`

`DefaultParameterHandler.setParameters` fija en `ErrorContext` la actividad `"setting parameters"` y el id del `ParameterMap`, y recorre `boundSql.getParameterMappings()` (si la lista es `null` no hace nada). Los mappings con `ParameterMode.OUT` se saltan; los `IN` e `INOUT` se enlazan en la posición `i + 1`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/DefaultParameterHandler.java`

### Paso 1: tipo JDBC "real"

`jdbcType` es el del `ParameterMapping`. Si es `null`, se calcula un `actualJdbcType` con `getParamJdbcType(ps, i + 1)`, que consulta `ps.getParameterMetaData()` (se pide una sola vez y se cachea en el handler) y traduce `getParameterType(índice)` con `JdbcType.forCode`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/DefaultParameterHandler.java`

- Si `configuration.isIgnoreParameterMetaData()` es `true`, el constructor instala un `ParameterMetaData` nulo interno (`NULL_PARAM_METADATA`) y `getParamJdbcType` devuelve siempre `null` sin consultar al driver.
- Si el driver lanza `SQLException`, se devuelve `null`; además, si el fallo ocurrió al obtener los metadatos (campo aún `null`), se instala `NULL_PARAM_METADATA` para no volver a intentarlo.

El setting `ignoreParameterMetaData` vale `false` por defecto. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

### Paso 2: orden de resolución del valor

Se evalúa en este orden y gana la primera rama que aplica: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/DefaultParameterHandler.java`

| # | Condición | Valor | Efecto sobre el `TypeHandler` |
|---|---|---|---|
| 1 | `parameterMapping.hasValue()` | `parameterMapping.getValue()` | Si el valor es `null` y el mapping no trae handler, se busca `typeHandlerRegistry.getTypeHandler(javaType del mapping, actualJdbcType)` |
| 2 | `boundSql.hasAdditionalParameter(propertyName)` | `boundSql.getAdditionalParameter(propertyName)` | Ninguno (comentario: "issue #448 ask first for additional params") |
| 3 | `parameterObject == null` | `null` | Ninguno |
| 4 | Existe `typeHandlerRegistry.getTypeHandler(parameterObject.getClass(), actualJdbcType)` | El propio `parameterObject` completo | Ese handler **sustituye** al del mapping |
| 5 | En otro caso | `MetaObject.getValue(propertyName)` sobre el parámetro (el `MetaObject` se crea una vez por handler) | Si el mapping no trae handler se intenta deducir el tipo declarado (ver abajo) |

En la rama 5, cuando el mapping no trae `TypeHandler`:

- Si el statement tiene `ParamNameResolver` y la clase del parámetro es exactamente `MapperMethod.ParamMap`, se pide `paramNameResolver.getType(propertyName)`. Si es una `Class`: cuando la propiedad tiene parte hija (`PropertyTokenizer.hasNext()`, p. ej. `user.name`) se toma el tipo genérico del getter de esa parte hija si la clase lo tiene (`MetaClass.hasGetter`); cuando no tiene parte hija, el tipo es la propia clase del parámetro. Si no es una `Class`, se usa ese `Type` directamente. Los `MetaClass` se cachean por clase en el handler. En esta rama solo se anota `propertyGenericType`; el handler se busca en el paso 3.
- En cualquier otro caso se intenta `paramMetaObject.getGenericGetterType(propertyName).getKey()` y, con ese tipo, `typeHandlerRegistry.getTypeHandler(tipo, actualJdbcType, null)`. Cualquier excepción se ignora ("Not always resolvable").

Véase [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)).

### Paso 3: `TypeHandler` final y `jdbcType` para `null`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/DefaultParameterHandler.java`

- **Valor `null`**: si el `jdbcType` del mapping es `null` se usa `configuration.getJdbcTypeForNull()`; si aún no hay handler se usa `ObjectTypeHandler.INSTANCE`.
- **Valor no `null` sin handler**: si no se dedujo tipo declarado, se anota la clase en tiempo de ejecución del valor; si sí se dedujo, se busca `getTypeHandler(propertyGenericType, actualJdbcType, null)`. Si sigue sin handler se busca por la clase real del valor, `getTypeHandler(valueClass, actualJdbcType, null)` (comentario: el tipo declarado puede ser demasiado genérico, p. ej. `Object`).
- Si todavía no hay handler: `typeHandlerRegistry.getTypeHandler(actualJdbcType)`.
- Si no se encuentra ninguno: `TypeException("Could not find type handler for Java type '<tipo>' nor JDBC type '<actualJdbcType>'")`.

`jdbcTypeForNull` vale `JdbcType.OTHER` por defecto. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

Finalmente se llama a `typeHandler.setParameter(ps, i + 1, value, jdbcType)`. El `jdbcType` que se pasa es el del mapping (o `jdbcTypeForNull` si el valor era `null` y el mapping no lo declaraba), **no** el `actualJdbcType` obtenido de los metadatos: este último solo se usa para elegir handler. Una `TypeException` o `SQLException` en esa llamada se envuelve en `TypeException("Could not set parameters for mapping: " + parameterMapping + ". Cause: " + e)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/DefaultParameterHandler.java` Véase [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)).

### Observaciones

- En la rama 4 el parámetro completo se enlaza aunque el mapping nombre una propiedad: si la clase del objeto parámetro tiene `TypeHandler` registrado (un `String`, un `Integer`...), `propertyName` no se evalúa y el handler declarado en el mapping se descarta. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/DefaultParameterHandler.java`
- `setParameters` no declara `throws SQLException` en la implementación aunque la interfaz sí; los errores salen como `TypeException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/DefaultParameterHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/parameter/ParameterHandler.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — dónde encaja el StatementHandler en el flujo de una llamada
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — quién crea y usa los StatementHandlers
- [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)) — `processBefore`/`processAfter` invocados desde los handlers
- [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) — destino de `query` y de los parámetros OUT
- [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) — registro del que salen los handlers de parámetros
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — `BoundSql` y `ParameterMapping`
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — `defaultStatementTimeout`, `defaultFetchSize`, `jdbcTypeForNull`
- [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)) — artículo relacionado que remite a este
- [[logging|Logging]] ([Logging](../concepts/logging.md)) — artículo relacionado que remite a este
- [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)) — artículo relacionado que remite a este
- [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) — artículo relacionado que remite a este
- [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/executor/statement/StatementHandler.java, RoutingStatementHandler.java, BaseStatementHandler.java, SimpleStatementHandler.java, PreparedStatementHandler.java, CallableStatementHandler.java, StatementUtil.java (mismo paquete); src/main/java/org/apache/ibatis/executor/parameter/ParameterHandler.java; src/main/java/org/apache/ibatis/scripting/defaults/DefaultParameterHandler.java; src/main/java/org/apache/ibatis/scripting/xmltags/XMLLanguageDriver.java; src/main/java/org/apache/ibatis/executor/SimpleExecutor.java; src/main/java/org/apache/ibatis/session/Configuration.java; src/main/java/org/apache/ibatis/mapping/MappedStatement.java; src/main/java/org/apache/ibatis/mapping/ResultSetType.java; src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java
