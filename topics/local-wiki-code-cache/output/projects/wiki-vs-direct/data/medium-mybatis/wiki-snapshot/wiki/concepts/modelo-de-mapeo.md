---
title: "Modelo de mapeo (MappedStatement, ResultMap, BoundSql)"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, mapping, mappedstatement, resultmap, boundsql]
aliases: [MappedStatement, BoundSql, SqlSource, ParameterMap, ParameterMapping, ResultMap, ResultMapping, Discriminator, ResultFlag, Environment, CacheBuilder, VendorDatabaseIdProvider, DatabaseIdProvider, SqlCommandType, StatementType, ResultSetType, ParameterMode, FetchType]
confidence: medium-high
volatility: warm
summary: "El paquete mapping contiene el modelo en memoria que producen los builders y consumen los executors: MappedStatement, SqlSource/BoundSql, ParameterMap/ParameterMapping, ResultMap/ResultMapping/Discriminator, Environment, CacheBuilder y el proveedor de databaseId. Se detallan los valores por defecto de cada Builder, sus validaciones y los enums."
---

# Modelo de mapeo (MappedStatement, ResultMap, BoundSql)

> El paquete `org.apache.ibatis.mapping` ("Base package for mapping") define los objetos que describen cada sentencia mapeada: qué SQL ejecutar, cómo enlazar sus parámetros y cómo convertir las filas en objetos. Los crean los builders XML y de anotaciones durante el arranque y, una vez construidos, los leen los executors, statement handlers y result set handlers en cada ejecución. Casi todos se construyen con un `Builder` anidado que fija valores por defecto, valida y "congela" las colecciones.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/package-info.java`

## Mapa del paquete

| Tipo | Clase | Qué representa | Cita |
|---|---|---|---|
| clase final | `MappedStatement` | Una sentencia (`select`/`insert`/`update`/`delete`) con toda su configuración | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java` |
| interfaz | `SqlSource` | Origen del SQL: `BoundSql getBoundSql(Object parameterObject)` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/SqlSource.java` |
| clase | `BoundSql` | SQL final con `?`, lista ordenada de `ParameterMapping`, objeto parámetro y parámetros adicionales | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/BoundSql.java` |
| clase | `ParameterMap` / `ParameterMapping` | Conjunto de parámetros y descripción de cada uno | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ParameterMap.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ParameterMapping.java` |
| clase | `ResultMap` / `ResultMapping` | Reglas de mapeo de un tipo resultado y de cada columna/propiedad | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMap.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMapping.java` |
| clase | `Discriminator` | Columna discriminadora y tabla valor → id de `ResultMap` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/Discriminator.java` |
| clase final | `Environment` | `id` + `TransactionFactory` + `DataSource` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/Environment.java` |
| clase | `CacheBuilder` | Construye la caché de segundo nivel de un namespace con sus decoradores | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java` |
| interfaz / clases | `DatabaseIdProvider`, `VendorDatabaseIdProvider`, `DefaultDatabaseIdProvider` | Cálculo del `databaseId` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/DatabaseIdProvider.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/VendorDatabaseIdProvider.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/DefaultDatabaseIdProvider.java` |
| enums | `SqlCommandType`, `StatementType`, `ResultSetType`, `ParameterMode`, `FetchType`, `ResultFlag` | Ver sección de enums | — |

## MappedStatement

Clase `final` con constructor de paquete ("constructor disabled"); solo se crea mediante `MappedStatement.Builder`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java`

### Valores por defecto del Builder

El constructor `Builder(Configuration configuration, String id, SqlSource sqlSource, SqlCommandType sqlCommandType)` fija: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java`

| Campo | Valor inicial | Notas del setter del Builder |
|---|---|---|
| `configuration`, `id`, `sqlSource`, `sqlCommandType` | Los argumentos | |
| `statementType` | `StatementType.PREPARED` | `statementType(x)` asigna tal cual (también `null`) |
| `resultSetType` | `ResultSetType.DEFAULT` | `resultSetType(null)` vuelve a dejar `DEFAULT` |
| `parameterMap` | `ParameterMap.buildEmpty("defaultParameterMap", null)` (id fijo, tipo `null`, sin mappings) | |
| `resultMaps` | `new ArrayList<>()` | `resultMaps(lista)` además acumula `hasNestedResultMaps` con el `hasNestedResultMaps()` de cada `ResultMap` |
| `keyGenerator` | `Jdbc3KeyGenerator.INSTANCE` si `configuration.isUseGeneratedKeys()` y el comando es `INSERT`; si no, `NoKeyGenerator.INSTANCE` | |
| `statementLog` | `LogFactory.getLog(logId)`, con `logId = id`, o `configuration.getLogPrefix() + id` si hay prefijo | |
| `lang` | `configuration.getDefaultScriptingLanguageInstance()` | |
| `fetchSize`, `timeout`, `cache`, `resource`, `databaseId`, `paramNameResolver` | `null` | |
| `flushCacheRequired`, `useCache`, `resultOrdered`, `dirtySelect`, `hasNestedResultMaps` | `false` | |
| `keyProperties`, `keyColumns`, `resultSets` | `null` | `keyProperty`, `keyColumn`, `resultSets` aplican `delimitedStringToArray` |

`delimitedStringToArray(in)` devuelve `null` si `in` es `null` o está en blanco (`trim().length() == 0`); en otro caso `in.split(",")`, sin recortar los espacios de cada elemento. Existe también el método obsoleto `resulSets` (sic) en el Builder y `getResulSets()` en la clase, equivalentes a los bien escritos. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java`

`build()` comprueba con `assert` (solo activo con aserciones habilitadas en la JVM) que `configuration`, `id`, `sqlSource` y `lang` no sean nulos, y sustituye `resultMaps` por `List.copyOf(...)` (inmutable). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java`

Los valores que realmente llegan desde XML (por ejemplo `flushCache = !isSelect`, `useCache = isSelect`) los decide `XMLStatementBuilder`, no este Builder; ver [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)).

### getBoundSql

`MappedStatement.getBoundSql(parameterObject)`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java`

1. Pide el `BoundSql` a `sqlSource.getBoundSql(parameterObject)`.
2. Si su lista de `ParameterMapping` es `null` o está vacía, crea un `BoundSql` nuevo con el mismo SQL y los mappings de `parameterMap.getParameterMappings()` (el `<parameterMap>` explícito del statement). El `BoundSql` nuevo no conserva los parámetros adicionales del original.
3. Recorre los mappings: para cada uno con `resultMapId` no nulo obtiene `configuration.getResultMap(rmId)` y, si no es nulo, hace `hasNestedResultMaps |= rm.hasNestedResultMaps()`. Es decir, `hasNestedResultMaps` es un campo que puede cambiar a `true` en tiempo de ejecución (issue #30 según el comentario).

## SqlSource y BoundSql

- `SqlSource` tiene un único método, `getBoundSql(Object parameterObject)`. Una implementación de este repositorio fuera del paquete es `StaticSqlSource` (SQL fijo y lista fija de mappings). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/SqlSource.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/StaticSqlSource.java`
- `BoundSql(configuration, sql, parameterMappings, parameterObject)` guarda los tres valores como campos `final` y crea un `HashMap` vacío `additionalParameters` junto con un `MetaObject` sobre él (`configuration.newMetaObject`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/BoundSql.java`
- `setAdditionalParameter(name, value)` y `getAdditionalParameter(name)` pasan por el `MetaObject`, por lo que admiten nombres con ruta de propiedades. `hasAdditionalParameter(name)` solo comprueba si el mapa contiene el primer segmento del nombre (`new PropertyTokenizer(name).getName()`). `getAdditionalParameters()` devuelve el mapa mutable interno. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/BoundSql.java`

Ver [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) para las implementaciones de `SqlSource`.

## ParameterMap y ParameterMapping

`ParameterMap` tiene `id`, `type` y `parameterMappings`. `buildEmpty(statementId, parameterType)` crea uno con `List.of()`; `ParameterMap.Builder(configuration, id, type, parameterMappings).build()` sustituye la lista por `List.copyOf(...)`. No hay validaciones. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ParameterMap.java`

`ParameterMapping`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ParameterMapping.java`

| Campo | Valor por defecto | Observaciones |
|---|---|---|
| `property` | Argumento del Builder | |
| `mode` | `ParameterMode.IN` (lo fijan ambos constructores del Builder) | `mode(null)` lo deja en `null` |
| `javaType` | `Object.class` (inicializador del campo) | El constructor `Builder(configuration, property, Class<?> javaType)` lo sobrescribe con el argumento, aunque sea `null`; el constructor con `TypeHandler` lo deja en `Object.class` |
| `jdbcType`, `numericScale`, `typeHandler`, `resultMapId`, `jdbcTypeName`, `expression` | `null` | |
| `value` | Centinela privado `UNSET` | `hasValue()` devuelve `value != UNSET`; por tanto un valor `null` asignado explícitamente cuenta como "tiene valor" |

Validación en `build()`: si `javaType` es `java.sql.ResultSet` y `resultMapId` es `null` → `IllegalStateException("Missing resultMap in property '<property>'.  Parameters of type java.sql.ResultSet require a resultMap.")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ParameterMapping.java`

Ver [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)).

## ResultMapping

Describe el mapeo de una columna (o grupo de columnas) a una propiedad o argumento de constructor. Campos: `property`, `column`, `javaType`, `jdbcType`, `typeHandler`, `nestedResultMapId`, `nestedQueryId`, `notNullColumns`, `columnPrefix`, `flags`, `composites`, `resultSet`, `foreignColumn`, `lazy`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMapping.java`

Constructores del Builder: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMapping.java`

- `Builder(configuration, property)`: `flags` y `composites` como `ArrayList` vacíos y `lazy = configuration.isLazyLoadingEnabled()`.
- `Builder(configuration, property, column, TypeHandler)` y `Builder(configuration, property, column, Class<?> javaType)`: lo anterior más columna y handler o tipo.
- `Builder(ResultMapping otro)`: copia todos los campos de otro mapping (añadiendo sus `flags` y `composites` a listas nuevas).

`build()` sustituye `flags` y `composites` por `List.copyOf(...)` y después valida: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMapping.java`

| Condición | Excepción (`IllegalStateException`) |
|---|---|
| `nestedQueryId != null` y `nestedResultMapId != null` | `"Cannot define both nestedQueryId and nestedResultMapId in property <property>"` |
| `nestedResultMapId == null`, `column == null` y `composites` vacío | `"Mapping is missing column attribute for property <property>"` |
| `resultSet != null` y el número de columnas (`column.split(",")`, 0 si `column` es `null`) difiere del de `foreignColumn` (ídem) | `"There should be the same number of columns and foreignColumns in property <property>"` |

Otros comportamientos: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMapping.java`

- `isCompositeResult()`: `composites` no nulo y no vacío.
- `isSimple()`: `nestedResultMapId == null && nestedQueryId == null && resultSet == null`.
- `equals`: dos mappings de la misma clase son iguales si `property` no es `null` y coincide; un mapping con `property == null` solo es igual a sí mismo (por identidad). `hashCode`: el de `property`; si es `null`, el de `column`; si también es `null`, `0`.
- `setForeignColumn` y `setLazy` existen pero están marcados `@Deprecated`.

## ResultMap

Campos: `id`, `type`, `resultMappings`, las vistas derivadas `idResultMappings`, `constructorResultMappings`, `propertyResultMappings`, los conjuntos `mappedColumns` y `mappedProperties`, `discriminator`, los indicadores `hasNestedResultMaps`, `hasNestedQueries`, `hasResultMapsUsingConstructorCollection` y `autoMapping` (`Boolean`, puede ser `null`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMap.java`

`ResultMap.buildEmpty(configuration, statementId, resultType)` crea uno con todas las listas y conjuntos vacíos e inmutables (`List.of()`, `Set.of()`); es lo que se usa para un `resultType` sin `<resultMap>`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMap.java`

`ResultMap.Builder(configuration, id, type, resultMappings[, autoMapping])` (sin el último argumento, `autoMapping = null`). `build()`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMap.java`

1. `id == null` → `IllegalArgumentException("ResultMaps must have an id")`.
2. Para cada `ResultMapping`:
   - `hasNestedQueries` pasa a `true` si `getNestedQueryId() != null`.
   - `hasNestedResultMaps` pasa a `true` si `getNestedResultMapId() != null`, `getResultSet() == null` y el `jdbcType` no es `JdbcType.CURSOR`.
   - Si `column != null` se añade a `mappedColumns` en mayúsculas (`toUpperCase(Locale.ENGLISH)`); si no, y es compuesto, se añaden en mayúsculas las columnas no nulas de sus `composites`.
   - Si `property != null` se añade a `mappedProperties`.
   - Con flag `ResultFlag.CONSTRUCTOR` va a `constructorResultMappings`, y `hasResultMapsUsingConstructorCollection` pasa a `true` si el mapping no tiene `nestedQueryId`, no tiene `typeHandler`, su `javaType` no es nulo y `configuration.getObjectFactory().isCollection(javaType)`. Sin ese flag va a `propertyResultMappings`.
   - Con flag `ResultFlag.ID` va además a `idResultMappings`.
3. Si `idResultMappings` queda vacío, se rellena con TODOS los `resultMappings`.
4. Todas las listas y conjuntos se sustituyen por copias inmutables (`List.copyOf`, `Set.copyOf`).

`forceNestedResultMaps()` pone `hasNestedResultMaps = true` después de construido. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMap.java`

Ver [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) para el uso de estos indicadores.

## Discriminator y ResultFlag

- `Discriminator` guarda un `ResultMapping` (la columna discriminadora) y un `Map<String, String>` de valor → id de `ResultMap`. `Builder.build()` comprueba con `assert` que ambos no sean nulos y que el mapa no esté vacío, y sustituye el mapa por `Map.copyOf(...)`. `getMapIdFor(s)` es un simple `discriminatorMap.get(s)` (devuelve `null` si no hay caso). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/Discriminator.java`
- `ResultFlag` tiene dos valores: `ID` y `CONSTRUCTOR`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultFlag.java`

## Environment

Clase `final` inmutable. El constructor valida, en este orden: `id == null` → `IllegalArgumentException("Parameter 'id' must not be null")`; `transactionFactory == null` → `IllegalArgumentException("Parameter 'transactionFactory' must not be null")`; `dataSource == null` → `IllegalArgumentException("Parameter 'dataSource' must not be null")`. `Environment.Builder(id)` ofrece `transactionFactory(...)`, `dataSource(...)`, `id()` y `build()`, que invoca ese constructor. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/Environment.java`

Ver [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)) y [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)).

## CacheBuilder

Construye la caché de un namespace. Parámetros: `id` (constructor), `implementation`, lista de `decorators` (`addDecorator(null)` se ignora), `size`, `clearInterval`, `readWrite`, `blocking`, `properties`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

`build()`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

1. `setDefaultImplementations()`: si `implementation` es `null` se usa `PerpetualCache` y, solo en ese caso, si no hay decoradores se añade `LruCache`.
2. Instancia la implementación con su constructor `(String id)` y le aplica las propiedades.
3. Si la clase de la caché es exactamente `PerpetualCache`: instancia cada decorador con su constructor `(Cache)`, aplicando las propiedades tras cada uno, y luego añade los decoradores estándar.
4. Si es una implementación propia (no `PerpetualCache`): no se aplican decoradores (issue #352); solo se envuelve en `LoggingCache`, salvo que la propia clase ya sea asignable a `LoggingCache`.

Decoradores estándar (`setStandardDecorators`), en orden de aplicación (el último queda más externo): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

| Orden | Condición | Acción |
|---|---|---|
| 1 | `size != null` y la caché tiene setter `size` | `setValue("size", size)` (no envuelve) |
| 2 | `clearInterval != null` | `new ScheduledCache(cache)` + `setClearInterval(clearInterval)` |
| 3 | `readWrite` | `new SerializedCache(cache)` |
| 4 | siempre | `new LoggingCache(cache)` |
| 5 | siempre | `new SynchronizedCache(cache)` |
| 6 | `blocking` | `new BlockingCache(cache)` |

Un fallo en este paso se envuelve en `CacheException("Error building standard cache decorators.  Cause: ...")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

Propiedades (`setCacheProperties`): para cada entrada cuyo nombre tenga setter en la caché, el valor (texto) se convierte según el tipo del setter: `String`, `int`/`Integer`, `long`/`Long`, `short`/`Short`, `byte`/`Byte`, `float`/`Float`, `boolean`/`Boolean`, `double`/`Double`; cualquier otro tipo → `CacheException("Unsupported property type for cache: '<name>' of type <type>")`. Las propiedades sin setter se ignoran. Después, si la caché implementa `InitializingObject`, se llama a `initialize()`; si falla → `CacheException("Failed cache initialization for '<id>' on '<clase>'")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/InitializingObject.java`

Errores de instanciación (`CacheException`): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

- Sin constructor `(String)`: `"Invalid base cache implementation (<clase>).  Base cache implementations must have a constructor that takes a String id as a parameter.  Cause: ..."`.
- Fallo al instanciar la base: `"Could not instantiate cache implementation (<clase>). Cause: ..."`.
- Decorador sin constructor `(Cache)`: `"Invalid cache decorator (<clase>).  Cache decorators must have a constructor that takes a Cache instance as a parameter.  Cause: ..."`.
- Fallo al instanciar el decorador: `"Could not instantiate cache decorator (<clase>). Cause: ..."`.

Ver [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)).

## DatabaseIdProvider

- `DatabaseIdProvider`: `String getDatabaseId(DataSource) throws SQLException` y un `setProperties(Properties)` por defecto que no hace nada. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/DatabaseIdProvider.java`
- `VendorDatabaseIdProvider.getDatabaseId(dataSource)`: `dataSource == null` → `NullPointerException("dataSource cannot be null")`. Abre una conexión (try-with-resources), lee `getMetaData().getDatabaseProductName()` y la cierra. Si no se han fijado propiedades (o están vacías) devuelve el nombre del producto tal cual. Si hay propiedades, devuelve el valor de la primera entrada (en el orden de `properties.entrySet()`) cuya clave esté CONTENIDA en el nombre del producto (`productName.contains(clave)`, sensible a mayúsculas); si ninguna coincide devuelve `null`. Una `SQLException` se envuelve en `BuilderException("Error occurred when getting DB product name.")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/VendorDatabaseIdProvider.java`
- `DefaultDatabaseIdProvider` es una subclase vacía y `@Deprecated` de `VendorDatabaseIdProvider`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/DefaultDatabaseIdProvider.java`

Cómo se usa el `databaseId` para filtrar statements se explica en [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)).

## Enums

| Enum | Valores (en orden de declaración) | Cita |
|---|---|---|
| `SqlCommandType` | `UNKNOWN`, `INSERT`, `UPDATE`, `DELETE`, `SELECT`, `FLUSH` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/SqlCommandType.java` |
| `StatementType` | `STATEMENT`, `PREPARED`, `CALLABLE` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/StatementType.java` |
| `ResultSetType` | `DEFAULT(-1)` ("same as unset, driver dependent"), `FORWARD_ONLY(ResultSet.TYPE_FORWARD_ONLY)`, `SCROLL_INSENSITIVE(ResultSet.TYPE_SCROLL_INSENSITIVE)`, `SCROLL_SENSITIVE(ResultSet.TYPE_SCROLL_SENSITIVE)`; `getValue()` devuelve el entero | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultSetType.java` |
| `ParameterMode` | `IN`, `OUT`, `INOUT` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ParameterMode.java` |
| `FetchType` | `LAZY`, `EAGER`, `DEFAULT` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/FetchType.java` |
| `ResultFlag` | `ID`, `CONSTRUCTOR` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultFlag.java` |

## Observaciones

- `MappedStatement.Builder.build()` y `Discriminator.Builder.build()` validan con `assert`, no con excepciones explícitas; `ResultMap`, `ResultMapping`, `ParameterMapping` y `Environment` sí lanzan excepciones. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/Discriminator.java`
- `MappedStatement` no es estrictamente inmutable: `getBoundSql` puede modificar `hasNestedResultMaps`; igualmente `ResultMap.forceNestedResultMaps()` y los setters obsoletos de `ResultMapping` mutan objetos ya construidos. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMap.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMapping.java`
- El constructor de `Environment` asigna `this.id` entre la validación de `transactionFactory` y la de `dataSource`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/Environment.java`
- El Builder de `ParameterMap` y el de `Discriminator` reciben una `Configuration` que no almacenan. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ParameterMap.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/Discriminator.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — dónde encaja el modelo entre builders y executors
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — quién crea estos objetos y con qué valores
- [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) — la otra fuente de `MappedStatement`
- [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) — consumidor de `ResultMap`, `ResultMapping` y `Discriminator`
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — consumidores de `MappedStatement` y `BoundSql`
- [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) — los decoradores que encadena `CacheBuilder`
- [[mybatis-mapa-de-paquetes-y-clases|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)) — índice de clases
- [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)) — artículo relacionado que remite a este
- [[logging|Logging]] ([Logging](../concepts/logging.md)) — artículo relacionado que remite a este
- [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) — artículo relacionado que remite a este
- [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) — artículo relacionado que remite a este
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — artículo relacionado que remite a este
- [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/mapping/BoundSql.java, CacheBuilder.java, DatabaseIdProvider.java, DefaultDatabaseIdProvider.java, Discriminator.java, Environment.java, FetchType.java, MappedStatement.java, ParameterMap.java, ParameterMapping.java, ParameterMode.java, ResultFlag.java, ResultMap.java, ResultMapping.java, ResultSetType.java, SqlCommandType.java, SqlSource.java, StatementType.java, VendorDatabaseIdProvider.java, package-info.java; src/main/java/org/apache/ibatis/builder/StaticSqlSource.java, src/main/java/org/apache/ibatis/builder/InitializingObject.java
