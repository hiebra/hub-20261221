---
title: "Mapeo de resultados (ResultSetHandler)"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, resultset, automapping, nested-resultmap, discriminator, rowbounds]
aliases: [ResultSetHandler, DefaultResultSetHandler, ResultSetWrapper, DefaultResultHandler, DefaultMapResultHandler, DefaultResultContext, ResultMapException, PendingConstructorCreation, automapping, resultOrdered]
confidence: medium-high
volatility: warm
summary: "Cómo DefaultResultSetHandler convierte los ResultSet JDBC en objetos: recorrido de result sets, RowBounds, creación de instancias (constructores, automapping por firma), automapping de propiedades, consultas y result maps anidados, discriminadores, claves de fila, resultOrdered, múltiples result sets y parámetros de salida. Incluye ResultSetWrapper y los ResultHandler por defecto."
---

# Mapeo de resultados (ResultSetHandler)

> `DefaultResultSetHandler` es la única implementación de `ResultSetHandler` y concentra toda la lógica que transforma filas JDBC en objetos según un `ResultMap`: decide cómo instanciar el objeto, qué columnas se automapean, cuándo se lanza una consulta anidada (o se difiere con carga perezosa), cómo se agrupan las filas de un join en un mismo objeto padre y cómo se enlazan result sets múltiples. Casi todos los settings de mapeo (`autoMappingBehavior`, `callSettersOnNulls`, `returnInstanceForEmptyRow`, `safeRowBoundsEnabled`...) se consultan aquí.

## Contrato y creación

`ResultSetHandler` declara tres métodos: `handleResultSets(Statement)` (devuelve `List`), `handleCursorResultSets(Statement)` (devuelve `Cursor`) y `handleOutputParameters(CallableStatement)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/ResultSetHandler.java`

La instancia la crea `Configuration.newResultSetHandler`, que construye un `DefaultResultSetHandler(executor, mappedStatement, parameterHandler, resultHandler, boundSql, rowBounds)` y lo pasa por la cadena de plugins. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` Se crea uno por cada `StatementHandler`, es decir, por cada ejecución (véase [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md))).

El handler mantiene estado mutable durante el procesamiento: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

| Campo | Uso |
|---|---|
| `nestedResultObjects` (`Map<CacheKey, Object>`) | Objetos ya construidos por clave de fila combinada, para agrupar filas de joins |
| `ancestorObjects` (`Map<String, Object>`) | Objeto en construcción por id de result map, para referencias circulares |
| `previousRowValue` | Último objeto pendiente de entregar entre llamadas (modo `resultOrdered` / cursores) |
| `nextResultMaps`, `pendingRelations` | Enlace de result sets múltiples |
| `autoMappingsCache`, `constructorAutoMappingColumns` | Caché de automapeos por `resultMapId + ":" + columnPrefix` |
| `useConstructorMappings` | Flag temporal: el último objeto se creó con argumentos de constructor |
| `pendingPccRelations` | Propiedades que contienen creaciones por constructor pendientes |
| `DEFERRED` | Centinela estático: "el valor se asignará más tarde" |

## `ResultSetWrapper`

Envuelve un `ResultSet` y cachea sus metadatos. En el constructor recorre las columnas y guarda, por posición: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/ResultSetWrapper.java`

- el nombre: `metaData.getColumnLabel(i)` si `configuration.isUseColumnLabel()`, si no `getColumnName(i)`;
- el `JdbcType` (`JdbcType.forCode(metaData.getColumnType(i))`);
- el nombre de clase Java (`getColumnClassName(i)`, que puede ser `null`).

`useColumnLabel` vale `true` por defecto. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

Otros comportamientos: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/ResultSetWrapper.java`

- `getJdbcType(columnName)` busca la columna sin distinguir mayúsculas (`equalsIgnoreCase`) y devuelve `null` si no existe.
- `getMappedColumnNames(resultMap, prefix)` y `getUnmappedColumnNames(resultMap, prefix)` reparten las columnas del result set en "mapeadas" (su nombre en mayúsculas, `Locale.ENGLISH`, está en `resultMap.getMappedColumns()` con el prefijo en mayúsculas antepuesto) y "no mapeadas" (nombre original). El resultado se cachea con la clave `resultMap.getId() + ":" + columnPrefix`.
- `getTypeHandler(propertyType, columnName)` cachea por columna y tipo, y resuelve así:
  1. columna inexistente → `ObjectTypeHandler.INSTANCE`;
  2. `typeHandlerRegistry.getTypeHandler(propertyType, jdbcType, null)` si existe;
  3. se resuelve la clase Java de la columna (`Resources.classForName`; `null` si falla o no hay nombre). Si hay `propertyType` y clase de columna y **no** se cumple que `propertyType` sea una `Class` asignable desde la clase de la columna, devuelve `null` ("Clearly incompatible");
  4. handler por (clase de la columna, `jdbcType`); si no, handler por `jdbcType`; si no, `ObjectTypeHandler.INSTANCE`.

## Recorrido de los result sets: `handleResultSets`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

1. Fija en `ErrorContext` la actividad `"handling results"` y el id del statement.
2. `getFirstResultSet(stmt)`: llama a `stmt.getResultSet()` (si lanza `SQLException` la guarda: Oracle lanza ORA-17283 con cursores implícitos). Mientras sea `null`, avanza con `stmt.getMoreResults()`; termina cuando obtiene un result set o cuando `getMoreResults()` es `false` y `getUpdateCount() == -1`. Si este bucle lanza, se relanza la primera excepción guardada si la había. Devuelve un `ResultSetWrapper` o `null`.
3. `validateResultMapsCount`: si hay result set y el statement tiene menos de 1 result map lanza `ExecutorException("A query was run and no Result Maps were found for the Mapped Statement '<id>'. 'resultType' or 'resultMap' must be specified when there is no corresponding method.")`.
4. Primer bucle: mientras haya result set y queden result maps, procesa el result set `n` con el result map `n` (`handleResultSet`), obtiene el siguiente con `getNextResultSet` y limpia `nestedResultObjects`.
5. Segundo bucle, solo si `mappedStatement.getResultSets()` no es `null`: sigue con el mismo contador; para el result set de índice `n` busca en `nextResultMaps` el mapping padre registrado con el nombre `resultSets[n]`. Si existe, procesa el result set con el result map anidado de ese mapping y lo enlaza a los padres; si no existe, lo salta.
6. Devuelve `collapseSingleResultList`: si la lista de resultados tiene exactamente un elemento devuelve ese elemento (la lista del único result set); en otro caso devuelve la lista de listas.

`getNextResultSet` tolera drivers defectuosos: evalúa `!(!stmt.getMoreResults() && stmt.getUpdateCount() == -1)` (el código advierte que no se debe "mejorar" la condición), se llama recursivamente si `getResultSet()` devuelve `null`, y ante cualquier `Exception` devuelve `null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

`handleResultSet` elige el `ResultHandler` y siempre cierra el `ResultSet` en `finally` (ignorando la `SQLException` del cierre): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

| Situación | Handler usado | `RowBounds` | Resultado |
|---|---|---|---|
| Hay `parentMapping` (result set hijo) | `null` (los objetos se enlazan a sus padres) | `RowBounds.DEFAULT` | Nada se añade a la lista |
| Sin `ResultHandler` de usuario | `new DefaultResultHandler(objectFactory)` | Los del handler | Su lista se añade a `multipleResults` |
| Con `ResultHandler` de usuario | El del usuario | Los del handler | Nada se añade (la lista devuelta queda vacía) |

## Filas, `RowBounds` y handlers

`handleRowValues` bifurca según `resultMap.hasNestedResultMaps()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java` Ese flag es `true` cuando algún mapping tiene `nestedResultMapId`, no tiene `resultSet` y su `jdbcType` no es `CURSOR`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMap.java`

Si hay result maps anidados se hacen antes dos comprobaciones: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

| Método | Condición de fallo | Excepción |
|---|---|---|
| `ensureNoRowBounds` | `safeRowBoundsEnabled` y `rowBounds != null` y (`limit < RowBounds.NO_ROW_LIMIT` o `offset > RowBounds.NO_ROW_OFFSET`) | `ExecutorException("Mapped Statements with nested result mappings cannot be safely constrained by RowBounds. Use safeRowBoundsEnabled=false setting to bypass this check.")` |
| `checkResultHandler` | Hay `ResultHandler` de usuario y `safeResultHandlerEnabled` y el statement no es `resultOrdered` | `ExecutorException("Mapped Statements with nested result mappings cannot be safely used with a custom ResultHandler. Use safeResultHandlerEnabled=false setting to bypass this check or ensure your statement returns ordered data and set resultOrdered=true on it.")` |

Valores por defecto: `safeRowBoundsEnabled = false`, `safeResultHandlerEnabled = true`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` `NO_ROW_OFFSET` vale `0` y `NO_ROW_LIMIT` vale `Integer.MAX_VALUE`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/RowBounds.java`

La paginación es en memoria: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

- `skipRows`: si el tipo del result set no es `TYPE_FORWARD_ONLY` y el offset no es `NO_ROW_OFFSET`, llama a `rs.absolute(offset)`; si es forward-only llama a `rs.next()` `offset` veces (o hasta que no haya más filas).
- `shouldProcessMoreRows`: continúa mientras `!context.isStopped()` y `context.getResultCount() < rowBounds.getLimit()`. El límite cuenta **objetos entregados al handler**, no filas.
- El bucle de filas exige además `!resultSet.isClosed() && resultSet.next()`.

Para un result map simple, cada fila: se resuelve el discriminador, se obtiene el valor con `getRowValue` y se entrega con `storeObject`. `storeObject` enlaza con los padres si hay `parentMapping` (`linkToParents`) o, si no, incrementa el contexto (`resultContext.nextResultObject`) y llama a `resultHandler.handleResult(resultContext)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

### Clases de `executor/result`

| Clase | Comportamiento |
|---|---|
| `DefaultResultContext` | Guarda `resultObject`, `resultCount` (empieza en 0, `nextResultObject` lo incrementa) y `stopped` (`stop()` lo pone a `true`) |
| `DefaultResultHandler` | Acumula cada objeto en una lista; con `ObjectFactory` la lista es `objectFactory.create(List.class)`, sin él un `ArrayList` |
| `DefaultMapResultHandler<K,V>` | Crea el mapa con `objectFactory.create(Map.class)`; por cada resultado obtiene la clave con `MetaObject.getValue(mapKey)` y hace `put`, de modo que claves repetidas se sobrescriben |
| `ResultMapException` | `PersistenceException` específica de mapeo |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/result/DefaultResultContext.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/result/DefaultResultHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/result/DefaultMapResultHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/result/ResultMapException.java`

## Construcción de un objeto por fila (`getRowValue`)

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

1. `createResultObject` instancia el objeto (siguiente apartado).
2. Si el objeto no es `null` y el tipo del result map **no** tiene `TypeHandler` (`hasTypeHandlerForResultObject`: con una sola columna se pregunta por tipo + `JdbcType` de esa columna; con varias, solo por tipo):
   - `foundValues` parte de `useConstructorMappings`;
   - si `shouldApplyAutomaticMappings`, aplica el automapping;
   - aplica los mappings de propiedad explícitos;
   - `foundValues` también es `true` si `lazyLoader.size() > 0`;
   - si no se encontró ningún valor y `returnInstanceForEmptyRow` es `false`, el resultado de la fila es `null`.

`returnInstanceForEmptyRow` y `callSettersOnNulls` valen `false` por defecto. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

### Cómo se instancia (`createResultObject`)

Se prueba en este orden: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

| # | Condición | Acción |
|---|---|---|
| 1 | El tipo resultado tiene `TypeHandler` | `createPrimitiveResultObject`: lee una sola columna, la del primer `ResultMapping` (con prefijo) si el result map tiene mappings, o la primera columna del result set si no |
| 2 | Hay mappings de constructor | `createParameterizedResultObject` |
| 3 | El tipo es interfaz o tiene constructor por defecto | `objectFactory.create(resultType)` |
| 4 | `shouldApplyAutomaticMappings(resultMap, false)` | `createByConstructorSignature` (automapping de constructor) |
| 5 | Ninguna | `ExecutorException("Do not know how to create an instance of " + resultType)` |

Después, si el objeto no es `null` ni de tipo con `TypeHandler` y algún mapping de propiedad tiene `nestedQueryId` y `isLazy()`, el objeto se sustituye por un proxy: `configuration.getProxyFactory().createProxy(resultObject, lazyLoader, configuration, objectFactory, constructorArgTypes, constructorArgs)`. Véase [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)). Al final `useConstructorMappings = resultObject != null && !constructorArgTypes.isEmpty()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

**Constructor explícito** (`createParameterizedResultObject`). Para cada mapping de constructor el valor se obtiene, por orden: consulta anidada (`getNestedQueryConstructorValue`, que siempre carga de inmediato con `ResultLoader.loadResult()`); cursor anidado si `jdbcType == CURSOR` (a colección si el tipo del parámetro es colección, o primer elemento si no); result map anidado (`getRowValue` con el prefijo de columna); o `TypeHandler` del mapping (si no tiene, `typeHandlerRegistry.getTypeHandler(javaType, jdbcType de la columna)`). Una `ResultMapException` o `SQLException` se envuelve en `ExecutorException("Could not process result for mapping: " + constructorMapping)`. Si **todos** los argumentos son `null` el método devuelve `null` (no se crea objeto). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

**Automapping de constructor** (`findConstructorForAutomapping`). Se consideran los constructores declarados no sintéticos: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

- ninguno → `ExecutorException("No constructor found in <clase> matching <classNames de las columnas>")`;
- exactamente uno → ese;
- varios y uno anotado con `@AutomapConstructor` → ese (si hay más de uno anotado: `ExecutorException("@AutomapConstructor should be used in only one constructor.")`);
- varios sin anotar y `argNameBasedConstructorAutoMapping` activo → `ExecutorException("'argNameBasedConstructorAutoMapping' is enabled and the class '<clase>' has multiple constructors, so @AutomapConstructor must be added to one of the constructors.")`;
- varios sin anotar en modo normal → cualquiera (`findAny`) cuyo número de parámetros sea igual al número de columnas y para el que exista `TypeHandler` de cada par (tipo de parámetro `i`, `JdbcType` de la columna `i`).

Con el constructor elegido hay dos modos: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

- **Por orden de columnas** (por defecto): si el constructor tiene más parámetros que columnas lanza `ExecutorException("Constructor auto-mapping of '<ctor>' failed. The constructor takes '<n>' arguments, but there are only '<m>' columns in the result set.")`; en otro caso el parámetro `i` toma la columna `i`.
- **Por nombre de argumento** (`argNameBasedConstructorAutoMapping = true`): el nombre es el valor de `@Param` o, si no hay, `param.getName()`. Una columna casa si, tras quitar el prefijo, es igual sin distinguir mayúsculas al nombre (eliminando `_` de la columna cuando `mapUnderscoreToCamelCase` está activo). El bucle sobre columnas no se detiene en la primera coincidencia, así que cada columna que case añade un argumento. Las columnas usadas se anotan para excluirlas del automapping de propiedades. Si se encontró algún valor pero hay menos argumentos que parámetros: `ExecutorException("Constructor auto-mapping of '<ctor>' failed because '<args que faltan>' were not found in the result set; Available columns are '<cols>' and mapUnderscoreToCamelCase is '<bool>'.")`.

En ambos modos el objeto se crea solo si se encontró algún valor no nulo o `returnInstanceForEmptyRow` es `true`; si no, se devuelve `null`. `argNameBasedConstructorAutoMapping` vale `false` por defecto. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

### Automapping de propiedades

`shouldApplyAutomaticMappings` decide: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

| `resultMap.getAutoMapping()` | Result map sin anidados | Result map con anidados |
|---|---|---|
| no `null` | Ese valor | Ese valor |
| `null` | `autoMappingBehavior != NONE` | `autoMappingBehavior == FULL` |

El valor por defecto de `autoMappingBehavior` es `PARTIAL` y el de `autoMappingUnknownColumnBehavior` es `NONE`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

`createAutomaticMappings` calcula (y cachea) la lista de automapeos a partir de las columnas no mapeadas, menos las ya consumidas por el automapping de constructor por nombre: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

1. Con prefijo de columna, se ignoran las columnas cuyo nombre en mayúsculas no empieza por el prefijo y al resto se les quita.
2. `metaObject.findProperty(nombre, mapUnderscoreToCamelCase)` busca la propiedad; debe existir y tener setter.
3. Si la propiedad ya está en `resultMap.getMappedProperties()` se salta.
4. Se pide el handler a `rsw.getTypeHandler(tipo genérico del setter, columna)`. Si existe se registra el automapeo (anotando si el tipo es primitivo).
5. Si no hay handler, o si no hay propiedad/setter, se llama a `configuration.getAutoMappingUnknownColumnBehavior().doAction(...)`.

`mapUnderscoreToCamelCase` vale `false` por defecto. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

| `AutoMappingUnknownColumnBehavior` | Acción |
|---|---|
| `NONE` | Nada |
| `WARNING` | `log.warn` con el mensaje |
| `FAILING` | `SqlSessionException` con el mensaje |

El mensaje es `"Unknown column is detected on '<statementId>' auto-mapping. Mapping parameters are [columnName=...,propertyName=...,propertyType=...]"`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/AutoMappingUnknownColumnBehavior.java`

Al aplicar (`applyAutomaticMappings`), un valor no nulo marca `foundValues`; el setter se invoca si el valor no es `null`, o si `callSettersOnNulls` está activo y la propiedad no es primitiva. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

### Mappings de propiedad explícitos

`applyPropertyMappings` procesa un mapping si es compuesto (`isCompositeResult()`), o su columna (con prefijo, en mayúsculas) está entre las mapeadas del result set, o tiene `resultSet`. Si el mapping tiene `nestedResultMapId` y su `jdbcType` no es `CURSOR`, su atributo `column` se ignora. Un mapping sin `property` se evalúa pero no se asigna (issue #541). El valor `DEFERRED` cuenta como encontrado sin asignar nada. La regla de `callSettersOnNulls` es la misma que en el automapping. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

`getPropertyMappingValue` obtiene el valor así: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

| Caso | Valor |
|---|---|
| `nestedQueryId != null` | `getNestedQueryMappingValue` (consulta anidada) |
| `jdbcType == CURSOR` | Procesa el `ResultSet` anidado de la columna con el result map anidado y lo enlaza a la propiedad |
| `resultSet != null` | `addPendingChildRelation` y `DEFERRED` |
| Otro | `TypeHandler` del mapping; si no tiene, `rsw.getTypeHandler(tipo, columna)` con el tipo genérico del setter (si es `Object`, el `javaType` del mapping). Sin handler: `ExecutorException("No type handler found for '<tipo>' and JDBC type '<jdbcType>'")` |

## Consultas anidadas (nested select)

El parámetro de la consulta anidada se prepara con `prepareParameterForNestedQuery`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

- **Clave simple**: se lee la columna con `rsw.getTypeHandler(null, columna)`; el tipo de parámetro del statement anidado se ignora.
- **Clave compuesta**: se instancia el parámetro (un `HashMap` si el tipo es `null` o `ParamMap`; si no, `objectFactory.create(tipo)`) y se asigna cada propiedad cuyo valor no sea `null`. Si ninguna tiene valor, el parámetro es `null`.

Si el parámetro es `null` la consulta no se ejecuta y el valor es `null` (issues #353 y #560). En otro caso se calcula el `BoundSql` y la `CacheKey` de la consulta anidada (`RowBounds.DEFAULT`) y: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

| Situación (mapping de propiedad) | Acción | Valor devuelto |
|---|---|---|
| `executor.isCached(nestedQuery, key)` | `executor.deferLoad(nestedQuery, metaResultObject, property, key, targetType)` | `DEFERRED` |
| No cacheada y `propertyMapping.isLazy()` | `lazyLoader.addLoader(property, metaResultObject, resultLoader)` | `DEFERRED` |
| No cacheada y no lazy | `resultLoader.loadResult()` | El resultado |

En mappings de constructor no hay diferido ni carga perezosa: siempre `loadResult()`. Véase [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) para `deferLoad`.

## Discriminadores

`resolveDiscriminatedResultMap` itera mientras el result map actual tenga discriminador: lee el valor de la columna del discriminador (con el `TypeHandler` del mapping o, si no tiene, el del registro para su `javaType` y el `JdbcType` de la columna), y busca `discriminator.getMapIdFor(String.valueOf(value))`. Si la configuración no tiene un result map con ese id, se queda con el actual. Si lo tiene, pasa a él y continúa con su discriminador, salvo que sea el mismo discriminador que el anterior o que el id ya se haya visitado (protección contra ciclos). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java` Un valor `null` se busca como la cadena `"null"` por el uso de `String.valueOf`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

## Result maps anidados (joins)

### Bucle principal y `resultOrdered`

`handleRowValuesForNestedResultMap` calcula por cada fila el result map discriminado y su clave de fila (`createRowKey`), y busca en `nestedResultObjects` un objeto parcial con esa clave; si no existe, la fila inicia un objeto nuevo. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

| Modo | Comportamiento por fila | Al terminar |
|---|---|---|
| `resultOrdered = false` | Construye o completa el objeto; si la fila es nueva lo entrega al handler de inmediato (el objeto se sigue completando con filas posteriores) | Si hay valor, se guarda en `previousRowValue` |
| `resultOrdered = true` | Si la fila es nueva y hay un objeto anterior, vacía `nestedResultObjects` y entrega el **anterior**; luego construye o completa el actual | Si hay valor y `shouldProcessMoreRows` sigue siendo cierto, entrega el último y pone `previousRowValue = null`; si no, lo guarda en `previousRowValue` |
| Colecciones en constructor | Ver "Colecciones inyectadas por constructor" | Crea y entrega la última creación pendiente |

La variable de trabajo arranca con `previousRowValue`, lo que permite reanudar el procesamiento en una llamada posterior sobre el mismo result set (así lo usan los cursores; véase [[cursores|Cursores]] ([Cursores](../concepts/cursores.md))). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

### Claves de fila

`createRowKey` construye una `CacheKey` con el id del result map y: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

- los mappings `<id>` (`getIdResultMappings()`); si no hay, todos los mappings de propiedad;
- de esos, solo los "simples" (`isSimple()`: sin result map anidado, sin consulta anidada y sin `resultSet`) cuya columna esté entre las mapeadas del result set: se añade nombre de columna y valor cuando el valor no es `null` o `returnInstanceForEmptyRow` está activo. El handler es el del mapping, o el del `JdbcType` de la columna, o `ObjectTypeHandler.INSTANCE`;
- si la lista de mappings está vacía y el tipo es un `Map`: todas las columnas con valor no nulo (`getString`);
- si está vacía y no es `Map`: las columnas no mapeadas que correspondan a una propiedad del tipo (respetando prefijo y `mapUnderscoreToCamelCase`) con valor no nulo.

Si la clave tiene menos de 2 actualizaciones (solo el id del result map) se devuelve `CacheKey.NULL_CACHE_KEY`. `combineKeys(rowKey, parentRowKey)` devuelve un clon de `rowKey` actualizado con la clave del padre solo si ambas tienen más de 1 actualización; si no, `NULL_CACHE_KEY`. Los objetos con `NULL_CACHE_KEY` no se guardan en `nestedResultObjects`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

### Aplicación de los mappings anidados

`applyNestedResultMappings` recorre los mappings de propiedad con `nestedResultMapId` y sin `resultSet`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

1. Calcula el prefijo acumulado (`getColumnPrefix`: prefijo del padre + prefijo del mapping, en mayúsculas; `null` si queda vacío) y resuelve el result map anidado con su discriminador.
2. Solo si el mapping **no** declara `columnPrefix`: si en `ancestorObjects` hay un objeto para ese result map (referencia circular), lo enlaza cuando el objeto padre es nuevo y pasa al siguiente mapping.
3. Calcula la clave combinada y busca el objeto ya conocido.
4. Instancia la colección de la propiedad si procede (`instantiateCollectionPropertyIfAppropriate`, marcado como "mandatory").
5. Si `anyNotNullColumnHasValue`, obtiene el valor (recursivamente) y, si no es `null` y no era ya conocido, lo enlaza con `linkObjects` y marca `foundValues`.

`anyNotNullColumnHasValue`: con `notNullColumn` declarado, es cierto si alguna de esas columnas no es nula; sin él y con prefijo, es cierto si alguna columna del result set empieza por el prefijo; sin ninguno de los dos, siempre cierto. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

`linkObjects`: si la propiedad es (o puede instanciarse como) colección, añade el valor; si no, asigna la propiedad. `instantiateCollectionPropertyIfAppropriate` usa el `javaType` del mapping o, si es `null`, el tipo del setter, y crea la colección con el `ObjectFactory` cuando `objectFactory.isCollection(tipo)`; un fallo se envuelve en `ExecutorException("Error instantiating collection property for result '<prop>'.  Cause: " + e)`. Los errores SQL al procesar un mapping anidado se envuelven en `ExecutorException("Error getting nested result map values for '<prop>'.  Cause: " + e)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

### Colecciones inyectadas por constructor

Cuando `resultMap.hasResultMapsUsingConstructorCollection()` es cierto, el objeto no se crea de inmediato: `createParameterizedResultObject` devuelve un `PendingConstructorCreation` que acumula los valores de las colecciones y se materializa con `create(objectFactory)` cuando aparece la siguiente fila "nueva" o al terminar. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/PendingConstructorCreation.java` El flag se activa para un mapping de constructor sin consulta anidada, sin `TypeHandler` y con `javaType` de colección. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMap.java`

Precondiciones (`verifyPendingCreationPreconditions`): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

- con `parentMapping` (result sets múltiples): `ExecutorException("Cannot construct objects with collections in constructors using multiple result sets yet!")`;
- sin `resultOrdered`: `ExecutorException("Cannot reliably construct result if we are not sure the results are ordered so that no new previous rows would occur, set resultOrdered on your mapped statement if you have verified this")`.

`PendingConstructorCreation` identifica cada colección por `PendingCreationKey` (id del result map anidado + `columnPrefix` del mapping) y lanza `ReflectionException("Cannot add a collection result to non-collection based resultMapping: ...")` si el tipo del argumento no es colección. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/PendingConstructorCreation.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/PendingCreationKey.java` En el camino simple (sin anidados) con este flag, si el valor de fila no es un `PendingConstructorCreation` se lanza `ExecutorException("Expected result object to be a pending constructor creation!")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

## Múltiples result sets (`resultSet` / `resultSets`)

Un mapping con atributo `resultSet` no se resuelve en la fila actual: `addPendingChildRelation` registra una `PendingRelation` (objeto padre + mapping) bajo una `CacheKey` formada por el mapping y, para cada columna de `column` (separadas por coma), el nombre y el valor leído con `rs.getString` (si no es `null`). También anota en `nextResultMaps` qué mapping corresponde a ese nombre de result set; si otro mapping distinto ya lo usaba: `ExecutorException("Two different properties are mapped to the same resultSet")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

Cuando más tarde se procesa el result set hijo, cada fila mapeada pasa por `linkToParents`, que construye la clave con los **nombres** de `column` y los **valores** de las columnas `foreignColumn` del hijo, recupera los padres pendientes y enlaza el objeto a cada uno con `linkObjects` (si el valor de fila no es `null`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

## Parámetros de salida

`handleOutputParameters(cs)` recorre los `ParameterMapping` con modo `OUT` o `INOUT` (posición `i + 1`): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

- si el `javaType` del mapping es `ResultSet` (ref cursor): se obtiene con `cs.getObject(i + 1)`; si es `null` no se hace nada; si no, se mapea con el result map `parameterMapping.getResultMapId()` y `new RowBounds()`. Sin `ResultHandler` de usuario la lista resultante se asigna a la propiedad; con él, las filas van al handler. El result set se cierra siempre;
- en otro caso se usa el `TypeHandler` del mapping o, si no tiene, el del registro para (tipo, `jdbcType`) — donde el tipo es el `javaType` del mapping o, si es `null` u `Object`, el tipo genérico del setter —, luego el del `jdbcType`, y por último `ObjectTypeHandler.INSTANCE`; el valor se asigna con `metaParam.setValue(property, typeHandler.getResult(cs, i + 1))`.

## Cursores

`handleCursorResultSets` valida igual el número de result maps, exige exactamente uno (`ExecutorException("Cursor results cannot be mapped to multiple resultMaps")`) y devuelve `new DefaultCursor<>(this, resultMap, rsw, rowBounds)` sin leer ninguna fila. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java` Véase [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)).

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — posición del ResultSetHandler en el flujo de una consulta
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — `ResultMap`, `ResultMapping` y `Discriminator` que aquí se interpretan
- [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)) — `ResultLoaderMap`, `ResultLoader` y los proxies creados aquí
- [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)) — consumo fila a fila reutilizando `handleRowValues`
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — quién invoca al ResultSetHandler
- [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) — resolución de handlers por tipo Java y JDBC
- [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) — `MetaObject`, `ObjectFactory` y búsqueda de propiedades
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — settings de mapeo consultados aquí
- [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java, ResultSetHandler.java, ResultSetWrapper.java, PendingConstructorCreation.java, PendingCreationKey.java, PendingCreationMetaInfo.java (mismo paquete); src/main/java/org/apache/ibatis/executor/result/DefaultResultHandler.java, DefaultMapResultHandler.java, DefaultResultContext.java, ResultMapException.java; src/main/java/org/apache/ibatis/mapping/ResultMap.java; src/main/java/org/apache/ibatis/session/Configuration.java; src/main/java/org/apache/ibatis/session/RowBounds.java; src/main/java/org/apache/ibatis/session/AutoMappingUnknownColumnBehavior.java
