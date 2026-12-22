---
title: "Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, builder, xml, configuracion, mappers-xml]
aliases: [XMLConfigBuilder, XMLMapperBuilder, XMLStatementBuilder, XMLIncludeTransformer, MapperBuilderAssistant, BaseBuilder, ParameterExpression, ParameterMappingTokenHandler, IncompleteElementException, mybatis-config.xml]
confidence: medium-high
volatility: warm
summary: "Cómo los builders del paquete builder y builder/xml convierten mybatis-config.xml y los mappers XML en objetos de Configuration: orden de parseo, resolución de mappers, namespaces, cache, resultMap, include, statements, databaseId y reintento de elementos incompletos. Incluye la sintaxis de #{...} (ParameterExpression) y los valores por defecto que aplica MapperBuilderAssistant."
---

# Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)

> El paquete `org.apache.ibatis.builder` (ficheros raíz) y `builder/xml` contienen los builders que leen `mybatis-config.xml` y los ficheros de mapper XML y los vuelcan en un objeto `Configuration`: alias, plugins, entorno, cachés, `ResultMap`, fragmentos `<sql>` y `MappedStatement`. Aquí se documenta el orden exacto de los pasos, las validaciones, los valores por defecto y el mecanismo de reintento de elementos que referencian algo aún no cargado.

## Piezas

| Clase | Papel | Cita |
|---|---|---|
| `BaseBuilder` | Base abstracta: guarda `configuration`, `typeAliasRegistry` y `typeHandlerRegistry`; conversores (`booleanValueOf`, `integerValueOf`, `stringSetValueOf`) y resolutores (`resolveClass`, `resolveJdbcType`, `resolveResultSetType`, `resolveParameterMode`, `resolveTypeHandler`, `createInstance`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/BaseBuilder.java` |
| `XMLConfigBuilder` | Parsea `/configuration` y devuelve la `Configuration` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java` |
| `XMLMapperBuilder` | Parsea `/mapper` de un fichero de mapper | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java` |
| `XMLStatementBuilder` | Parsea un `<select|insert|update|delete>` (y sus `<selectKey>`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java` |
| `XMLIncludeTransformer` | Sustituye `<include>` por el contenido del fragmento `<sql>` en el DOM | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLIncludeTransformer.java` |
| `XMLMapperEntityResolver` | Resuelve los DTD desde el classpath (sin red) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperEntityResolver.java` |
| `MapperBuilderAssistant` | Estado por mapper (namespace, caché actual) y fábrica de `ParameterMap`, `ResultMap`, `ResultMapping`, `Discriminator`, `MappedStatement` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java` |
| `CacheRefResolver`, `ResultMapResolver` | Objetos reintentables: encapsulan los argumentos de `useCacheRef` y `addResultMap` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/CacheRefResolver.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ResultMapResolver.java` |
| `ResultMappingConstructorResolver` | Elige el constructor que corresponde a los `<arg>`/`<idArg>` y ordena/tipa los mappings | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ResultMappingConstructorResolver.java` |
| `ParameterExpression`, `ParameterMappingTokenHandler` | Parseo del contenido de `#{...}` y creación del `ParameterMapping` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterExpression.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterMappingTokenHandler.java` |
| `SqlSourceBuilder`, `StaticSqlSource` | Crean el `SqlSource` final con SQL ya sin `#{}` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/SqlSourceBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/StaticSqlSource.java` |
| `BuilderException`, `IncompleteElementException` | Excepciones del paquete; la segunda extiende la primera y señala "referencia aún no disponible" | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/BuilderException.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/IncompleteElementException.java` |
| `InitializingObject` | Interfaz con `initialize()`; la invoca `CacheBuilder` tras fijar las propiedades de una caché | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/InitializingObject.java` |

El paquete `builder/annotation` se trata en [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)).

## XMLConfigBuilder: parseo de mybatis-config.xml

### Construcción

Todos los constructores públicos (con `Reader` o `InputStream`, más `environment` y `Properties` opcionales, y opcionalmente una subclase de `Configuration`) acaban en uno privado que: instancia la configuración con el constructor sin argumentos de `configClass` (si falla: `BuilderException("Failed to create a new Configuration instance.")`), fija `ErrorContext.instance().resource("SQL Mapper Configuration")`, llama a `configuration.setVariables(props)` y guarda el `environment` pedido. El `XPathParser` se crea con validación activada (`true`), las `props` y un `XMLMapperEntityResolver`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

`parse()` solo puede invocarse una vez: la segunda llamada lanza `BuilderException("Each XMLConfigBuilder can only be used once.")`. Evalúa el nodo `/configuration` y devuelve la `Configuration`. Cualquier excepción durante el parseo se envuelve en `BuilderException("Error parsing SQL Mapper Configuration. Cause: " + e, e)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

### Orden exacto de parseo

`parseConfiguration` procesa los elementos en este orden, que NO coincide con el orden que impone el DTD para escribirlos (`properties?, settings?, typeAliases?, typeHandlers?, objectFactory?, objectWrapperFactory?, reflectorFactory?, plugins?, environments?, databaseIdProvider?, mappers?`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-3-config.dtd`

| # | Paso | Qué hace |
|---|---|---|
| 1 | `propertiesElement(properties)` | Carga variables (ver abajo) |
| 2 | `settingsAsProperties(settings)` | Lee y valida los nombres de los settings; todavía no los aplica |
| 3 | `loadCustomVfsImpl(settings)` | Setting `vfsImpl`: lista separada por comas; cada nombre no vacío se carga con `Resources.classForName` y se pasa a `configuration.setVfsImpl` |
| 4 | `loadCustomLogImpl(settings)` | Setting `logImpl`: `resolveClass` (alias o FQCN) y `configuration.setLogImpl` (se llama aunque sea `null`) |
| 5 | `typeAliasesElement(typeAliases)` | Registro de alias |
| 6 | `pluginsElement(plugins)` | Instancia interceptores |
| 7 | `objectFactoryElement(objectFactory)` | |
| 8 | `objectWrapperFactoryElement(objectWrapperFactory)` | |
| 9 | `reflectorFactoryElement(reflectorFactory)` | |
| 10 | `settingsElement(settings)` | Aplica todos los settings a la `Configuration` |
| 11 | `environmentsElement(environments)` | Comentario del código: se lee después de objectFactory y objectWrapperFactory (issue #631) |
| 12 | `databaseIdProviderElement(databaseIdProvider)` | Calcula el `databaseId` |
| 13 | `typeHandlersElement(typeHandlers)` | |
| 14 | `mappersElement(mappers)` | Carga los mappers |

### properties

Si no hay elemento, no hace nada. Si hay: parte de los hijos `<property>` (`getChildrenAsProperties`); si se indican a la vez `resource` y `url` lanza `BuilderException("The properties element cannot specify both a URL and a resource based property file reference.  Please specify one or the other.")`; después hace `putAll` del fichero (`Resources.getResourceAsProperties(resource)` o `Resources.getUrlAsProperties(url)`) y por último `putAll` de las variables ya presentes en la configuración (las `Properties` pasadas al constructor). Precedencia resultante, de menor a mayor: hijos `<property>` < fichero `resource`/`url` < propiedades pasadas por programa. El resultado se asigna tanto al `XPathParser` (`parser.setVariables`) como a `configuration.setVariables`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

### settings: validación y aplicación

- Validación de nombres (`settingsAsProperties`): para cada clave se comprueba `MetaClass.forClass(Configuration.class, localReflectorFactory).hasSetter(clave)`; si no existe setter se lanza `BuilderException("The setting <clave> is not known.  Make sure you spelled it correctly (case sensitive).")`. La comprobación se hace siempre contra `Configuration.class` (no contra la subclase `configClass` que se haya pasado) y con un `DefaultReflectorFactory` local del builder. Sin elemento `<settings>` se devuelve un `Properties` vacío. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`
- Aplicación (`settingsElement`): cada setting se lee con `props.getProperty(nombre)` y se convierte con los helpers de `BaseBuilder`; el valor por defecto se aplica aquí cuando la propiedad falta. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`
- Conversores: `booleanValueOf` usa `Boolean.valueOf` (cualquier texto distinto de "true", sin distinguir mayúsculas, da `false` sin error); `integerValueOf` usa `Integer.valueOf`; `stringSetValueOf` hace `split(",")` sin recortar espacios; los enums se convierten con `valueOf` directo (`AutoMappingBehavior`, `AutoMappingUnknownColumnBehavior`, `ExecutorType`, `LocalCacheScope`, `JdbcType`) y `defaultResultSetType` con `resolveResultSetType`, que envuelve el fallo en `BuilderException("Error resolving ResultSetType. Cause: ...")`. Los settings de tipo clase (`defaultScriptingLanguage`, `defaultEnumTypeHandler`, `configurationFactory`, `defaultSqlProviderType`) pasan por `resolveClass` (alias o nombre completo; fallo: `BuilderException("Error resolving class. Cause: ...")`) y `proxyFactory` por `createInstance` (constructor sin argumentos; fallo: `BuilderException("Error creating instance. Cause: ...")`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/BaseBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

La tabla completa de settings y sus valores por defecto está en [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)).

### typeAliases, plugins, factorías y typeHandlers

| Elemento | Comportamiento | 
|---|---|
| `<typeAliases>` | Hijo `<package name>`: `typeAliasRegistry.registerAliases(paquete)`. Otro hijo: carga `type` con `Resources.classForName`; con `alias` → `registerAlias(alias, clase)`, sin él → `registerAlias(clase)`. `ClassNotFoundException` → `BuilderException("Error registering typeAlias for '<alias>'. Cause: ...")` |
| `<plugins>` | Por cada hijo: `resolveClass(interceptor)`, instancia con el constructor sin argumentos, `setProperties(hijos <property>)` y `configuration.addInterceptor` |
| `<objectFactory type>` | Instancia, `setProperties(hijos)`, `configuration.setObjectFactory` |
| `<objectWrapperFactory type>` | Instancia y `configuration.setObjectWrapperFactory` (no recibe propiedades) |
| `<reflectorFactory type>` | Instancia y `configuration.setReflectorFactory` (no recibe propiedades) |
| `<typeHandlers>` | Hijo `<package name>`: `typeHandlerRegistry.register(paquete)`. Otro hijo: resuelve `javaType`, `jdbcType` y `handler`; con `javaType` y sin `jdbcType` → `register(javaType, handler)`; con ambos → `register(javaType, jdbcType, handler)`; sin `javaType` → `register(handler)` (el `jdbcType` del XML se ignora en ese caso) |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

Ver [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)) y [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)).

### environments y databaseIdProvider

- El entorno elegido es el pasado al constructor; si es `null` se toma el atributo `default` de `<environments>`. Se recorren los `<environment>` en orden y se compara su `id`: si el entorno elegido es `null` → `BuilderException("No environment specified.")`; si un `<environment>` no tiene `id` → `BuilderException("Environment requires an id attribute.")`. En la primera coincidencia se construyen `TransactionFactory` y `DataSourceFactory` (`resolveClass(type)`, constructor sin argumentos, `setProperties(hijos)`), se obtiene el `DataSource` con `dsFactory.getDataSource()`, se crea el `Environment` y se hace `break`. Si ningún `id` coincide no se lanza nada: la configuración queda sin entorno. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`
- Falta `<transactionManager>` → `BuilderException("Environment declaration requires a TransactionFactory.")`; falta `<dataSource>` → `BuilderException("Environment declaration requires a DataSourceFactory.")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`
- `<databaseIdProvider type>`: el tipo `"VENDOR"` se reescribe a `"DB_VENDOR"` ("awful patch to keep backward compatibility"), se instancia, recibe los hijos como `Properties` y, solo si la configuración ya tiene `Environment`, se llama a `getDatabaseId(environment.getDataSource())` y se guarda con `configuration.setDatabaseId`. El alias `DB_VENDOR` apunta a `VendorDatabaseIdProvider`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

### mappers: resource / url / class / package

Los hijos de `<mappers>` se procesan en orden de documento. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

| Hijo | Acción |
|---|---|
| `<package name>` | `configuration.addMappers(paquete)` |
| `<mapper resource>` (solo `resource`) | `ErrorContext.instance().resource(resource)`; abre `Resources.getResourceAsStream(resource)` y ejecuta `new XMLMapperBuilder(inputStream, configuration, resource, configuration.getSqlFragments()).parse()` |
| `<mapper url>` (solo `url`) | Igual, con `Resources.getUrlAsStream(url)` y la URL como nombre de recurso |
| `<mapper class>` (solo `class`) | `Resources.classForName(class)` y `configuration.addMapper(interfaz)` |
| Cualquier otra combinación (dos o tres atributos, o ninguno) | `BuilderException("A mapper element may only specify a url, resource or class, but not more than one.")` |

## XMLMapperEntityResolver y DTD

`resolveEntity` pasa el `systemId` a minúsculas (`Locale.ENGLISH`) y, si contiene `mybatis-3-config.dtd` o `ibatis-3-config.dtd`, devuelve el recurso de classpath `org/apache/ibatis/builder/xml/mybatis-3-config.dtd`; si contiene `mybatis-3-mapper.dtd` o `ibatis-3-mapper.dtd`, devuelve `org/apache/ibatis/builder/xml/mybatis-3-mapper.dtd`. En otro caso (o con `systemId` nulo) devuelve `null`. Una `IOException` al abrir el recurso se ignora (devuelve `null`); cualquier otra excepción se relanza como `SAXException(e.toString())`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperEntityResolver.java`

El DTD de mapper define la raíz como `(cache-ref | cache | resultMap* | parameterMap* | sql* | insert* | update* | delete* | select*)+` con `namespace` `#IMPLIED` (el DTD no lo exige; el builder sí). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-3-mapper.dtd`

## XMLMapperBuilder: parseo de un mapper

### parse()

1. Si `configuration.isResourceLoaded(resource)` es falso: `configurationElement(/mapper)`, `configuration.addLoadedResource(resource)` y `bindMapperForNamespace()`.
2. Siempre (aunque el recurso ya estuviera cargado): `configuration.parsePendingResultMaps(false)`, `parsePendingCacheRefs(false)`, `parsePendingStatements(false)`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`

`bindMapperForNamespace`: intenta `Resources.classForName(namespace)`; si la clase no existe se ignora ("bound type is not required"). Si existe y `configuration.hasMapper(tipo)` es falso, registra el recurso `"namespace:" + namespace` como cargado (para que la carga desde la interfaz no vuelva a leer el XML) y llama a `configuration.addMapper(tipo)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`

### Orden dentro de `<mapper>` y namespace

`configurationElement` ejecuta, en este orden: validación del `namespace`, `cache-ref`, `cache`, `/mapper/parameterMap`, `/mapper/resultMap`, `/mapper/sql` y por último `select|insert|update|delete`. Cualquier excepción se envuelve en `BuilderException("Error parsing Mapper XML. The XML location is '<resource>'. Cause: " + e, e)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`

Reglas de namespace:

- Atributo `namespace` nulo o vacío → `BuilderException("Mapper's namespace cannot be empty")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`
- `setCurrentNamespace(null)` → `BuilderException("The mapper element requires a namespace attribute to be specified.")`; si el assistant ya tenía un namespace distinto (constructores de `XMLMapperBuilder` que reciben `namespace` o `mapperClass`, que fijan `mapperClass.getName()`) → `BuilderException("Wrong namespace. Expected '<esperado>' but found '<encontrado>'.")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`
- `applyCurrentNamespace(base, isReference)`: `null` → `null`. Si es referencia (`true`) y `base` contiene un punto se devuelve tal cual. Si es definición (`false`): si empieza por `namespace + "."` se devuelve tal cual; si contiene un punto → `BuilderException("Dots are not allowed in element names, please remove it from <base>")`. En el resto de casos devuelve `namespace + "." + base`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java`

### cache-ref y cache

- `<cache-ref namespace>`: registra `configuration.addCacheRef(namespaceActual, namespaceReferido)` y crea un `CacheRefResolver`; `resolveCacheRef()` delega en `assistant.useCacheRef`. Si lanza `IncompleteElementException`, el resolver se guarda con `configuration.addIncompleteCacheRef`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`
- `useCacheRef(namespace)`: `null` → `BuilderException("cache-ref element requires a namespace attribute.")`. Pone `unresolvedCacheRef = true`, pide `configuration.getCache(namespace)`; si es `null` o el mapa lanza `IllegalArgumentException` → `IncompleteElementException("No cache for namespace '<ns>' could be found.")`. Si la encuentra, pasa a ser `currentCache` y `unresolvedCacheRef` vuelve a `false`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java`
- `<cache>`: valores por defecto de atributos `type="PERPETUAL"`, `eviction="LRU"` (ambos resueltos como alias), `flushInterval` y `size` sin valor (`null`), `readOnly=false` (se pasa `readWrite = !readOnly`), `blocking=false`; los hijos `<property>` se pasan como `Properties`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`
- `useNewCache`: construye con `CacheBuilder(currentNamespace)` usando `PerpetualCache` y `LruCache` si las clases llegan nulas, la registra con `configuration.addCache` y la deja como `currentCache`. Como `cache` se procesa después de `cache-ref`, si un mapper declara ambos la caché nueva sustituye a la referida como `currentCache`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`

Ver [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)).

### parameterMap

Por cada `<parameterMap id type>` se leen de cada `<parameter>` los atributos `property`, `javaType`, `jdbcType`, `resultMap`, `mode`, `typeHandler` y `numericScale`, y se llama a `buildParameterMapping` y luego `addParameterMap`. Detalle incoherente: el DTD declara el atributo como `scale`, no `numericScale`, que es el que lee el código. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-3-mapper.dtd`

`buildParameterMapping` aplica el namespace a `resultMap` (como referencia) y deduce el tipo Java si no se indicó: `jdbcType == CURSOR` → `java.sql.ResultSet`; tipo del parameterMap asignable a `Map` → `Object`; si no, el tipo del getter de `property` (vía `MetaClass`); si sigue nulo → `Object`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java`

### resultMap

`resultMapElement` (se usa tanto para `<resultMap>` como, recursivamente, para `<association>`, `<collection>` y `<case>` anidados): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`

- Tipo: primer atributo presente de `type` → `ofType` → `resultType` → `javaType`. Si no se resuelve, `inheritEnclosingType`: para `association` sin `resultMap`, el tipo del setter de `property` en el tipo contenedor; para `case` sin `resultMap`, el propio tipo contenedor; en otro caso `null`.
- `id`: el atributo `id` o, si falta, `getValueBasedIdentifier()` del nodo. También lee `extends` y `autoMapping` (`Boolean`, puede ser `null`).
- Hijos: `constructor` → `processConstructorElement`; `discriminator` → `processDiscriminatorElement`; cualquier otro → `buildResultMappingFromContext`, con flag `ResultFlag.ID` si el elemento se llama `id`.
- Constructor: cada hijo recibe `ResultFlag.CONSTRUCTOR` (y además `ID` si es `idArg`); en estos elementos la propiedad se lee del atributo `name` en vez de `property`. Los mappings pasan por `ResultMappingConstructorResolver.resolveWithConstructor()`.
- Atributos que lee `buildResultMappingFromContext`: `property`/`name`, `column`, `javaType`, `jdbcType`, `select`, `resultMap`, `notNullColumn`, `columnPrefix`, `typeHandler`, `resultSet`, `foreignColumn`, `fetchType`. `lazy` es `true` si `fetchType` vale `"lazy"`; si falta el atributo el valor por defecto es `"lazy"` cuando `configuration.isLazyLoadingEnabled()` y `"eager"` si no.
- Result maps anidados: si falta el atributo `resultMap` y el elemento es `association`, `collection` o `case` y no tiene `select`, se construye un `ResultMap` anidado con el propio nodo y se usa su id. Antes se valida (`validateCollection`): una `collection` sin `resultMap` ni `javaType` cuya `property` no tenga setter en el tipo contenedor lanza `BuilderException("Ambiguous collection type for property '<p>'. You must specify 'javaType' or 'resultMap'.")`.
- Discriminador: lee `column`, `javaType`, `jdbcType`, `typeHandler`; por cada `<case>` asocia `value` con su `resultMap` o con un result map anidado creado al vuelo, al que se le pasan como mappings iniciales los `resultMappings` acumulados hasta ese momento en el padre.
- Al final se crea un `ResultMapResolver` y se llama a `resolve()`. Si lanza `IncompleteElementException`, el resolver se añade con `configuration.addIncompleteResultMap` y la excepción se relanza; el bucle de nivel superior (`resultMapElements`) la ignora ("it will be retried").

`addResultMap` en el assistant: aplica namespace a `id` (definición) y a `extends` (referencia). Con `extends`: si `configuration.hasResultMap(extend)` es falso → `IncompleteElementException("Could not find a parent resultMap with id '<extend>'")`; si existe, copia los mappings del padre, elimina los que el hijo redefine (`removeAll`, que usa la igualdad por `property` de `ResultMapping`), y si el hijo declara algún mapping con flag `CONSTRUCTOR` descarta todos los mappings de constructor del padre; los restantes se añaden al final de los del hijo. Después construye el `ResultMap` con el discriminador y lo registra. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java`

`buildResultMapping` en el assistant: el tipo Java es `javaType` si se indicó; si no, el tipo del setter de `property` en el tipo resultado (si falla la resolución o no hay `property`, `Object`). Las columnas compuestas (`composites`) solo se parsean cuando hay `select` o `foreignColumn` no vacíos: si `column` contiene `=` o `,` se parte con la expresión regular `[{},= ]+` y se toman pares propiedad/columna. `notNullColumn` se parte con `[{}, ]+` si contiene coma. `select` y `resultMap` reciben el namespace como referencias. La sobrecarga antigua sin `resultSet`/`foreignColumn`/`lazy` usa `lazy = configuration.isLazyLoadingEnabled()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java`

`buildDiscriminator` crea un `ResultMapping` sin propiedad para la columna discriminadora (lazy `false`) y aplica el namespace a cada id de result map de los `case`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java`

#### Resolución del constructor

`ResultMappingConstructorResolver.resolveWithConstructor()`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ResultMappingConstructorResolver.java`

1. Sin mappings de constructor → los devuelve tal cual.
2. Candidatos: constructores declarados no sintéticos de `resultType` con el mismo número de parámetros que mappings. Si no hay ninguno → devuelve los mappings originales.
3. Los nombres de argumento de cada constructor salen de `@Param`; si no hay y `configuration.isUseActualParamName()` es `true`, del nombre real del parámetro; en último caso `"arg" + índice`.
4. Si solo algunos mappings tienen nombre (o hay nombres duplicados) → `BuilderException("Error in result map '<id>'. We do not support partially specifying a property name nor duplicates. Either specify all property names, or none.")`.
5. Si todos tienen nombre, se descartan los candidatos cuyos nombres de argumento no estén todos entre los nombres mapeados.
6. Filtro por tipo: un candidato se descarta si un mapping no encuentra su argumento (por nombre si todos tienen nombre, por posición si no) o si el mapping trae un `javaType` distinto de `null`/`Object` que no es igual al tipo del argumento. Si pasan el filtro dos candidatos, el resultado es "ninguno" (ambigüedad).
7. Sin constructor seleccionado: si todos los mappings tenían nombre → `BuilderException("Error in result map '<id>'. Failed to find a constructor in '<tipo>' with arg names [...]. Note that 'javaType' is required when there is ambiguous constructors or there is no writable property with the same name ('name' is optional, BTW). There is more info in the debug log.")`; si no, se devuelven los mappings originales (solo log de debug).
8. Con constructor: si algún mapping tiene `javaType` nulo u `Object`, todos se reconstruyen con el tipo del argumento correspondiente (y el `typeHandler` se pone a `null` si era nulo o un `UnknownTypeHandler`). Si todos tenían nombre, se ordenan según el orden de parámetros del constructor.

### sql e include

- `<sql>`: el id se cualifica con el namespace (como definición) y el nodo se guarda en el mapa `sqlFragments` recibido en el constructor (desde `XMLConfigBuilder` es `configuration.getSqlFragments()`, compartido entre mappers). Se aplica la regla de `databaseId` descrita más abajo. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`
- `XMLIncludeTransformer.applyIncludes(nodo)` parte de un contexto de variables con las variables de la configuración y recorre el DOM recursivamente. Para un `<include>`: resuelve `refid` (sustituyendo antes `${...}` con el contexto y aplicando el namespace como referencia), clona el fragmento, calcula el contexto del include (variables heredadas más los hijos `<property name value>`, cuyos valores también admiten `${...}`), aplica includes recursivamente sobre el fragmento, lo importa al documento si procede, reemplaza el `<include>` por el nodo `<sql>`, mueve los hijos de este delante de él y elimina el `<sql>` vacío. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLIncludeTransformer.java`
- La sustitución de `${...}` en valores de atributos y en nodos de texto/CDATA solo se hace dentro de contenido incluido (`included == true`) y si el contexto de variables no está vacío. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLIncludeTransformer.java`
- Errores: variable repetida en un mismo include → `BuilderException("Variable <name> defined twice in the same include definition")`; fragmento inexistente (el mapa estricto lanza `IllegalArgumentException`) → `IncompleteElementException("Could not find SQL statement to include with refid '<refid>'")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLIncludeTransformer.java`

### Statements (XMLStatementBuilder)

`parseStatementNode()` hace, en orden: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java`

1. Lee `id` y `databaseId`; si no superan `databaseIdMatchesCurrent`, termina sin registrar nada.
2. `SqlCommandType.valueOf(nombreDelNodo.toUpperCase(Locale.ENGLISH))`.
3. Lee `flushCache`, `useCache`, `resultOrdered` (valores por defecto en la tabla).
4. Aplica los includes sobre el nodo.
5. `parameterType` → `resolveClass`. Si es nulo y el builder conoce la interfaz (`mapperClass`), busca los métodos públicos con el mismo nombre que el `id`, no `default` ni puente; si hay exactamente uno crea un `ParamNameResolver`: si `isUseParamMap()` el tipo de parámetro pasa a ser `ParamMap.class`; si no, y hay un único nombre de parámetro cuyo tipo es una `Class`, se usa ese tipo.
6. `lang` → `configuration.getLanguageDriver(clase)` (con `lang` ausente se pide con `null`).
7. Procesa y elimina los `<selectKey>`.
8. Elige `KeyGenerator`: si existe uno registrado con id `namespace.<id>!selectKey` se usa ese; si no, `Jdbc3KeyGenerator.INSTANCE` cuando el atributo `useGeneratedKeys` es `true` (por defecto: `configuration.isUseGeneratedKeys()` y que el comando sea `INSERT`), y `NoKeyGenerator.INSTANCE` en caso contrario.
9. `langDriver.createSqlSource(configuration, nodo, parameterTypeClass, paramNameResolver)`.
10. Lee el resto de atributos y llama a `builderAssistant.addMappedStatement(...)`.

| Atributo | Valor por defecto / tratamiento |
|---|---|
| `flushCache` | `true` si NO es `select`; `false` si es `select` |
| `useCache` | `true` si es `select`; `false` en otro caso |
| `resultOrdered` | `false` |
| `statementType` | `PREPARED` (`StatementType.valueOf`) |
| `fetchSize`, `timeout` | `null` si faltan |
| `resultType` / `resultMap` | Si faltan ambos, se usa `MapperAnnotationBuilder.getMethodReturnType(namespace, id)` como tipo de resultado (puede ser `null`) |
| `resultSetType` | `resolveResultSetType`; si es `null`, `configuration.getDefaultResultSetType()` |
| `keyProperty`, `keyColumn`, `resultSets`, `parameterMap` | Texto tal cual |
| `affectData` | `false` (se pasa como `dirtySelect`) |
| `useGeneratedKeys` | Ver paso 8 |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java`

`<selectKey>`: su id es `<idDelStatement>!selectKey` (`SelectKeyGenerator.SELECT_KEY_SUFFIX = "!selectKey"`). Atributos: `resultType`, `statementType` (por defecto `PREPARED`), `keyProperty`, `keyColumn`, `order` (por defecto `"AFTER"`; solo `"BEFORE"` activa `executeBefore`), `databaseId`. Se registra como un `MappedStatement` de tipo `SELECT` con valores fijos `useCache=false`, `flushCache=false`, `resultOrdered=false`, `NoKeyGenerator`, sin `fetchSize`, `timeout`, `parameterMap`, `resultMap` ni `resultSetType`, y después se registra `new SelectKeyGenerator(keyStatement, executeBefore)` con ese id cualificado. Se hacen dos pasadas (con el `databaseId` de la configuración si no es nulo, y con `null`) y al final se eliminan todos los nodos `<selectKey>` del DOM. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/SelectKeyGenerator.java`

Ver [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)) y [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)).

#### Lo que añade el assistant en addMappedStatement

- Si `unresolvedCacheRef` es `true` → `IncompleteElementException("Cache-ref not yet resolved")`.
- El id se cualifica con el namespace; se fija `resource` y `cache(currentCache)`.
- ParameterMap: si hay atributo `parameterMap` se busca (cualificado como referencia); si no existe → `IncompleteElementException("Could not find parameter map <nombre>")`. Si no hay `parameterMap` pero sí `parameterType`, se crea uno vacío con id `<idCualificado>-Inline`. Si no hay ninguno de los dos, no se llama a `parameterMap(...)` y queda el que pone por defecto `MappedStatement.Builder`.
- ResultMaps: el atributo `resultMap` se parte por comas (cada nombre con `trim()`); uno inexistente → `IncompleteElementException("Could not find result map '<nombre>' referenced from '<statementId>'")`. Sin `resultMap` pero con `resultType` se crea un `ResultMap` vacío con id `<idCualificado>-Inline`. Sin ninguno, lista vacía. El namespace se aplica a la cadena completa antes de partirla, por lo que la regla "contiene un punto" se evalúa sobre el texto entero.
- Las sobrecargas antiguas delegan con `resultSets=null`, `dirtySelect=false`, `paramNameResolver=null`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java`

El modelo resultante se describe en [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)).

## databaseId

Statements, `<selectKey>` y `<sql>` se procesan en dos pasadas: primero con `requiredDatabaseId = configuration.getDatabaseId()` (solo si no es nulo) y después con `null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java`

Regla `databaseIdMatchesCurrent(id, databaseId, requiredDatabaseId)` (misma lógica en ambos builders):

1. Si `requiredDatabaseId != null`: se acepta solo si es igual al `databaseId` del elemento.
2. Si `requiredDatabaseId == null` y el elemento tiene `databaseId` → se descarta.
3. Si el elemento no tiene `databaseId` y no hay nada registrado con ese id → se acepta.
4. Si ya hay algo registrado con ese id, se acepta solo si lo registrado tampoco tenía `databaseId` (así un elemento genérico no pisa al específico cargado en la primera pasada). Para statements se consulta `configuration.hasStatement(id, false)` / `getMappedStatement(id, false)`; para fragmentos, el mapa `sqlFragments`.

En el caso de aceptar un statement cuyo id ya existe sin `databaseId`, el registro posterior lo hace un mapa estricto que rechaza claves repetidas con `IllegalArgumentException("<nombre> already contains key <clave>...")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

## Elementos incompletos y reintento

Cuando un elemento referencia algo que aún no se ha cargado (otro mapper todavía no parseado), el builder lanza `IncompleteElementException` y el elemento se guarda en la `Configuration` para reintentarlo: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

| Elemento | Qué se guarda | Dónde | Causas típicas |
|---|---|---|---|
| `cache-ref` | `CacheRefResolver` | `incompleteCacheRefs` | La caché del namespace referido no existe aún |
| `resultMap` | `ResultMapResolver` | `incompleteResultMaps` | El padre de `extends` no existe aún |
| statement | `XMLStatementBuilder` | `incompleteStatements` | `cache-ref` sin resolver, `parameterMap`/`resultMap` inexistentes, `<include>` con `refid` desconocido |

Reintentos:

- Al final de cada `XMLMapperBuilder.parse()` se llama a `parsePendingResultMaps(false)`, `parsePendingCacheRefs(false)` y `parsePendingStatements(false)`: con `false` las `IncompleteElementException` se silencian y lo que siga sin resolverse permanece en la lista. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`
- `Configuration.buildAllStatements()` llama a los mismos métodos (más `parsePendingMethods`) con `true`, de modo que lo no resoluble se propaga como excepción. Se invoca, entre otros sitios, desde `getMappedStatement(id, true)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`
- `parsePendingResultMaps` itera en bucle mientras al menos un result map se resuelva en la pasada (permite cadenas de `extends`); con `reportUnresolved` y elementos restantes lanza la última excepción capturada. `parsePendingCacheRefs` elimina los que resuelven (`resolveCacheRef() != null`) y `parsePendingStatements` reejecuta `parseStatementNode()`; en estos dos, la primera `IncompleteElementException` interrumpe el `removeIf`. Cada lista se protege con su propio `ReentrantLock`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

## Sintaxis de `#{...}`: ParameterExpression

`ParameterExpression` es un `HashMap<String, String>` que parsea el contenido de un `#{...}` con esta gramática: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterExpression.java`

```
contenido  = ( propiedad | "(" expresión ")" ) [ ":" jdbcType ] { "," nombre "=" valor }
```

- Se saltan los caracteres iniciales con código `<= 0x20`. Si el primer carácter es `(`, se toma todo hasta el paréntesis de cierre equilibrado y se guarda bajo la clave `expression`. Si no, se lee hasta la primera `,` o `:` y se guarda (recortado) bajo `property`.
- Tras la propiedad/expresión: `:` introduce el `jdbcType` (hasta la siguiente `,`, clave `jdbcType`); `,` introduce opciones `nombre=valor` separadas por comas (nombre y valor recortados; el nombre se usa como clave literal).
- Errores (`BuilderException("Parsing error in {<contenido>} in position <n>")`): propiedad vacía, `jdbcType` vacío tras `:`, opción sin `=`, o un carácter que no sea `:` ni `,` tras una expresión entre paréntesis.

`ParameterMappingTokenHandler.handleToken` convierte cada contenido en un `ParameterMapping`, lo añade a la lista y devuelve `"?"`. Si el parseo falla con una excepción que no sea `BuilderException`, la envuelve en `BuilderException("Parsing error was found in mapping #{<contenido>}.  Check syntax #{property|(expression), var1=value1, var2=value2, ...} ")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterMappingTokenHandler.java`

Atributos admitidos dentro de `#{...}`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterMappingTokenHandler.java`

| Clave | Tratamiento |
|---|---|
| `property` | Nombre de la propiedad (primera parte) |
| `jdbcType` | `resolveJdbcType` (`JdbcType.valueOf`; fallo → `BuilderException("Error resolving JdbcType. Cause: ...")`) |
| `javaType` | `resolveClass` (alias o FQCN) |
| `typeHandler` | Alias o clase; debe implementar `TypeHandler` o `BuilderException("Type <clase> is not a valid TypeHandler because it does not implement TypeHandler interface")` |
| `mode` | `ParameterMode.valueOf` (`IN`, `OUT`, `INOUT`) |
| `numericScale` | `Integer.valueOf` |
| `resultMap` | Se pasa tal cual a `resultMapId` (aquí no se aplica namespace) |
| `jdbcTypeName` | Texto tal cual |
| `expression` | `BuilderException("Expression based parameters are not supported yet")` |
| cualquier otra | `BuilderException("An invalid property '<nombre>' was found in mapping #{<contenido>}.  Valid properties are javaType,jdbcType,mode,numericScale,resultMap,typeHandler,jdbcTypeName")` |

Deducción del tipo Java cuando no se indica `javaType` (`figureOutJavaType`), en orden: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterMappingTokenHandler.java`

1. Si los parámetros adicionales (bindings) tienen getter para el primer segmento de la propiedad → su tipo.
2. Si existe un `TypeHandler` para el tipo de parámetro (con el `jdbcType` dado, que debe ser no nulo para que `resolveTypeHandler` devuelva algo) → el propio tipo de parámetro.
3. `jdbcType == CURSOR` → `java.sql.ResultSet`.
4. Con `ParamNameResolver` y tipo de parámetro `ParamMap`: tipo real del parámetro nombrado (o del getter de la subpropiedad si la hay); si no se determina, `Object`.
5. Tipo de parámetro asignable a `Map` → `Object`.
6. Getter de la propiedad en el tipo de parámetro → su tipo; si no hay getter → `Object`.

El `TypeHandler` se resuelve con `BaseBuilder.resolveTypeHandler`, que devuelve `null` cuando no hay ni clase de handler ni `jdbcType`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/BaseBuilder.java`

Cuando el handler se construye con un objeto parámetro real (`paramExists == true`) y el modo no es `OUT`, también fija el valor en el mapping: de los parámetros adicionales si tienen getter; `null` si el objeto parámetro es nulo; el propio objeto si hay `TypeHandler` para su clase; en otro caso el valor de la propiedad vía `MetaObject`. En el constructor sin objeto parámetro, `paramExists` es `false`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterMappingTokenHandler.java`

`SqlSourceBuilder.buildSqlSource(configuration, sql, parameterMappings)` crea un `StaticSqlSource`; si `configuration.isShrinkWhitespacesInSql()` aplica antes `removeExtraWhitespaces` (`replaceAll("\\s+", " ").trim()`). `StaticSqlSource.getBoundSql` devuelve siempre `new BoundSql(configuration, sql, parameterMappings, parameterObject)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/SqlSourceBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/StaticSqlSource.java`

Ver [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) y [[parseo-de-tokens-y-xpath|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md)).

## Observaciones

- El atributo `numericScale` que lee `parameterMapElement` no existe en el DTD (que declara `scale`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-3-mapper.dtd`
- El DTD solo declara para `<id>` y `<result>` los atributos `property`, `javaType`, `column`, `jdbcType` y `typeHandler`, aunque el código intenta leer de cualquier hijo también `select`, `resultMap`, `notNullColumn`, `columnPrefix`, `resultSet`, `foreignColumn` y `fetchType`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-3-mapper.dtd` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`
- Junto a los DTD hay dos esquemas XSD (`mybatis-config.xsd`, `mybatis-mapper.xsd`) en el mismo directorio de recursos; `XMLMapperEntityResolver` solo referencia los DTD. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-mapper.xsd` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperEntityResolver.java`
- La validación de nombres de settings usa `Configuration.class` aunque se construya una subclase. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión de conjunto; este artículo cubre la fase de arranque
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — los objetos que producen estos builders
- [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) — la otra vía de definición de statements; comparte `MapperBuilderAssistant`
- [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) — `LanguageDriver.createSqlSource` y uso de `ParameterMappingTokenHandler`
- [[parseo-de-tokens-y-xpath|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md)) — `XPathParser`, `XNode`, `PropertyParser`
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — tabla completa de settings
- [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) — artículo relacionado que remite a este
- [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)) — artículo relacionado que remite a este
- [[io-recursos-y-vfs|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)) — artículo relacionado que remite a este
- [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)) — artículo relacionado que remite a este
- [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)) — artículo relacionado que remite a este
- [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/builder/BaseBuilder.java, BuilderException.java, CacheRefResolver.java, IncompleteElementException.java, InitializingObject.java, MapperBuilderAssistant.java, ParameterExpression.java, ParameterMappingTokenHandler.java, ResultMapResolver.java, ResultMappingConstructorResolver.java, SqlSourceBuilder.java, StaticSqlSource.java; src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java, XMLMapperBuilder.java, XMLStatementBuilder.java, XMLIncludeTransformer.java, XMLMapperEntityResolver.java; src/main/resources/org/apache/ibatis/builder/xml/mybatis-3-config.dtd, mybatis-3-mapper.dtd, mybatis-mapper.xsd; src/main/java/org/apache/ibatis/session/Configuration.java; src/main/java/org/apache/ibatis/executor/keygen/SelectKeyGenerator.java
