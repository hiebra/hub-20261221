---
title: "Configuración de MyBatis (settings y valores por defecto)"
category: reference
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, configuracion, settings, valores-por-defecto, mybatis-config-xml]
aliases: [Configuration, settings de MyBatis, mybatis-config.xml, valores por defecto de MyBatis]
confidence: medium-high
volatility: warm
summary: "Tabla de consulta de todos los settings de la clase Configuration con su valor por defecto, tipo y regla de conversión, más los alias preregistrados, la validación de mybatis-config.xml y el comportamiento de los registros internos (StrictMap, elementos pendientes)."
---

# Configuración de MyBatis (settings y valores por defecto)

> Página de consulta sobre la clase `Configuration` y el modo en que `XMLConfigBuilder` la rellena a partir de `mybatis-config.xml`: qué settings existen, cuál es su valor por defecto, cómo se convierte y valida cada valor, qué alias vienen preregistrados y qué reglas aplican los registros internos. Todos los valores están leídos del código en el commit citado.

Citas de esta página: `Configuration` es `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` y el parser es `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`. Las tablas siguientes salen de esos dos ficheros salvo que se indique otro.

## Settings (`<settings>`)

Los valores por defecto coinciden en los dos sitios donde se declaran: el inicializador del campo en `Configuration` (que es lo que vale cuando la configuración se construye por código, sin XML) y el segundo argumento que usa `settingsElement` cuando la clave no aparece en el XML. Fuente: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` (campos) y `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java` (`settingsElement`).

| Setting | Tipo | Por defecto | Valores / conversión |
|---|---|---|---|
| `autoMappingBehavior` | enum `AutoMappingBehavior` | `PARTIAL` | `NONE`, `PARTIAL`, `FULL` (`valueOf`) |
| `autoMappingUnknownColumnBehavior` | enum `AutoMappingUnknownColumnBehavior` | `NONE` | `NONE` (no hace nada), `WARNING` (log `warn`), `FAILING` (lanza `SqlSessionException`) |
| `cacheEnabled` | boolean | `true` | Si es `true`, `newExecutor` envuelve el executor en `CachingExecutor` |
| `proxyFactory` | alias o clase de `ProxyFactory` | `JavassistProxyFactory` | Se instancia con el constructor sin argumentos; si es `null` el setter vuelve a poner `JavassistProxyFactory`. Alias: `CGLIB`, `JAVASSIST` |
| `lazyLoadingEnabled` | boolean | `false` | |
| `aggressiveLazyLoading` | boolean | `false` | |
| `useColumnLabel` | boolean | `true` | |
| `useGeneratedKeys` | boolean | `false` | |
| `defaultExecutorType` | enum `ExecutorType` | `SIMPLE` | `SIMPLE`, `REUSE`, `BATCH` |
| `defaultStatementTimeout` | Integer | `null` (sin timeout) | `Integer.valueOf` |
| `defaultFetchSize` | Integer | `null` | `Integer.valueOf` |
| `defaultResultSetType` | enum `ResultSetType` | `null` | `DEFAULT` (valor -1), `FORWARD_ONLY`, `SCROLL_INSENSITIVE`, `SCROLL_SENSITIVE`; un valor inválido lanza `BuilderException("Error resolving ResultSetType. Cause: ...")` |
| `mapUnderscoreToCamelCase` | boolean | `false` | |
| `safeRowBoundsEnabled` | boolean | `false` | |
| `safeResultHandlerEnabled` | boolean | `true` | |
| `localCacheScope` | enum `LocalCacheScope` | `SESSION` | `SESSION`, `STATEMENT` |
| `jdbcTypeForNull` | enum `JdbcType` | `OTHER` | `JdbcType.valueOf` |
| `lazyLoadTriggerMethods` | conjunto de nombres | `equals,clone,hashCode,toString` | Se parte por `,` sin recortar espacios (`value.split(",")`) |
| `defaultScriptingLanguage` | alias o clase de `LanguageDriver` | `XMLLanguageDriver` | Si es `null` el setter pone `XMLLanguageDriver`. Alias: `XML`, `RAW` |
| `defaultEnumTypeHandler` | alias o clase de `TypeHandler` | no se cambia | Solo se aplica si no es `null`; delega en `TypeHandlerRegistry.setDefaultEnumTypeHandler` |
| `callSettersOnNulls` | boolean | `false` | |
| `useActualParamName` | boolean | `true` | |
| `returnInstanceForEmptyRow` | boolean | `false` | |
| `logPrefix` | String | `null` | |
| `configurationFactory` | alias o clase | `null` | Clase fábrica de `Configuration` usada al deserializar objetos con propiedades perezosas sin leer |
| `shrinkWhitespacesInSql` | boolean | `false` | |
| `argNameBasedConstructorAutoMapping` | boolean | `false` | |
| `defaultSqlProviderType` | alias o clase | `null` | Tipo aplicado cuando una anotación `@*Provider` omite el tipo |
| `nullableOnForEach` | boolean | `false` | Valor por defecto del atributo `nullable` de `<foreach>` |
| `ignoreParameterMetaData` | boolean | `false` | |
| `logImpl` | alias o clase de `Log` | `null` | Se aplica antes que el resto (ver abajo). Alias: `SLF4J`, `COMMONS_LOGGING`, `LOG4J`, `LOG4J2`, `JDK_LOGGING`, `STDOUT_LOGGING`, `NO_LOGGING` |
| `vfsImpl` | lista de clases separadas por `,` | `null` | Se aplica antes que el resto; cada nombre no vacío se carga con `Resources.classForName` (no pasa por alias) y se añade con `VFS.addImplClass` |

Detalles de conversión y validación:

- **Claves desconocidas.** `settingsAsProperties` comprueba cada clave con `MetaClass.hasSetter` sobre `Configuration.class`; si no hay setter lanza `BuilderException("The setting <clave> is not known.  Make sure you spelled it correctly (case sensitive).")`. La comprobación es "existe un setter", no "está en la tabla": una clave que tenga setter en `Configuration` pero que `settingsElement` no lea pasa la validación y se ignora. Es el caso de `multipleResultSetsEnabled`, cuyo setter está `@Deprecated` y es un no-op, y cuyo getter devuelve siempre `true`.
- **Booleanos.** `booleanValueOf` usa `Boolean.valueOf`: cualquier texto distinto de `true` (sin distinguir mayúsculas) vale `false`, sin error. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/BaseBuilder.java`
- **Enteros y enums.** `Integer.valueOf` y `Enum.valueOf` lanzan excepción con valores inválidos; `parseConfiguration` la envuelve en `BuilderException("Error parsing SQL Mapper Configuration. Cause: ...")`.
- **Alias.** `resolveClass` pasa por `TypeAliasRegistry.resolveAlias`; si falla lanza `BuilderException("Error resolving class. Cause: ...")`. `createInstance` usa el constructor sin argumentos y lanza `BuilderException("Error creating instance. Cause: ...")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/BaseBuilder.java`
- **`logImpl` y `vfsImpl`** tienen efecto global al fijarse: `setLogImpl` llama a `LogFactory.useCustomLogging` y `setVfsImpl` a `VFS.addImplClass`; ambos ignoran un valor `null`.

## Otros valores por defecto de `Configuration`

Fuente: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`.

| Campo | Valor inicial |
|---|---|
| `variables` | `new Properties()` vacío |
| `reflectorFactory` | `DefaultReflectorFactory` |
| `objectFactory` | `DefaultObjectFactory` |
| `objectWrapperFactory` | `DefaultObjectWrapperFactory` |
| `environment`, `databaseId` | `null` |
| Lenguaje por defecto | `XMLLanguageDriver`; además se registra `RawLanguageDriver` |

## Alias preregistrados por `Configuration`

El constructor sin argumentos registra estos alias (los alias de tipos Java comunes los registra `TypeAliasRegistry`; ver [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md))). Fuente: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`.

| Grupo | Alias → clase |
|---|---|
| Transacciones | `JDBC` → `JdbcTransactionFactory`, `MANAGED` → `ManagedTransactionFactory` |
| DataSources | `JNDI` → `JndiDataSourceFactory`, `POOLED` → `PooledDataSourceFactory`, `UNPOOLED` → `UnpooledDataSourceFactory` |
| Caché | `PERPETUAL` → `PerpetualCache`, `FIFO` → `FifoCache`, `LRU` → `LruCache`, `SOFT` → `SoftCache`, `WEAK` → `WeakCache` |
| databaseIdProvider | `DB_VENDOR` → `VendorDatabaseIdProvider` |
| Lenguajes | `XML` → `XMLLanguageDriver`, `RAW` → `RawLanguageDriver` |
| Logging | `SLF4J` → `Slf4jImpl`, `COMMONS_LOGGING` → `JakartaCommonsLoggingImpl`, `LOG4J` → `Log4jImpl`, `LOG4J2` → `Log4j2Impl`, `JDK_LOGGING` → `Jdk14LoggingImpl`, `STDOUT_LOGGING` → `StdOutImpl`, `NO_LOGGING` → `NoLoggingImpl` |
| Proxies | `CGLIB` → `CglibProxyFactory`, `JAVASSIST` → `JavassistProxyFactory` |

## Estructura y orden de `mybatis-config.xml`

El DTD fija este orden de hijos de `<configuration>`, todos opcionales: `properties`, `settings`, `typeAliases`, `typeHandlers`, `objectFactory`, `objectWrapperFactory`, `reflectorFactory`, `plugins`, `environments`, `databaseIdProvider`, `mappers`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-3-config.dtd`

El orden en que `parseConfiguration` los procesa es distinto del orden del documento. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

1. `properties`
2. lectura y validación de `settings` (sin aplicarlos)
3. `vfsImpl`
4. `logImpl`
5. `typeAliases`
6. `plugins`
7. `objectFactory`
8. `objectWrapperFactory`
9. `reflectorFactory`
10. aplicación del resto de `settings` (`settingsElement`)
11. `environments`
12. `databaseIdProvider`
13. `typeHandlers`
14. `mappers`

Cualquier excepción en estos pasos se relanza como `BuilderException("Error parsing SQL Mapper Configuration. Cause: ...")`. Un `XMLConfigBuilder` solo se puede usar una vez: la segunda llamada a `parse()` lanza `BuilderException("Each XMLConfigBuilder can only be used once.")`.

Atributos obligatorios según el DTD (`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-3-config.dtd`):

| Elemento | Atributos | Hijos |
|---|---|---|
| `properties` | `resource`, `url` (opcionales) | `property*` |
| `property`, `setting` | `name`, `value` (obligatorios) | vacío |
| `settings` | — | `setting+` |
| `typeAliases` | — | `typeAlias*`, luego `package*` |
| `typeAlias` | `type` obligatorio, `alias` opcional | vacío |
| `typeHandlers` | — | `typeHandler*`, luego `package*` |
| `typeHandler` | `handler` obligatorio; `javaType`, `jdbcType` opcionales | vacío |
| `objectFactory` | `type` obligatorio | `property*` |
| `objectWrapperFactory`, `reflectorFactory` | `type` obligatorio | vacío |
| `plugins` | — | `plugin+` |
| `plugin` | `interceptor` obligatorio | `property*` |
| `environments` | `default` obligatorio | `environment+` |
| `environment` | `id` obligatorio | `transactionManager`, `dataSource` (ambos obligatorios, en ese orden) |
| `transactionManager`, `dataSource`, `databaseIdProvider` | `type` obligatorio | `property*` |
| `mappers` | — | `mapper*`, luego `package*` |
| `mapper` | `resource`, `url`, `class` (opcionales) | vacío |
| `package` | `name` obligatorio | vacío |

### Reglas por elemento

Fuente de toda esta sección: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`.

- **`properties`.** Precedencia, de menor a mayor: hijos `<property>`, después el fichero indicado por `resource` o `url`, después las `Properties` pasadas por código al builder. Indicar `resource` y `url` a la vez lanza `BuilderException("The properties element cannot specify both a URL and a resource based property file reference.  Please specify one or the other.")`. El resultado se fija tanto en el parser (para sustituir `${...}`) como en `configuration.variables`. La sustitución de variables se describe en [[parseo-de-tokens-y-xpath|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md)).
- **`typeAliases`.** `<package name>` registra todas las clases del paquete; `<typeAlias>` sin `alias` registra la clase con su alias derivado, con `alias` usa ese nombre. Si la clase no existe: `BuilderException("Error registering typeAlias for '<alias>'. Cause: ...")`.
- **`plugins`.** Cada interceptor se instancia con el constructor sin argumentos, recibe sus propiedades con `setProperties` y se añade con `configuration.addInterceptor`. Ver [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)).
- **`objectFactory`.** Se instancia y recibe `setProperties`; `objectWrapperFactory` y `reflectorFactory` solo se instancian (no admiten propiedades).
- **`environments`.** El entorno elegido es el pasado por código al builder o, si es `null`, el atributo `default`. Solo se construye el `<environment>` cuyo `id` coincide (el bucle se corta en la primera coincidencia). Errores: `"No environment specified."` si no hay entorno elegido, `"Environment requires an id attribute."` si un `<environment>` no tiene `id`, `"Environment declaration requires a TransactionFactory."` y `"Environment declaration requires a DataSourceFactory."` si faltan los hijos. Si ningún `id` coincide no hay error: `configuration.environment` queda sin fijar. Ver [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)) y [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)).
- **`databaseIdProvider`.** El tipo `VENDOR` se reescribe a `DB_VENDOR` por compatibilidad. El `databaseId` solo se calcula y se fija si ya hay un `environment` configurado.
- **`typeHandlers`.** `<package name>` registra el paquete. `<typeHandler>`: con `javaType` y sin `jdbcType` registra (javaType, handler); con ambos registra (javaType, jdbcType, handler); sin `javaType` registra solo la clase del handler (el `jdbcType` del XML se ignora en ese caso).
- **`mappers`.** `<package name>` llama a `configuration.addMappers`. Un `<mapper>` debe tener exactamente uno de `resource`, `url` o `class`; cualquier otra combinación (ninguno o más de uno) lanza `BuilderException("A mapper element may only specify a url, resource or class, but not more than one.")`. `resource` y `url` se parsean con `XMLMapperBuilder`; `class` se registra con `configuration.addMapper`. Ver [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)).

## Registros internos de `Configuration`

Fuente: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`.

### `StrictMap`

`mappedStatements`, `caches`, `resultMaps`, `parameterMaps`, `keyGenerators` y `sqlFragments` son `StrictMap`, una subclase de `ConcurrentHashMap<String, V>` con estas reglas:

- `put` con una clave ya presente lanza `IllegalArgumentException("<nombre> already contains key <clave>")`. En `mappedStatements` el mensaje añade `". please check <recurso guardado> and <recurso nuevo>"`.
- Si la clave contiene un punto, también se guarda bajo su nombre corto (lo que sigue al último `.`). Si el nombre corto ya existía, se sustituye por un marcador de ambigüedad.
- `get` de una clave ausente lanza `IllegalArgumentException("<nombre> does not contain value for <clave>")`; `get` de un nombre corto ambiguo lanza `IllegalArgumentException("<clave> is ambiguous in <nombre> (try using the full name including the namespace, or rename one of the entries)")`.
- `containsKey(null)` devuelve `false`.

Los nombres usados en los mensajes son `Mapped Statements collection`, `Caches collection`, `Result Maps collection`, `Parameter Maps collection`, `Key Generators collection` y `XML fragments parsed from previous mappers`.

### Elementos pendientes

`Configuration` guarda cuatro colas de elementos que no se pudieron resolver al parsear (`incompleteStatements`, `incompleteCacheRefs`, `incompleteResultMaps`, `incompleteMethods`), cada una protegida por su propio `ReentrantLock`. `buildAllStatements()` las reintenta en este orden: result maps, cache refs, statements, métodos, todas con `reportUnresolved = true`. Lo invocan `getMappedStatementNames`, `getMappedStatements`, y `getMappedStatement(id)` / `hasStatement(name)` cuando se llaman con validación (que es el valor por defecto de las sobrecargas de un argumento).

- `parsePendingResultMaps` repite pasadas mientras alguna resolución tenga éxito; al terminar, si quedan pendientes y `reportUnresolved` es `true`, relanza la última `IncompleteElementException`.
- `parsePendingCacheRefs` elimina un elemento cuando `resolveCacheRef()` no devuelve `null`; `parsePendingStatements` y `parsePendingMethods` eliminan cada elemento tras resolverlo. En los tres, una `IncompleteElementException` corta el recorrido y solo se propaga si `reportUnresolved` es `true`.

### Result maps con discriminador

`addResultMap` hace dos comprobaciones tras registrar: si el nuevo result map tiene discriminador y no tiene result maps anidados, pero alguno de los result maps a los que apunta su discriminador sí los tiene, se le fuerza `forceNestedResultMaps()`; y a la inversa, si el nuevo tiene anidados, se fuerza en todos los result maps ya registrados cuyo discriminador apunte a él. Ver [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)).

### Fábricas de objetos de ejecución

- `newExecutor(transaction, executorType)`: si `executorType` es `null` usa `defaultExecutorType`; crea `BatchExecutor` para `BATCH`, `ReuseExecutor` para `REUSE` y `SimpleExecutor` en cualquier otro caso; si `cacheEnabled` lo envuelve en `CachingExecutor`; por último aplica `interceptorChain.pluginAll`.
- `newStatementHandler` crea siempre un `RoutingStatementHandler`; `newResultSetHandler` un `DefaultResultSetHandler`; `newParameterHandler` delega en el `LanguageDriver` del statement. Los tres resultados pasan por `interceptorChain.pluginAll`.
- `getLanguageDriver(langClass)`: con `null` devuelve el driver por defecto; si no, registra la clase y devuelve su instancia.
- `extractNamespace(statementId)` devuelve lo anterior al último `.`, o `null` si no hay punto en una posición mayor que 0.

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — dónde encaja `Configuration` en el flujo general
- [[mybatis-mapa-de-paquetes-y-clases|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)) — localización de las clases mencionadas
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — parseo de mappers y statements
- [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) — uso de la configuración al abrir sesiones
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — efecto de `defaultExecutorType`, `cacheEnabled` y `localCacheScope`
- [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) — alias de tipos Java y `jdbcTypeForNull`
- [[logging|Logging]] ([Logging](../concepts/logging.md)) — efecto de `logImpl` y `logPrefix`
- [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) — artículo del subsistema que remite a esta página
- [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)) — artículo del subsistema que remite a esta página
- [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)) — artículo del subsistema que remite a esta página
- [[io-recursos-y-vfs|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)) — artículo del subsistema que remite a esta página
- [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) — artículo del subsistema que remite a esta página
- [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) — artículo del subsistema que remite a esta página
- [[parseo-de-tokens-y-xpath|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md)) — artículo del subsistema que remite a esta página
- [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)) — artículo del subsistema que remite a esta página
- [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) — artículo del subsistema que remite a esta página
- [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) — artículo del subsistema que remite a esta página
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — artículo del subsistema que remite a esta página
- [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)) — artículo del subsistema que remite a esta página

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: `session/Configuration.java`, `builder/xml/XMLConfigBuilder.java`, `builder/BaseBuilder.java`, `builder/xml/mybatis-3-config.dtd`, y los enums `AutoMappingBehavior`, `AutoMappingUnknownColumnBehavior`, `ExecutorType`, `LocalCacheScope`, `ResultSetType`
