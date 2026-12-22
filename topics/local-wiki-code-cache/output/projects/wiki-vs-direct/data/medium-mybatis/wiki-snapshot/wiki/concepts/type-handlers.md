---
title: "TypeHandlers y alias de tipos"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, type-handlers, jdbc, alias, enums, conversion-de-tipos]
aliases: [TypeHandler, BaseTypeHandler, TypeHandlerRegistry, TypeAliasRegistry, JdbcType, UnknownTypeHandler, EnumTypeHandler, EnumOrdinalTypeHandler, ConflictedTypeHandler, MappedTypes, MappedJdbcTypes, TypeReference, SimpleTypeRegistry, ArrayTypeHandler]
confidence: medium-high
volatility: warm
summary: "El paquete type convierte entre tipos Java y JDBC. Recoge el contrato TypeHandler/BaseTypeHandler, las tablas de registros por defecto de TypeHandlerRegistry (por tipo Java y por JdbcType), el orden exacto de resolución (mapa exacto, superclases, handler único, smart handlers, enums), los handlers incluidos y la tabla de alias por defecto de TypeAliasRegistry."
---

# TypeHandlers y alias de tipos

> Un `TypeHandler` sabe escribir un valor Java en un `PreparedStatement` y leerlo de un `ResultSet` o `CallableStatement`. `TypeHandlerRegistry` decide qué handler corresponde a cada combinación de tipo Java y `JdbcType`; `TypeAliasRegistry` traduce nombres cortos (`int`, `map`, `hashmap`…) a clases. Casi todo enlace de parámetros y mapeo de resultados pasa por este paquete.

## Contrato: TypeHandler y BaseTypeHandler

`TypeHandler<T>` tiene cuatro métodos: `setParameter(PreparedStatement ps, int i, T parameter, JdbcType jdbcType)` y tres `getResult` (por nombre de columna, por índice de columna y sobre `CallableStatement` por índice).
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandler.java`

`BaseTypeHandler<T>` implementa esos cuatro métodos y delega en cuatro abstractos (`setNonNullParameter` y tres `getNullableResult`), añadiendo el tratamiento de nulos y de errores:

| Situación | Comportamiento |
|---|---|
| `parameter == null` y `jdbcType == null` | `TypeException("JDBC requires that the JdbcType must be specified for all nullable parameters.")` |
| `parameter == null` y `jdbcType != null` | `ps.setNull(i, jdbcType.TYPE_CODE)`; una `SQLException` se envuelve en `TypeException("Error setting null for parameter #" + i + " with JdbcType " + jdbcType + " . Try setting a different JdbcType for this parameter or a different jdbcTypeForNull configuration property. Cause: " + e)` |
| `parameter != null` | `setNonNullParameter(...)`; cualquier `Exception` se envuelve en `TypeException("Error setting non null for parameter #" + i + " with JdbcType " + jdbcType + " . Try setting a different JdbcType for this parameter or a different configuration property. Cause: " + e)` |
| `getResult(rs, columnName)` | Cualquier `Exception` → `ResultMapException("Error attempting to get column '" + columnName + "' from result set.  Cause: " + e)` |
| `getResult(rs, columnIndex)` | → `ResultMapException("Error attempting to get column #" + columnIndex + " from result set.  Cause: " + e)` |
| `getResult(cs, columnIndex)` | → `ResultMapException("Error attempting to get column #" + columnIndex + " from callable statement.  Cause: " + e)` |

En este repositorio `BaseTypeHandler` **implementa `TypeHandler<T>` directamente y no extiende `TypeReference`**. Conserva un campo `configuration` y un `setConfiguration`, ambos `@Deprecated`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BaseTypeHandler.java`

`TypeException` es la `PersistenceException` del paquete (cuatro constructores habituales).
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeException.java`

## JdbcType

Enum con 41 constantes; cada una expone el campo público `TYPE_CODE`. La mayoría toma su código de `java.sql.Types`; tres tienen códigos propios:

| Constante | `TYPE_CODE` | Nota en el código |
|---|---|---|
| `CURSOR` | `-10` | Oracle |
| `UNDEFINED` | `Integer.MIN_VALUE + 1000` | — |
| `DATETIMEOFFSET` | `-155` | SQL Server 2008 |

Las restantes: `ARRAY`, `BIT`, `TINYINT`, `SMALLINT`, `INTEGER`, `BIGINT`, `FLOAT`, `REAL`, `DOUBLE`, `NUMERIC`, `DECIMAL`, `CHAR`, `VARCHAR`, `LONGVARCHAR`, `DATE`, `TIME`, `TIMESTAMP`, `BINARY`, `VARBINARY`, `LONGVARBINARY`, `NULL`, `OTHER`, `BLOB`, `CLOB`, `BOOLEAN`, `NVARCHAR`, `NCHAR`, `NCLOB`, `STRUCT`, `JAVA_OBJECT`, `DISTINCT`, `REF`, `DATALINK`, `ROWID`, `LONGNVARCHAR`, `SQLXML`, `TIME_WITH_TIMEZONE`, `TIMESTAMP_WITH_TIMEZONE`.

`JdbcType.forCode(int)` consulta un `HashMap` estático código → constante y devuelve `null` para códigos desconocidos.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/JdbcType.java`

## TypeHandlerRegistry: estructuras

| Campo | Tipo | Contenido |
|---|---|---|
| `typeHandlerMap` | `ConcurrentHashMap<Type, Map<JdbcType, TypeHandler<?>>>` | Tipo Java → (JdbcType → handler). La clave `null` de JdbcType es el handler por defecto del tipo Java |
| `jdbcTypeHandlerMap` | `EnumMap<JdbcType, TypeHandler<?>>` | Handler cuando el tipo Java es desconocido |
| `smartHandlers` | `ConcurrentHashMap<Type, Constructor<?>>` | Constructores de handlers "conscientes del tipo" (ver más abajo) |
| `allTypeHandlersMap` | `HashMap<Class<?>, TypeHandler<?>>` | Clase de handler → última instancia registrada |
| `NULL_TYPE_HANDLER_MAP` | `Collections.emptyMap()` estático | Centinela para cachear "este tipo no tiene handlers" |
| `defaultEnumTypeHandler` | `Class<? extends TypeHandler>` | Por defecto `EnumTypeHandler.class`; modificable con `setDefaultEnumTypeHandler` |

El constructor sin argumentos delega en `TypeHandlerRegistry(new Configuration())`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java`

## Registros por defecto

### Por tipo Java, con JdbcType `null` (handler por defecto del tipo)

| Tipo(s) Java | Handler |
|---|---|
| `Boolean`, `boolean` | `BooleanTypeHandler` |
| `Byte`, `byte` | `ByteTypeHandler` |
| `Short`, `short` | `ShortTypeHandler` |
| `Integer`, `int` | `IntegerTypeHandler` |
| `Long`, `long` | `LongTypeHandler` |
| `Float`, `float` | `FloatTypeHandler` |
| `Double`, `double` | `DoubleTypeHandler` |
| `Character`, `char` | `CharacterTypeHandler` |
| `String` | `StringTypeHandler` |
| `java.io.Reader` | `ClobReaderTypeHandler` |
| `BigInteger` | `BigIntegerTypeHandler` |
| `BigDecimal` | `BigDecimalTypeHandler` |
| `java.io.InputStream` | `BlobInputStreamTypeHandler` |
| `Byte[]` | `ByteObjectArrayTypeHandler` |
| `byte[]` | `ByteArrayTypeHandler` |
| `java.util.Date` | `DateTypeHandler` |
| `java.sql.Date` | `SqlDateTypeHandler` |
| `java.sql.Time` | `SqlTimeTypeHandler` |
| `java.sql.Timestamp` | `SqlTimestampTypeHandler` |
| `Instant` | `InstantTypeHandler` |
| `LocalDateTime` | `LocalDateTimeTypeHandler` |
| `LocalDate` | `LocalDateTypeHandler` |
| `LocalTime` | `LocalTimeTypeHandler` |
| `OffsetDateTime` | `OffsetDateTimeTypeHandler` |
| `OffsetTime` | `OffsetTimeTypeHandler` |
| `ZonedDateTime` | `ZonedDateTimeTypeHandler` |
| `Month` | `MonthTypeHandler` |
| `Year` | `YearTypeHandler` |
| `YearMonth` | `YearMonthTypeHandler` |
| `JapaneseDate` | `JapaneseDateTypeHandler` |

### Por combinación concreta Java + JDBC

| Tipo Java | JdbcType | Handler |
|---|---|---|
| `String` | `CLOB` | `ClobTypeHandler` |
| `String` | `NCLOB` | `NClobTypeHandler` |
| `String` | `NCHAR`, `NVARCHAR`, `LONGNVARCHAR` | `NStringTypeHandler` |
| `String` | `SQLXML` | `SqlxmlTypeHandler` |
| `Byte[]` | `BLOB`, `LONGVARBINARY` | `BlobByteObjectArrayTypeHandler` |
| `byte[]` | `BLOB`, `LONGVARBINARY` | `BlobTypeHandler` |
| `java.util.Date` | `DATE` | `DateOnlyTypeHandler` |
| `java.util.Date` | `TIME` | `TimeOnlyTypeHandler` |

### Solo por JdbcType (`jdbcTypeHandlerMap`)

Se usan cuando el tipo Java es desconocido (`type == null`); el comentario del código añade que sirven también para fines internos como crear claves de caché, y desaconseja sobrescribirlos con `register(JdbcType, TypeHandler)`.

| JdbcType | Handler |
|---|---|
| `BOOLEAN`, `BIT` | `BooleanTypeHandler` |
| `TINYINT` | `ByteTypeHandler` |
| `SMALLINT` | `ShortTypeHandler` |
| `INTEGER` | `IntegerTypeHandler` |
| `BIGINT` | `LongTypeHandler` |
| `REAL` | `FloatTypeHandler` |
| `FLOAT`, `DOUBLE` | `DoubleTypeHandler` |
| `DECIMAL`, `NUMERIC` | `BigDecimalTypeHandler` |
| `CHAR`, `VARCHAR`, `LONGVARCHAR` | `StringTypeHandler` |
| `CLOB` | `ClobTypeHandler` |
| `NVARCHAR`, `NCHAR`, `LONGNVARCHAR` | `NStringTypeHandler` |
| `NCLOB` | `NClobTypeHandler` |
| `ARRAY` | `ArrayTypeHandler` |
| `BINARY`, `VARBINARY`, `LONGVARBINARY` | `ByteArrayTypeHandler` |
| `BLOB` | `BlobTypeHandler` |
| `TIMESTAMP` | `DateTypeHandler` |
| `DATE` | `DateOnlyTypeHandler` |
| `TIME` | `TimeOnlyTypeHandler` |

Lo que el constructor **no** registra: ningún handler para `Object.class`, ninguna instancia de `UnknownTypeHandler` ni de `ObjectTypeHandler`, y ninguna entrada para `JdbcType.OTHER`. `ArrayTypeHandler` solo aparece en el mapa por JdbcType (`ARRAY`), no asociado a un tipo Java.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java`

## Resolución de un handler

### `getTypeHandler(Type type, JdbcType jdbcType)` — orden de búsqueda

1. Si `type` es `ParamMap.class` → `null`.
2. Si `type == null` → `jdbcTypeHandlerMap.get(jdbcType)`.
3. Se obtiene el mapa JdbcType → handler del tipo con `getJdbcHandlerMap(type)` (ver jerarquía).
4. Si `type` es `Object.class`: se devuelve **solo** `jdbcHandlerMap.get(jdbcType)` (coincidencia exacta de JdbcType), o `null` si no hay mapa. No se aplican los pasos siguientes.
5. Si hay mapa: primero `get(jdbcType)`; si es `null`, `get(null)` (handler por defecto del tipo); si sigue `null`, `pickSoleHandler`: si todos los handlers del mapa son de la misma clase devuelve uno, y si hay clases distintas devuelve `null`.
6. Si no hay handler: `getSmartHandler(type, jdbcType)`.
7. Si no hay handler y `type` es un `ParameterizedType`: se repite la búsqueda con su tipo raw.

`hasTypeHandler(type, jdbcType)` es `type != null && getTypeHandler(type, jdbcType) != null`; `getTypeHandler(Type)` y `hasTypeHandler(Type)` equivalen a pasar `jdbcType = null`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java`

### Jerarquía (`getJdbcHandlerMap`)

- Si el tipo ya tiene entrada en `typeHandlerMap`, se usa (el centinela `NULL_TYPE_HANDLER_MAP` significa "nada").
- Si no, y el tipo es una `Class` que **no** es enum, se suben las **superclases** (no las interfaces) hasta encontrar la primera con entrada en `typeHandlerMap`; la búsqueda se detiene sin resultado al llegar a `Object` o a `null`. Se usa una copia (`new HashMap<>`) del mapa de la superclase.
- El resultado se guarda en `typeHandlerMap` para ese tipo (el centinela si no hubo resultado), de modo que la subida solo se hace una vez por tipo.

Los enums se excluyen de la subida por superclases; se resuelven en `getSmartHandler`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java`

### Smart handlers y enums (`getSmartHandler`)

Un "smart handler" es una clase de handler con un constructor público de **un solo argumento de tipo `java.lang.reflect.Type` o `Class`**. Al registrar la clase no se instancia: se guarda el constructor en `smartHandlers` para cada tipo Java mapeado (`computeIfAbsent`, el primero registrado gana). `getSmartHandler` busca un candidato recorriendo `smartHandlers`:

- tipo registrado igual al pedido → candidato y fin de la búsqueda;
- tipo registrado `Class` asignable desde el tipo pedido (también `Class`) → candidato (se sigue recorriendo; el orden de iteración del mapa decide si hay varios);
- tipo registrado `ParameterizedType` cuyo tipo raw es asignable desde el raw del tipo pedido (también parametrizado) → candidato.

Con candidato: se invoca el constructor (con la clase raw si su parámetro es `Class`, con el `Type` completo si no), **se registra** la instancia para `(type, jdbcType)` y se devuelve. Un fallo reflexivo lanza `TypeException("Failed to invoke constructor " + candidate)`.

Sin candidato, si el tipo es una `Class` asignable a `Enum`: se toma como clase del enum la superclase cuando la clase es anónima o `isEnum()` es `false` (constantes con cuerpo), se crea el handler con `getInstance(enumClass, defaultEnumTypeHandler)`, se registra para `(enumClass, jdbcType)` y se devuelve. En cualquier otro caso, `null`.

Efecto lateral: como la búsqueda registra lo que crea, `hasTypeHandler(unEnum)` siempre es `true` y deja el handler registrado.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java`

### Con clase de handler explícita

`getTypeHandler(type, jdbcType, typeHandlerClass)`:

1. Resuelve como arriba. Si hay resultado y (`typeHandlerClass == null` o la clase del resultado es exactamente `typeHandlerClass`), lo devuelve.
2. Si `typeHandlerClass == null`: vuelve a intentar `getSmartHandler(type, jdbcType)`.
3. Si no: busca una instancia ya registrada de esa clase en `allTypeHandlersMap` (`getMappingTypeHandler`, marcado `@Deprecated`); si no existe, crea una con `getInstance(type, typeHandlerClass)` **sin registrarla**.

`getInstance(javaType, handlerClass)` prueba constructores en este orden: `(Type)` y después `(Class)` —ambos solo si `javaType != null`— y finalmente el constructor sin argumentos. Si no hay ninguno: `TypeException("Unable to find a usable constructor for " + handlerClass)`; un fallo al invocar: `TypeException("Failed to invoke constructor for handler " + handlerClass)`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java`

## Registro de handlers propios

| Sobrecarga | Tipos Java | JdbcTypes |
|---|---|---|
| `register(JdbcType, TypeHandler)` | — (va a `jdbcTypeHandlerMap`) | el dado |
| `register(TypeHandler)` / `register(Class<?> handlerClass)` | `@MappedTypes` o, si no hay, los parámetros de tipo resueltos con `TypeParameterResolver.resolveClassTypeParams(TypeHandler.class, clazz)` | `@MappedJdbcTypes` o `{ null }` |
| `register(Class<?> javaType, TypeHandler)` / `register(Type javaType, Class<?> handlerClass)` | el dado | `@MappedJdbcTypes` o `{ null }` |
| `register(Type, JdbcType, TypeHandler)` / `register(Type, JdbcType, Class<?>)` | el dado | el dado |
| `register(String packageName)` | Escanea el paquete con `ResolverUtil.IsA(TypeHandler.class)` y registra cada clase que no sea anónima, interfaz ni abstracta | según anotaciones |

Reglas del registro:

- `@MappedJdbcTypes(value, includeNullJdbcType)`: `includeNullJdbcType` vale `false` por defecto; con `true` se añade además el JdbcType `null` (handler por defecto del tipo Java). Sin la anotación el handler se registra solo con JdbcType `null`.
- Registrar para un `(tipo Java, JdbcType)` ya ocupado **sustituye** al handler anterior (`map.put`). Los tipos Java `null` se ignoran.
- Si el tipo Java es un `ParameterizedType`, el handler se registra además bajo su tipo raw; si ahí ya había un handler **distinto** para ese JdbcType, se guarda un `ConflictedTypeHandler` en su lugar.
- Al registrar por clase: si no implementa `TypeHandler` → `IllegalArgumentException("'<clase>' does not implement TypeHandler.")`; si es un smart handler solo se guarda su constructor (y sus `@MappedJdbcTypes` no se usan en ese momento); en otro caso se instancia con el constructor sin argumentos y se registra.
- Varias sobrecargas están marcadas `@Deprecated(forRemoval = true)`: las que reciben `TypeReference` y `register(String, String)` (desde 3.6.0) y `register(Class<?>, JdbcType, TypeHandler<?>)` (desde 3.6.1).
- `getTypeHandlers()` devuelve una vista no modificable de `allTypeHandlersMap.values()`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/MappedTypes.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/MappedJdbcTypes.java`

`ConflictedTypeHandler` no convierte nada: sus cuatro métodos lanzan `ExecutorException("Multiple type-aware handlers are registered and being looked up without type; javaType=…, jdbcType=…, type handlers=…")` con la lista de clases en conflicto (acumula las de un conflicto anterior si lo había). El error aparece al **usar** el handler, no al registrarlo.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ConflictedTypeHandler.java`

## Handlers incluidos

### Primitivos, numéricos y cadenas

| Handler | Tipo Java | Escritura | Lectura | Nulo en lectura |
|---|---|---|---|---|
| `BooleanTypeHandler` | `Boolean` | `setBoolean` | `getBoolean` | `!result && wasNull()` → `null` |
| `ByteTypeHandler` | `Byte` | `setByte` | `getByte` | `result == 0 && wasNull()` → `null` |
| `ShortTypeHandler` | `Short` | `setShort` | `getShort` | ídem |
| `IntegerTypeHandler` | `Integer` | `setInt` | `getInt` | ídem |
| `LongTypeHandler` | `Long` | `setLong` | `getLong` | ídem |
| `FloatTypeHandler` | `Float` | `setFloat` | `getFloat` | ídem |
| `DoubleTypeHandler` | `Double` | `setDouble` | `getDouble` | ídem |
| `BigDecimalTypeHandler` | `BigDecimal` | `setBigDecimal` | `getBigDecimal` | el del driver |
| `BigIntegerTypeHandler` | `BigInteger` | `setBigDecimal(new BigDecimal(parameter))` | `getBigDecimal(...).toBigInteger()` | `null` si el decimal es `null` |
| `StringTypeHandler` | `String` | `setString` | `getString` | el del driver |
| `NStringTypeHandler` | `String` | `setNString` | `getNString` | el del driver |
| `CharacterTypeHandler` | `Character` | `setString(parameter.toString())` | primer carácter de `getString` | `null` si la cadena es `null` **o vacía** |
| `ObjectTypeHandler` | `Object` | `setObject(i, parameter)` | `getObject` | el del driver |

Exponen un singleton `INSTANCE`: `BooleanTypeHandler`, `ByteTypeHandler`, `ShortTypeHandler`, `IntegerTypeHandler`, `LongTypeHandler`, `FloatTypeHandler`, `DoubleTypeHandler`, `BigDecimalTypeHandler`, `StringTypeHandler`, `NStringTypeHandler`, `ObjectTypeHandler`, `ByteArrayTypeHandler`, `BlobTypeHandler`, `ClobTypeHandler`, `NClobTypeHandler`, `DateTypeHandler`, `DateOnlyTypeHandler`, `TimeOnlyTypeHandler`, `LocalDateTypeHandler` y `LocalTimeTypeHandler`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BooleanTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ByteTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ShortTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/IntegerTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/LongTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/FloatTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/DoubleTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BigDecimalTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BigIntegerTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/StringTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/NStringTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/CharacterTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ObjectTypeHandler.java`

### Fechas y horas

| Handler | Tipo Java | Escritura | Lectura |
|---|---|---|---|
| `DateTypeHandler` | `java.util.Date` | `setTimestamp(new Timestamp(parameter.getTime()))` | `getTimestamp` → `new Date(ts.getTime())` |
| `DateOnlyTypeHandler` | `java.util.Date` | `setDate(new java.sql.Date(parameter.getTime()))` | `getDate` → `new Date(...)` |
| `TimeOnlyTypeHandler` | `java.util.Date` | `setTime(new Time(parameter.getTime()))` | `getTime` → `new Date(...)` |
| `SqlDateTypeHandler` | `java.sql.Date` | `setDate` | `getDate` |
| `SqlTimeTypeHandler` | `java.sql.Time` | `setTime` | `getTime` |
| `SqlTimestampTypeHandler` | `java.sql.Timestamp` | `setTimestamp` | `getTimestamp` |
| `InstantTypeHandler` | `Instant` | `setTimestamp(Timestamp.from(parameter))` | `getTimestamp` → `toInstant()` |
| `LocalDateTimeTypeHandler` | `LocalDateTime` | `setObject(i, parameter)` | `getObject(col, LocalDateTime.class)` |
| `LocalDateTypeHandler` | `LocalDate` | `setObject` | `getObject(col, LocalDate.class)` |
| `LocalTimeTypeHandler` | `LocalTime` | `setObject` | `getObject(col, LocalTime.class)` |
| `OffsetDateTimeTypeHandler` | `OffsetDateTime` | `setObject` | `getObject(col, OffsetDateTime.class)` |
| `OffsetTimeTypeHandler` | `OffsetTime` | `setObject` | `getObject(col, OffsetTime.class)` |
| `ZonedDateTimeTypeHandler` | `ZonedDateTime` | `setObject` | `getObject(col, ZonedDateTime.class)` |
| `MonthTypeHandler` | `Month` | `setInt(month.getValue())` | `getInt` → `Month.of(...)`; `0 && wasNull()` → `null` |
| `YearTypeHandler` | `Year` | `setInt(year.getValue())` | `getInt` → `Year.of(...)`; `0 && wasNull()` → `null` |
| `YearMonthTypeHandler` | `YearMonth` | `setString(yearMonth.toString())` | `getString` → `YearMonth.parse(...)` |
| `JapaneseDateTypeHandler` | `JapaneseDate` | `setDate(Date.valueOf(LocalDate.ofEpochDay(parameter.toEpochDay())))` | `getDate` → `JapaneseDate.from(date.toLocalDate())` |

Los handlers de `java.time` basados en `setObject`/`getObject(…, Class)` no hacen ninguna conversión propia: delegan por completo en el driver.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/DateTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/DateOnlyTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TimeOnlyTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/SqlDateTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/SqlTimeTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/SqlTimestampTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/InstantTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/LocalDateTimeTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/LocalDateTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/LocalTimeTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/OffsetDateTimeTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/OffsetTimeTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ZonedDateTimeTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/MonthTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/YearTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/YearMonthTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/JapaneseDateTypeHandler.java`

### Binarios, LOB y XML

| Handler | Tipo Java | Escritura | Lectura |
|---|---|---|---|
| `ByteArrayTypeHandler` | `byte[]` | `setBytes` | `getBytes` |
| `ByteObjectArrayTypeHandler` | `Byte[]` | `setBytes` tras convertir a `byte[]` | `getBytes` convertido a `Byte[]` |
| `BlobTypeHandler` | `byte[]` | `setBinaryStream(i, new ByteArrayInputStream(parameter), parameter.length)` | `getBlob` → `blob.getBytes(1, (int) blob.length())` |
| `BlobByteObjectArrayTypeHandler` | `Byte[]` | `setBinaryStream` tras convertir a `byte[]` | `getBlob` → bytes convertidos a `Byte[]` |
| `BlobInputStreamTypeHandler` | `InputStream` | `setBlob(i, parameter)` | `getBlob` → `blob.getBinaryStream()` |
| `ClobTypeHandler` | `String` | `setCharacterStream(i, new StringReader(parameter), parameter.length())` | `getClob` → `clob.getSubString(1, (int) clob.length())` |
| `NClobTypeHandler` | `String` | `setNCharacterStream(...)` | `getNClob` → `getSubString(1, (int) length())` |
| `ClobReaderTypeHandler` | `Reader` | `setClob(i, parameter)` | `getClob` → `clob.getCharacterStream()` |
| `SqlxmlTypeHandler` | `String` | `ps.getConnection().createSQLXML()`, `setString`, `setSQLXML`, y `free()` en `finally` | `getSQLXML` → `getString()`, con `free()` en `finally` |

En todos, un LOB `null` se lee como `null`. Los handlers que materializan el LOB entero hacen un cast de la longitud a `int`. Los de stream (`BlobInputStreamTypeHandler`, `ClobReaderTypeHandler`) devuelven un stream ligado al LOB, sin copiarlo. La conversión `Byte[]` ↔ `byte[]` la hace la clase de paquete `ByteArrayUtils` elemento a elemento.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ByteArrayTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ByteObjectArrayTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BlobTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BlobByteObjectArrayTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BlobInputStreamTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ClobTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/NClobTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ClobReaderTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/SqlxmlTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ByteArrayUtils.java`

### Arrays SQL — `ArrayTypeHandler`

- Escritura: si el parámetro es un `java.sql.Array` se pasa con `ps.setArray` (liberarlo es responsabilidad del llamador). Si es un array Java, se resuelve el nombre de tipo SQL de su tipo componente, se crea con `ps.getConnection().createArrayOf(typeName, (Object[]) parameter)`, se asigna y se llama a `array.free()`. Cualquier otro tipo lanza `TypeException("ArrayType Handler requires SQL array or java array parameter and does not support type " + parameter.getClass())`.
- Lectura: `getArray(...)`; si no es `null` devuelve `array.getArray()` y llama a `array.free()`.
- `resolveTypeName(Class)` es `protected` (punto de extensión) y devuelve `JAVA_OBJECT` para los tipos que no están en la tabla.

| Tipo componente | Nombre SQL |
|---|---|
| `BigDecimal` | `NUMERIC` |
| `BigInteger`, `long`, `Long` | `BIGINT` |
| `boolean`, `Boolean` | `BOOLEAN` |
| `byte[]` | `VARBINARY` |
| `byte`, `Byte` | `TINYINT` |
| `Short` | `SMALLINT` |
| `int`, `Integer` | `INTEGER` |
| `float`, `Float` | `REAL` |
| `double`, `Double` | `DOUBLE` |
| `String` | `VARCHAR` |
| `java.sql.Date`, `LocalDate` | `DATE` |
| `java.sql.Time`, `LocalTime` | `TIME` |
| `Calendar`, `java.util.Date`, `Timestamp`, `LocalDateTime` | `TIMESTAMP` |
| `OffsetDateTime` | `TIMESTAMP_WITH_TIMEZONE` |
| `OffsetTime` | `TIME_WITH_TIMEZONE` |
| `URL` | `DATALINK` |

Observaciones tal como está el código: la tabla incluye `Short.class` pero **no** `short.class` (un componente `short` cae en `JAVA_OBJECT`), y el cast a `Object[]` no admite arrays de primitivos aunque `int`, `long`, etc. figuren en la tabla.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ArrayTypeHandler.java`

### Enums

| | `EnumTypeHandler` (por defecto) | `EnumOrdinalTypeHandler` |
|---|---|---|
| Constructor | `(Class<E> type)`; `null` → `IllegalArgumentException("Type argument cannot be null")` | ídem; además, si `type.getEnumConstants()` es `null` → `IllegalArgumentException(type.getSimpleName() + " does not represent an enum type.")` |
| Escritura | `jdbcType == null` → `setString(i, parameter.name())`; si no, `setObject(i, parameter.name(), jdbcType.TYPE_CODE)` | `setInt(i, parameter.ordinal())` |
| Lectura | `getString` → `Enum.valueOf(type, s)`; `null` si la cadena es `null` | `getInt` → `enums[ordinal]`; `null` si `ordinal == 0 && wasNull()` |
| Valor inválido | La excepción de `Enum.valueOf` | `IllegalArgumentException("Cannot convert " + ordinal + " to " + type.getSimpleName() + " by ordinal value.")` |

Ambos tienen constructor `(Class)`, así que el registro los crea por tipo de enum. El handler por defecto para enums se cambia con `TypeHandlerRegistry.setDefaultEnumTypeHandler` (expuesto también desde `Configuration.setDefaultEnumTypeHandler`).
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/EnumTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/EnumOrdinalTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

### UnknownTypeHandler

Está marcado `@Deprecated(since = "3.6.0", forRemoval = true)` y el registro **no** lo instala por defecto. Fuera de su propio fichero aparece sobre todo como valor centinela: es el `default` del atributo `typeHandler()` de las anotaciones `@Result`, `@Arg` y `@TypeDiscriminator`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/UnknownTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Result.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Arg.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/TypeDiscriminator.java`

Cuando se usa, resuelve el handler real en cada llamada:

| Operación | Resolución |
|---|---|
| `setNonNullParameter` | `registry.getTypeHandler(parameter.getClass(), jdbcType)`; si es `null` o es otro `UnknownTypeHandler`, `ObjectTypeHandler.INSTANCE` |
| `getNullableResult(rs, columnName)` | Construye un mapa nombre → índice recorriendo el `ResultSetMetaData` (con `getColumnLabel` si `config.isUseColumnLabel()`, si no `getColumnName`); si encuentra la columna resuelve por metadatos; en cualquier otro caso `ObjectTypeHandler.INSTANCE`. Una `SQLException` → `TypeException("Error determining JDBC type for column " + column + ".  Cause: " + e)` |
| `getNullableResult(rs, columnIndex)` | Resuelve por metadatos; `null` o `UnknownTypeHandler` → `ObjectTypeHandler.INSTANCE` |
| `getNullableResult(cs, columnIndex)` | Directamente `cs.getObject(columnIndex)` |

Resolución por metadatos: obtiene el `JdbcType` con `JdbcType.forCode(rsmd.getColumnType(i))` y la clase Java con `Resources.classForName(rsmd.getColumnClassName(i))`; cualquier excepción en esos dos pasos se traga y deja el valor a `null`. Con ambos busca por `(javaType, jdbcType)`; solo con la clase, por tipo Java; solo con el JdbcType, en el mapa por JdbcType. El mapa nombre → índice se reconstruye en cada lectura por nombre.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/UnknownTypeHandler.java`

## TypeReference

Clase abstracta que captura en su constructor el argumento de tipo genérico de la subclase (`getGenericSuperclass()`), subiendo por la jerarquía hasta encontrar una superclase parametrizada. Si llega a `TypeReference` sin parámetro lanza `TypeException("'<clase>' extends TypeReference but misses the type parameter. Remove the extension or add a type parameter to it.")`. `getRawType()` es `final` y devuelve el `Type` capturado. En este repositorio solo la usan las sobrecargas deprecadas de `TypeHandlerRegistry`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeReference.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java`

## SimpleTypeRegistry

`SimpleTypeRegistry.isSimpleType(Class)` comprueba pertenencia exacta (`Set.contains`, sin subclases) a un conjunto fijo de 13 clases: `String`, `Byte`, `Short`, `Character`, `Integer`, `Long`, `Float`, `Double`, `Boolean`, `java.util.Date`, `Class`, `BigInteger`, `BigDecimal`. No incluye los `Class` primitivos ni los tipos `java.sql` o `java.time`. Lo usa, por ejemplo, `TextSqlNode` para decidir si liga el parámetro como `value` (véase [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md))).
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/SimpleTypeRegistry.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/TextSqlNode.java`

## TypeAliasRegistry

### Alias por defecto (58 registros en el constructor)

Los alias se guardan en minúsculas. El patrón: sin prefijo → tipo envoltorio; prefijo `_` → primitivo; sufijo `[]` → array.

| Alias | Clase | Con `[]` |
|---|---|---|
| `string` | `String` | — |
| `byte` | `Byte` | `Byte[]` |
| `char`, `character` | `Character` | `Character[]` |
| `long` | `Long` | `Long[]` |
| `short` | `Short` | `Short[]` |
| `int`, `integer` | `Integer` | `Integer[]` |
| `double` | `Double` | `Double[]` |
| `float` | `Float` | `Float[]` |
| `boolean` | `Boolean` | `Boolean[]` |
| `_byte` | `byte` | `byte[]` |
| `_char`, `_character` | `char` | `char[]` |
| `_long` | `long` | `long[]` |
| `_short` | `short` | `short[]` |
| `_int`, `_integer` | `int` | `int[]` |
| `_double` | `double` | `double[]` |
| `_float` | `float` | `float[]` |
| `_boolean` | `boolean` | `boolean[]` |
| `date` | `java.util.Date` | `Date[]` |
| `decimal`, `bigdecimal` | `BigDecimal` | `BigDecimal[]` |
| `biginteger` | `BigInteger` | `BigInteger[]` |
| `object` | `Object` | `Object[]` |
| `map` | `Map` | — |
| `hashmap` | `HashMap` | — |
| `list` | `List` | — |
| `arraylist` | `ArrayList` | — |
| `collection` | `Collection` | — |
| `iterator` | `Iterator` | — |
| `ResultSet` (clave `resultset`) | `java.sql.ResultSet` | — |

La columna "Con `[]`" indica la clase del alias con sufijo `[]` (por ejemplo `int[]` → `Integer[]`, `_int[]` → `int[]`); `string` no tiene variante array. `Configuration` añade sobre este registro sus propios alias (entre otros: `JDBC`, `MANAGED`, `JNDI`, `POOLED`, `UNPOOLED`, `PERPETUAL`, `FIFO`, `LRU`, `SOFT`, `WEAK`, `DB_VENDOR`, `XML`, `RAW`, los de logging, `CGLIB`, `JAVASSIST`).
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeAliasRegistry.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

### Resolución y registro

| Método | Comportamiento |
|---|---|
| `resolveAlias(String)` | `null` → `null`. Pasa la cadena a minúsculas con `Locale.ENGLISH`; si es una clave registrada devuelve su clase; si no, `Resources.classForName(string)` con la cadena **original**. `ClassNotFoundException` → `TypeException("Could not resolve type alias '" + string + "'.  Cause: " + e)` |
| `registerAlias(String alias, Class<?> value)` | `alias == null` → `TypeException("The parameter alias cannot be null")`. Clave en minúsculas. Si ya existe con una clase no nula **distinta** → `TypeException("The alias '" + alias + "' is already mapped to the value '" + <clase existente> + "'.")`. Volver a registrar la misma clase no falla |
| `registerAlias(Class<?> type)` | Alias = `type.getSimpleName()`, o el valor de `@Alias` si la clase está anotada |
| `registerAlias(String alias, String value)` | Carga la clase con `Resources.classForName`; fallo → `TypeException("Error registering type alias " + alias + " for " + value + ". Cause: " + e)` |
| `registerAliases(String packageName)` | Equivale a `registerAliases(packageName, Object.class)` |
| `registerAliases(String packageName, Class<?> superType)` | Escanea con `ResolverUtil.IsA(superType)` y registra cada clase que no sea anónima, interfaz ni clase miembro |
| `getTypeAliases()` | Copia inmutable (`Map.copyOf`) |

Los alias son insensibles a mayúsculas; un nombre de clase completo sí distingue mayúsculas porque se carga con la cadena original. `@Alias` es una anotación de tipo con un único elemento `value()`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeAliasRegistry.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/Alias.java`

## Puntos a recordar

- `getTypeHandler(Object.class, jdbcType)` solo devuelve algo si alguien registró un handler para `Object.class` con ese JdbcType exacto; por defecto no hay ninguno.
- Buscar con tipo Java `null` usa únicamente el mapa por JdbcType.
- La herencia de handlers sigue superclases, no interfaces; para cubrir una interfaz o una jerarquía hay que usar un smart handler (constructor con `Type` o `Class`).
- Un parámetro `null` necesita `JdbcType`; sin él `BaseTypeHandler` lanza `TypeException`.
- `CharacterTypeHandler` convierte la cadena vacía en `null`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BaseTypeHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/CharacterTypeHandler.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión de conjunto; dónde intervienen los handlers en la ejecución
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — `DefaultParameterHandler` invoca `setParameter` de cada handler
- [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) — uso de `getResult` y de la resolución por tipo Java/JDBC al leer columnas
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — `ParameterMapping` y `ResultMapping` guardan el handler resuelto
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — el builder de configuración es quien alimenta ambos registros
- [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) — `TypeParameterResolver`, usado para deducir los tipos Java de un handler
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — `jdbcTypeForNull`, `defaultEnumTypeHandler` y alias añadidos por `Configuration`
- [[io-recursos-y-vfs|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)) — artículo relacionado que remite a este
- [[mybatis-mapa-de-paquetes-y-clases|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)) — artículo relacionado que remite a este
- [[utilidades-jdbc|Utilidades JDBC (SQL, ScriptRunner, SqlRunner)]] ([Utilidades JDBC (SQL, ScriptRunner, SqlRunner)](../concepts/utilidades-jdbc.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: todo `src/main/java/org/apache/ibatis/type/` (`TypeHandler.java`, `BaseTypeHandler.java`, `TypeHandlerRegistry.java`, `TypeAliasRegistry.java`, `JdbcType.java`, `MappedTypes.java`, `MappedJdbcTypes.java`, `Alias.java`, `TypeReference.java`, `SimpleTypeRegistry.java`, `TypeException.java`, `ByteArrayUtils.java`, `ConflictedTypeHandler.java`, `UnknownTypeHandler.java`, `ObjectTypeHandler.java`, `EnumTypeHandler.java`, `EnumOrdinalTypeHandler.java`, `ArrayTypeHandler.java` y los handlers `Boolean`, `Byte`, `Short`, `Integer`, `Long`, `Float`, `Double`, `BigDecimal`, `BigInteger`, `String`, `NString`, `Character`, `ByteArray`, `ByteObjectArray`, `Blob`, `BlobByteObjectArray`, `BlobInputStream`, `Clob`, `NClob`, `ClobReader`, `Sqlxml`, `Date`, `DateOnly`, `TimeOnly`, `SqlDate`, `SqlTime`, `SqlTimestamp`, `Instant`, `LocalDateTime`, `LocalDate`, `LocalTime`, `OffsetDateTime`, `OffsetTime`, `ZonedDateTime`, `Month`, `Year`, `YearMonth`, `JapaneseDate`); de apoyo: `session/Configuration.java`, `annotations/Result.java`, `annotations/Arg.java`, `annotations/TypeDiscriminator.java`, `scripting/xmltags/TextSqlNode.java`
