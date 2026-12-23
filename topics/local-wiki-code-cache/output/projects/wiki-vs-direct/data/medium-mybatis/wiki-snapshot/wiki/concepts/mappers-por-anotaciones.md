---
title: "Mappers por anotaciones"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, anotaciones, mapper, sql-provider, builder]
aliases: [MapperAnnotationBuilder, ProviderSqlSource, ProviderContext, ProviderMethodResolver, MethodResolver, "@Select", "@Options", "@SelectProvider", "@NamedResultMap", annotations]
confidence: medium-high
volatility: warm
summary: "Cómo MapperAnnotationBuilder convierte una interfaz mapper anotada en MappedStatement y ResultMap: carga del XML asociado, selección de anotación por databaseId, nombres de resultMap generados y opciones por defecto. Incluye la tabla completa de anotaciones con atributos y valores por defecto, y el funcionamiento de los SQL providers (ProviderSqlSource)."
---

# Mappers por anotaciones

> El paquete `org.apache.ibatis.annotations` define las anotaciones con las que se declaran sentencias, opciones, cachés y result maps directamente sobre una interfaz mapper; el paquete `org.apache.ibatis.builder.annotation` las interpreta. `MapperAnnotationBuilder` recorre los métodos de la interfaz y registra en la `Configuration` los mismos objetos (`MappedStatement`, `ResultMap`, `Cache`) que produciría un mapper XML, y `ProviderSqlSource` permite que el SQL lo genere en tiempo de ejecución un método Java (SQL provider).

## Visión general del flujo

1. Alguien (el registro de mappers, ver [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md))) crea un `MapperAnnotationBuilder(configuration, type)` y llama a `parse()`.
2. El constructor crea un `MapperBuilderAssistant` cuyo nombre de recurso es el nombre de la clase con `.` sustituido por `/` más el sufijo literal `".java (best guess)"`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`
3. `parse()` ejecuta, en este orden y solo si `configuration.isResourceLoaded(type.toString())` es falso: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`
   1. `loadXmlResource()` (XML asociado, ver más abajo).
   2. `configuration.addLoadedResource(type.toString())` (la clave es `type.toString()`, es decir `"interface a.b.Mapper"`).
   3. `assistant.setCurrentNamespace(type.getName())`: el namespace es el nombre completo de la interfaz.
   4. `parseCache()` (`@CacheNamespace`) y `parseCacheRef()` (`@CacheNamespaceRef`).
   5. `@NamedResultMap` directa sobre el tipo y, después, el contenedor `@NamedResultMaps`.
   6. Para cada método de `type.getMethods()` que pueda tener sentencia: si lleva `@Select` o `@SelectProvider` aplicable y **no** lleva `@ResultMap`, se genera su result map (`parseResultMap`); después `parseStatement(method)`.
4. Fuera del `if` (es decir, siempre, aunque el recurso ya estuviera cargado) llama a `configuration.parsePendingMethods(false)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

Un método "puede tener sentencia" si no es *bridge* ni `default` (`canHaveStatement`: `!method.isBridge() && !method.isDefault()`). Como se itera `getMethods()`, también se procesan los métodos heredados de superinterfaces. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

Si `parseStatement` lanza `IncompleteElementException` (por ejemplo, referencia a un result map aún no registrado), el método se aparca con `configuration.addIncompleteMethod(new MethodResolver(this, method))`. `MethodResolver` solo guarda el builder y el método, y su `resolve()` vuelve a llamar a `annotationBuilder.parseStatement(method)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MethodResolver.java`

## Carga del XML asociado

`loadXmlResource()` busca un mapper XML con el mismo nombre que la interfaz: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

- Solo actúa si `configuration.isResourceLoaded("namespace:" + type.getName())` es falso. Esa marca la pone `XMLMapperBuilder` al enlazar el namespace, y evita el bucle XML → interfaz → XML (ver [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md))).
- Ruta buscada: `type.getName().replace('.', '/') + ".xml"`.
- Primer intento: `type.getResourceAsStream("/" + xmlResource)`. Si devuelve `null`, segundo intento: `Resources.getResourceAsStream(type.getClassLoader(), xmlResource)`; la `IOException` de este segundo intento se ignora ("resource is not required").
- Si se encontró, se parsea con `new XMLMapperBuilder(inputStream, configuration, xmlResource, configuration.getSqlFragments(), type).parse()`.

El XML es opcional: su ausencia no produce error. Se carga **antes** de procesar las anotaciones, de modo que caché y result maps del XML ya existen cuando se parsean los métodos.

## Catálogo de anotaciones

Todas tienen `@Retention(RUNTIME)` y `@Documented`. "Repetible" indica `@Repeatable` y su contenedor.

### Sentencias SQL

| Anotación | Target | Atributos (valor por defecto) | Repetible | Cita |
|---|---|---|---|---|
| `@Select` | METHOD | `String[] value` (obligatorio); `databaseId` (`""`); `affectData` (`false`) | `Select.List` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Select.java` |
| `@Insert` | METHOD | `String[] value` (obligatorio); `databaseId` (`""`) | `Insert.List` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Insert.java` |
| `@Update` | METHOD | `String[] value` (obligatorio); `databaseId` (`""`) | `Update.List` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Update.java` |
| `@Delete` | METHOD | `String[] value` (obligatorio); `databaseId` (`""`) | `Delete.List` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Delete.java` |
| `@SelectProvider` | METHOD | `Class<?> value` (`void.class`); `Class<?> type` (`void.class`); `method` (`""`); `databaseId` (`""`); `affectData` (`false`) | `SelectProvider.List` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/SelectProvider.java` |
| `@InsertProvider` | METHOD | `value` (`void.class`); `type` (`void.class`); `method` (`""`); `databaseId` (`""`) | `InsertProvider.List` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/InsertProvider.java` |
| `@UpdateProvider` | METHOD | `value` (`void.class`); `type` (`void.class`); `method` (`""`); `databaseId` (`""`) | `UpdateProvider.List` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/UpdateProvider.java` |
| `@DeleteProvider` | METHOD | `value` (`void.class`); `type` (`void.class`); `method` (`""`); `databaseId` (`""`) | `DeleteProvider.List` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/DeleteProvider.java` |

Las cadenas de `value` se unen con un espacio y se recorta el resultado (`String.join(" ", strings).trim()`) antes de pasarlas al `LanguageDriver.createSqlSource(...)`; el Javadoc de `@Select` muestra un array que empieza por `"<script>"` y acaba en `"</script>"` para SQL dinámico (lo interpreta el `LanguageDriver`, ver [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md))). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Select.java`

`affectData = true` marca un SELECT que modifica datos (el Javadoc cita `RETURNING` de PostgreSQL u `OUTPUT` de SQL Server); se propaga al `MappedStatement` como *dirty select*. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Select.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

### Opciones y claves

| Anotación | Target | Atributos (valor por defecto) | Repetible | Cita |
|---|---|---|---|---|
| `@Options` | METHOD | `useCache` (`true`); `flushCache` (`FlushCachePolicy.DEFAULT`); `resultSetType` (`ResultSetType.DEFAULT`); `statementType` (`StatementType.PREPARED`); `fetchSize` (`-1`); `timeout` (`-1`); `useGeneratedKeys` (`false`); `keyProperty` (`""`); `keyColumn` (`""`); `resultSets` (`""`); `databaseId` (`""`) | `Options.List` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Options.java` |
| `@SelectKey` | METHOD | `String[] statement` (obligatorio); `keyProperty` (obligatorio); `keyColumn` (`""`); `boolean before` (obligatorio); `Class<?> resultType` (obligatorio); `statementType` (`StatementType.PREPARED`); `databaseId` (`""`) | `SelectKey.List` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/SelectKey.java` |
| `@Lang` | METHOD | `Class<? extends LanguageDriver> value` (obligatorio) | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Lang.java` |
| `@ResultOrdered` | METHOD | `boolean value` (`true`) | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/ResultOrdered.java` |
| `@Flush` | METHOD | sin atributos (marcador para invocar *flush statements* desde el mapper) | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Flush.java` |
| `@Param` | PARAMETER | `String value` (obligatorio): nombre del parámetro | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Param.java` |
| `@MapKey` | METHOD | `String value` (obligatorio): propiedad/columna usada como clave del `Map` devuelto | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/MapKey.java` |

`Options.FlushCachePolicy` tiene tres valores: `DEFAULT` (`false` para select, `true` para insert/update/delete), `TRUE` y `FALSE`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Options.java`

### Mapeo de resultados

| Anotación | Target | Atributos (valor por defecto) | Repetible | Cita |
|---|---|---|---|---|
| `@Results` | METHOD | `id` (`""`); `Result[] value` (`{}`) | no (es el contenedor de `@Result`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Results.java` |
| `@Result` | METHOD | `id` (`false`); `column` (`""`); `property` (`""`); `javaType` (`void.class`); `jdbcType` (`JdbcType.UNDEFINED`); `typeHandler` (`UnknownTypeHandler.class`); `one` (`@One`); `many` (`@Many`) | `Results` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Result.java` |
| `@One` | ninguno (`@Target({})`) | `columnPrefix` (`""`); `resultMap` (`""`); `select` (`""`); `fetchType` (`FetchType.DEFAULT`) | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/One.java` |
| `@Many` | ninguno (`@Target({})`) | `columnPrefix` (`""`); `resultMap` (`""`); `select` (`""`); `fetchType` (`FetchType.DEFAULT`) | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Many.java` |
| `@ConstructorArgs` | METHOD | `Arg[] value` (`{}`) | no (contenedor de `@Arg`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/ConstructorArgs.java` |
| `@Arg` | METHOD | `id` (`false`); `column` (`""`); `javaType` (`void.class`); `jdbcType` (`JdbcType.UNDEFINED`); `typeHandler` (`UnknownTypeHandler.class`); `select` (`""`); `resultMap` (`""`); `name` (`""`); `columnPrefix` (`""`) | `ConstructorArgs` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Arg.java` |
| `@TypeDiscriminator` | METHOD | `column` (obligatorio); `javaType` (`void.class`); `jdbcType` (`JdbcType.UNDEFINED`); `typeHandler` (`UnknownTypeHandler.class`); `Case[] cases` (obligatorio) | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/TypeDiscriminator.java` |
| `@Case` | ninguno (`@Target({})`) | `value` (obligatorio); `Class<?> type` (obligatorio); `Result[] results` (`{}`); `Arg[] constructArgs` (`{}`) | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Case.java` |
| `@ResultMap` | METHOD | `String[] value` (obligatorio): ids de result maps existentes | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/ResultMap.java` |
| `@ResultType` | METHOD | `Class<?> value` (obligatorio): tipo de fila para métodos `void` con `ResultHandler` | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/ResultType.java` |
| `@NamedResultMap` | TYPE | `id` (obligatorio); `Class<?> javaType` (obligatorio); `Arg[] constructorArguments` (`{}`); `Result[] propertyMappings` (`{}`); `typeDiscriminator` (`@TypeDiscriminator(column = NULL_TYPE_DISCRIMINATOR, cases = {})`) | `NamedResultMaps` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/NamedResultMap.java` |
| `@NamedResultMaps` | TYPE | `NamedResultMap[] value` (`{}`) | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/NamedResultMaps.java` |
| `@AutomapConstructor` | CONSTRUCTOR | sin atributos (marca el constructor a usar en el automapeo) | no | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/AutomapConstructor.java` |

`AnnotationConstants.NULL_TYPE_DISCRIMINATOR` vale `"--NULL TYPE DISCRIMINATOR--"`: un nombre de columna deliberadamente inválido que hace de centinela de "sin discriminador" en `@NamedResultMap` (las anotaciones no admiten `null` como valor por defecto). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/AnnotationConstants.java`

### Nivel de tipo: caché y marcador

| Anotación | Target | Atributos (valor por defecto) | Cita |
|---|---|---|---|
| `@CacheNamespace` | TYPE | `implementation` (`PerpetualCache.class`); `eviction` (`LruCache.class`); `flushInterval` (`0`); `size` (`1024`); `readWrite` (`true`); `blocking` (`false`); `Property[] properties` (`{}`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/CacheNamespace.java` |
| `@CacheNamespaceRef` | TYPE | `Class<?> value` (`void.class`); `name` (`""`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/CacheNamespaceRef.java` |
| `@Property` | ninguno (`@Target({})`) | `name` (obligatorio); `value` (obligatorio; valor o placeholder) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Property.java` |
| `@Mapper` | TYPE, METHOD, FIELD, PARAMETER; además `@Inherited` | sin atributos (marcador) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Mapper.java` |

## Caché por anotaciones

`parseCache()`: si hay `@CacheNamespace`, llama a `assistant.useNewCache(implementation, eviction, flushInterval, size, readWrite, blocking, props)` con estas conversiones: `size == 0` → `null`; `flushInterval == 0` → `null`; `properties` vacío → `null`; en caso contrario cada `@Property.value` pasa por `PropertyParser.parse(value, configuration.getVariables())`, así que admite placeholders `${...}`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

`parseCacheRef()`: con `@CacheNamespaceRef` hay que dar exactamente uno de `value` o `name`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

| Condición | Resultado |
|---|---|
| `value == void.class` y `name` vacío | `BuilderException("Should be specified either value() or name() attribute in the @CacheNamespaceRef")` |
| `value != void.class` y `name` no vacío | `BuilderException("Cannot use both value() and name() attribute in the @CacheNamespaceRef")` |
| solo `value` | namespace = `value.getName()` |
| solo `name` | namespace = `name` |

Si `assistant.useCacheRef(namespace)` lanza `IncompleteElementException`, se registra un `CacheRefResolver` pendiente con `configuration.addIncompleteCacheRef(...)`. Véase [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)).

## Selección de anotación y databaseId

Toda lectura de anotaciones "con databaseId" pasa por `getAnnotationWrapper(method, errorIfNoMatch, targetTypes)`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

1. Recoge con `method.getAnnotationsByType(x)` todas las anotaciones de los tipos pedidos (incluye las repetidas dentro de sus contenedores `List`) y las envuelve en `AnnotationWrapper`.
2. Las indexa por `databaseId` en un mapa. Si dos anotaciones comparten el mismo `databaseId`, lanza `BuilderException` con el mensaje `Detected conflicting annotations '%s' and '%s' on '%s'.` (el último argumento es `claseDeclarante.nombreMétodo`).
3. Si `configuration.getDatabaseId()` no es `null`, busca la entrada con ese id; si no hay, usa la entrada con `databaseId` `""` (la anotación por defecto).
4. Si `errorIfNoMatch` es `true`, no hay coincidencia y el mapa **no** está vacío, lanza `BuilderException`: `Could not find a statement annotation that correspond a current database or default statement on method '%s.%s'. Current database id is [%s].`

**Anotaciones excluyentes.** El conjunto `statementAnnotationTypes` contiene las ocho anotaciones de sentencia (`Select`, `Update`, `Insert`, `Delete` y sus cuatro `*Provider`). Como todas comparten el mismo mapa por `databaseId`, un método no puede tener dos anotaciones de sentencia para el mismo `databaseId`, sean del mismo tipo o de tipos distintos (por ejemplo `@Select` + `@SelectProvider`, o `@Select` + `@Update`, ambas sin `databaseId`): el paso 2 lanza la excepción de conflicto. Sí se permiten varias si cada una tiene un `databaseId` distinto. La misma regla se aplica por separado a `@Options` (entre sí) y a `@SelectKey` (entre sí), que se buscan con `errorIfNoMatch = false`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

`AnnotationWrapper` deriva de cada anotación su `databaseId`, su `SqlCommandType` y `dirtySelect`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

| Anotación | `SqlCommandType` | `dirtySelect` |
|---|---|---|
| `@Select`, `@SelectProvider` | `SELECT` | `affectData()` |
| `@Update`, `@UpdateProvider` | `UPDATE` | `false` |
| `@Insert`, `@InsertProvider` | `INSERT` | `false` |
| `@Delete`, `@DeleteProvider` | `DELETE` | `false` |
| `@Options`, `@SelectKey` | `UNKNOWN` (databaseId tomado de la anotación) | `false` |
| cualquier otra (p. ej. `@ResultOrdered`) | `UNKNOWN`, databaseId `""` | `false` |

Un método sin ninguna anotación de sentencia no genera `MappedStatement` ni error: `parseStatement` usa `ifPresent`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

## parseStatement: de método a MappedStatement

El id de la sentencia es `type.getName() + "." + method.getName()`; no incluye los tipos de parámetros, así que la sobrecarga de métodos mapper produce ids repetidos. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

**Tipo de parámetro** (`getParameterType`): se ignoran los parámetros asignables a `RowBounds` o `ResultHandler`. Si queda exactamente un parámetro y no lleva `@Param`, ese es el tipo; si hay más de uno, o el único lleva `@Param`, el tipo es `ParamMap.class`; si no queda ninguno, `null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

**Lenguaje**: `configuration.getLanguageDriver(langClass)`, con `langClass` = valor de `@Lang` o `null` si no hay anotación. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

**Tipo de retorno** (`getReturnType`), a partir de `TypeParameterResolver.resolveReturnType(method, type)`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

| Retorno resuelto | Tipo de resultado |
|---|---|
| `Class` array | tipo componente |
| `void` | valor de `@ResultType` si existe; si no, `void` |
| `Collection<X>` o `Cursor<X>` (un argumento de tipo) | `X`; si `X` es parametrizado, su tipo crudo; si es array genérico, la clase array correspondiente (soporta `List<byte[]>`) |
| `Map<K, V>` **con** `@MapKey` (dos argumentos) | `V` (o su tipo crudo) |
| `Map<K, V>` sin `@MapKey` | el propio `method.getReturnType()` |
| `Optional<X>` | `X` si es `Class`; si no, `method.getReturnType()` |
| otros | `method.getReturnType()` |

El método estático público `getMethodReturnType(mapperFqn, localStatementId)` aplica la misma lógica buscando por nombre el primer método no bridge/no default de la clase `mapperFqn`; devuelve `null` si algún argumento es `null`, si la clase no existe (`ClassNotFoundException` ignorada) o si no hay método con ese nombre. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

### Valores por defecto y efecto de @Options

| Parámetro del statement | Sin `@Options` | Con `@Options` |
|---|---|---|
| `flushCache` | `!isSelect` | `TRUE` → `true`; `FALSE` → `false`; `DEFAULT` → se mantiene `!isSelect` |
| `useCache` | `isSelect` | `options.useCache()` (por defecto `true`, **también** en insert/update/delete) |
| `fetchSize` | `null` | `options.fetchSize()` si es `> -1` o igual a `Integer.MIN_VALUE`; si no `null` |
| `timeout` | `null` | `options.timeout()` si es `> -1`; si no `null` |
| `statementType` | `StatementType.PREPARED` | `options.statementType()` |
| `resultSetType` | `configuration.getDefaultResultSetType()` | `options.resultSetType()` salvo que sea `ResultSetType.DEFAULT` |
| `resultSets` | `null` | `options.resultSets()`, o `null` si está vacío/en blanco |
| `resultOrdered` | `false` | no depende de `@Options`: es `@ResultOrdered.value()` si la anotación está presente |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

El `parameterMap` siempre es `null` y el `databaseId` del statement es el de la anotación de sentencia elegida. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

### KeyGenerator

Solo para `INSERT` y `UPDATE`; en cualquier otro tipo de comando se usa `NoKeyGenerator.INSTANCE`. Orden de precedencia: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

1. Si hay `@SelectKey` aplicable: `handleSelectKeyAnnotation(...)`; `keyProperty` = `selectKey.keyProperty()` y `keyColumn` del statement principal queda `null`. Tiene prioridad sobre `@Options`.
2. Si no hay `@Options`: `Jdbc3KeyGenerator.INSTANCE` si `configuration.isUseGeneratedKeys()`, si no `NoKeyGenerator.INSTANCE`.
3. Con `@Options`: `Jdbc3KeyGenerator.INSTANCE` si `options.useGeneratedKeys()`, si no `NoKeyGenerator.INSTANCE`; `keyProperty`/`keyColumn` se toman de `@Options`. En este caso el ajuste global `useGeneratedKeys` no se consulta.

`handleSelectKeyAnnotation` registra un segundo `MappedStatement` con id `<idDelStatement>` + `SelectKeyGenerator.SELECT_KEY_SUFFIX`, tipo `SELECT`, `useCache = false`, `flushCache = false`, `fetchSize`/`timeout`/`parameterMap`/`resultMap`/`resultSetType` a `null`, `NoKeyGenerator`, `resultType` = `selectKey.resultType()` y `databaseId` = el de la anotación o `null` si está vacío. Después crea `new SelectKeyGenerator(keyStatement, selectKey.before())` y lo registra con `configuration.addKeyGenerator(id, ...)`. Véase [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

## Result maps generados

### Nombre del result map

`generateResultMapName(method)`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

- Si el método tiene `@Results` con `id` no vacío: `type.getName() + "." + results.id()`.
- Si no: `type.getName() + "." + method.getName()` seguido de `-` + `getSimpleName()` de cada tipo de parámetro; si el método no tiene parámetros, el sufijo es `-void`. Ejemplos: `a.b.UserMapper.selectById-int`, `a.b.UserMapper.selectAll-void`, `a.b.UserMapper.find-String-RowBounds`.

En `parseStatement`, para un SELECT, el `resultMapId` es `String.join(",", @ResultMap.value())` si hay `@ResultMap`, y en otro caso el nombre generado anterior. Para comandos que no son SELECT es `null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

El result map implícito se crea en `parse()` solo cuando hay `@Select`/`@SelectProvider` aplicable y no hay `@ResultMap`; se crea aunque no existan `@Result`/`@Arg` (un result map sin mapeos explícitos con el tipo de retorno del método). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

### Construcción (applyResultMap)

Orden: argumentos de constructor (`@Arg`), resultados (`@Result`), discriminador, `assistant.addResultMap(id, returnType, null, disc, mappings, null)` (sin `extends` ni `autoMapping`; hay un `TODO add AutoMappingBehaviour`) y, por último, un result map por cada `@Case`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

- **`@Arg`**: flag `CONSTRUCTOR` (más `ID` si `id = true`); `name`, `column`, `select`, `resultMap` y `columnPrefix` vacíos o en blanco se convierten en `null`; `javaType == void.class` → `null`; `jdbcType == UNDEFINED` → `null`; `typeHandler == UnknownTypeHandler.class` → `null`; `lazy` siempre `false`. La lista resultante se pasa por `ResultMappingConstructorResolver(configuration, mappings, resultType, resultMapId).resolveWithConstructor()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`
- **`@Result`**: mismas conversiones a `null`. El select anidado es `one.select` o, si está vacío, `many.select`; el result map anidado es `one.resultMap` o `many.resultMap`. Si el id no contiene `.`, se le antepone `type.getName() + "."`. `columnPrefix` (de `one`, o de `many` si el de `one` está vacío) solo se aplica cuando hay result map anidado. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`
- Declarar `select` tanto en `@One` como en `@Many` del mismo `@Result`, o `resultMap` en ambos, lanza `BuilderException("Cannot use both @One and @Many annotations in the same @Result")`. La comprobación es por atributo: `one.select` junto con `many.resultMap` no dispara la excepción. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`
- **Lazy** (`isLazy`): parte de `configuration.isLazyLoadingEnabled()`; si `one.select` no está vacío y `one.fetchType != DEFAULT`, vale `fetchType == LAZY`; si no, lo mismo con `many`. Véase [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`
- **`@TypeDiscriminator`**: `javaType == void.class` → `String.class`; `jdbcType == UNDEFINED` → `null`; `typeHandler == UnknownTypeHandler.class` → `null`. Cada `@Case` se mapea a un result map con id `resultMapId + "-" + case.value()`, de tipo `case.type()`, que **extiende** `resultMapId` y contiene los `constructArgs` y `results` del caso. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

### @NamedResultMap

El id es `type.getName() + '.' + namedResultMap.id()` y el tipo `javaType()`. Si la columna del discriminador es el centinela `NULL_TYPE_DISCRIMINATOR`, el discriminador se trata como `null`. Validación: si no hay discriminador y además `constructorArguments` y `propertyMappings` están vacíos, se lanza `BuilderException("If there is no type discriminator, then the NamedResultMap annotation requires at least one constructor argument or property mapping")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

`parse()` comprueba por separado `isAnnotationPresent(NamedResultMap.class)` (una sola anotación directa) e `isAnnotationPresent(NamedResultMaps.class)` (contenedor, que es lo que genera el compilador cuando la anotación se repite). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

## SQL providers

Cuando la anotación de sentencia elegida no es `@Select`/`@Update`/`@Insert`/`@Delete`, `buildSqlSource` devuelve `new ProviderSqlSource(configuration, annotation, type, method)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

### Resolución de la clase provider

`getProviderType` lee por reflexión los atributos `type` y `value` de la anotación: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderSqlSource.java`

| `value` | `type` | Resultado |
|---|---|---|
| `void.class` | `void.class` | `configuration.getDefaultSqlProviderType()` si no es `null`; si lo es, `BuilderException("Please specify either 'value' or 'type' attribute of @<Anotación> at the '<método>'.")` |
| clase A | clase B distinta | `BuilderException("Cannot specify different class on 'value' and 'type' attribute of @<Anotación> at the '<método>'.")` |
| clase A | `void.class` o A | A |
| `void.class` | clase B | B |

### Resolución del método provider

En el constructor de `ProviderSqlSource`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderSqlSource.java`

1. Lee el atributo `method`.
2. Si `method` está vacío **y** la clase provider implementa `ProviderMethodResolver`, crea una instancia con el constructor sin argumentos (`getDeclaredConstructor().newInstance()`) y llama a `resolveMethod(new ProviderContext(mapperType, mapperMethod, configuration.getDatabaseId()))`.
3. Si aún no hay método (el resolver devolvió `null`, o no aplica): el nombre buscado es `method`, o `"provideSql"` si está vacío. Se recorren `providerType.getMethods()` (solo públicos) buscando los de ese nombre cuyo tipo de retorno sea asignable a `CharSequence`. Si hay más de uno: `BuilderException("Error creating SqlSource for SqlProvider. Method '<nombre>' is found multiple in SqlProvider '<clase>'. Sql provider method can not overload.")`.
4. Si no se encontró ninguno: `BuilderException("Error creating SqlSource for SqlProvider. Method '<nombre>' not found in SqlProvider '<clase>'.")`.
5. Cualquier otra excepción durante los pasos 1-3 se envuelve en `BuilderException("Error creating SqlSource for SqlProvider.  Cause: " + e, e)`.

La implementación por defecto de `ProviderMethodResolver.resolveMethod` busca en `getClass().getMethods()` los métodos con el **mismo nombre que el método del mapper** y después filtra los que devuelven `CharSequence` o subtipo: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderMethodResolver.java`

| Situación | Resultado |
|---|---|
| ningún método con ese nombre | `BuilderException("Cannot resolve the provider method because '<m>' not found in SqlProvider '<clase>'.")` |
| exactamente uno devuelve `CharSequence` | ese método |
| ninguno devuelve `CharSequence` | `BuilderException("... '<m>' does not return the CharSequence or its subclass in SqlProvider '<clase>'.")` |
| varios | `BuilderException("... '<m>' is found multiple in SqlProvider '<clase>'.")` |

### ProviderContext

Objeto inmutable con `getMapperType()`, `getMapperMethod()` y `getDatabaseId()`; su constructor es *package-private*. Un método provider puede declarar como mucho **un** parámetro de tipo exactamente `ProviderContext` (comparación con `==`), en cualquier posición; si declara más de uno se lanza `BuilderException("Error creating SqlSource for SqlProvider. ProviderContext found multiple in SqlProvider method (<clase>.<método>). ProviderContext can not define multiple in SqlProvider method argument.")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderContext.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderSqlSource.java`

### Firmas admitidas e invocación

`getBoundSql(parameterObject)` invoca el método provider **en cada ejecución**, y con el SQL devuelto crea un `SqlSource` nuevo mediante `languageDriver.createSqlSource(configuration, sql, parameterType, paramNameResolver)`, donde `parameterType` es `Object.class` si el parámetro es `null` o su clase en otro caso. El `LanguageDriver` es el de `@Lang` del método mapper o el predeterminado. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderSqlSource.java`

Los nombres de los argumentos del método provider los resuelve un `ParamNameResolver` construido sobre el **método provider** (no el del mapper). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderSqlSource.java`

| `parameterObject` | Parámetros del método provider | Argumentos pasados |
|---|---|---|
| es un `Map` | exactamente 1 parámetro "de enlace" (sin contar `ProviderContext`) cuyo tipo es asignable desde la clase del mapa | el mapa entero (más el `ProviderContext` en su posición) |
| es un `Map` | cualquier otro caso | por nombre: `params.get(nombre)` para cada posición, y el `ProviderContext` en su índice |
| no es `Map` | 0 | ninguno |
| no es `Map` | 1 | el `ProviderContext` si el método lo declara; si no, `parameterObject` |
| no es `Map` | 2 | `parameterObject` y `ProviderContext`, cada uno en su posición |
| no es `Map` | 3 o más | `BuilderException("Cannot invoke SqlProvider method '<m>' with specify parameter '<clase>' because SqlProvider method arguments for '<mapperMethod>' is an invalid combination.")` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderSqlSource.java`

Detalles observables: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderSqlSource.java`

- En el caso "no es `Map`, 2 parámetros" no se comprueba que uno de ellos sea `ProviderContext`: si el método no lo declara, `extractProviderMethodArguments(Object)` devuelve un array de un solo elemento y la invocación reflexiva falla, lo que acaba en la `BuilderException` genérica de invocación.
- Si el método provider no es `static`, se crea una **instancia nueva** de la clase provider en cada invocación (`getDeclaredConstructor().newInstance()`); si es `static` se invoca con destino `null`.
- El retorno se convierte con `toString()`; si el método devuelve `null`, el SQL es `null`.
- Cualquier excepción que no sea `BuilderException` se envuelve en `BuilderException("Error invoking SqlProvider method '<m>' with specify parameter '<clase>'.  Cause: <causa raíz>", e)`; la causa raíz se obtiene descendiendo por `getCause()` hasta el final.
- Los dos constructores que reciben `Object provider` están `@Deprecated` (desde 3.5.3) y hacen un cast directo a `Annotation`.

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión de conjunto: dónde encaja la construcción de mappers
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — la vía XML equivalente; `MapperBuilderAssistant` y el XML asociado que carga este builder
- [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) — quién registra la interfaz y consume `@Param`, `@MapKey` y `@Flush` en ejecución
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — los objetos que este builder produce
- [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) — `LanguageDriver` que convierte las cadenas de las anotaciones en `SqlSource`
- [[utilidades-jdbc|Utilidades JDBC (SQL, ScriptRunner, SqlRunner)]] ([Utilidades JDBC (SQL, ScriptRunner, SqlRunner)](../concepts/utilidades-jdbc.md)) — la clase `SQL`, habitual dentro de los métodos provider
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — `useGeneratedKeys`, `defaultResultSetType`, `defaultSqlProviderType`, `lazyLoadingEnabled`
- [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)) — artículo relacionado que remite a este
- [[io-recursos-y-vfs|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)) — artículo relacionado que remite a este
- [[parseo-de-tokens-y-xpath|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: `src/main/java/org/apache/ibatis/builder/annotation/` (MapperAnnotationBuilder, MethodResolver, ProviderContext, ProviderMethodResolver, ProviderSqlSource) y `src/main/java/org/apache/ibatis/annotations/` (AnnotationConstants, Arg, AutomapConstructor, CacheNamespace, CacheNamespaceRef, Case, ConstructorArgs, Delete, DeleteProvider, Flush, Insert, InsertProvider, Lang, Many, MapKey, Mapper, NamedResultMap, NamedResultMaps, One, Options, Param, Property, Result, ResultMap, ResultOrdered, ResultType, Results, Select, SelectKey, SelectProvider, TypeDiscriminator, Update, UpdateProvider)
