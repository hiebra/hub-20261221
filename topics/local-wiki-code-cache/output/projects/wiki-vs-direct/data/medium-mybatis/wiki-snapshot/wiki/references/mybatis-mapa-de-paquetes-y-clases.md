---
title: "Mapa de paquetes y clases de MyBatis"
category: reference
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
  - raw/repos/2026-12-22-mybatis-0002-860c800740dd.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, mapa-de-paquetes, clases, estructura-del-codigo]
aliases: [paquetes de MyBatis, org.apache.ibatis, índice de clases de MyBatis]
confidence: medium-high
volatility: warm
summary: "Índice de consulta de los 52 paquetes y 340 tipos de primer nivel de src/main/java/org/apache/ibatis: papel de cada paquete, artículo que lo documenta y, por cada fichero, la declaración del tipo y su cita."
---

# Mapa de paquetes y clases de MyBatis

> Índice de localización del código de producción de MyBatis (`src/main`): qué paquetes hay, qué hace cada uno, qué artículo de la wiki lo explica y qué tipos contiene. Sirve para pasar de un nombre de clase a su fichero y a su artículo, y para saber qué artículos revisar cuando cambia una ruta.

Todo el código Java de producción cuelga de `org.apache.ibatis`. El papel de cada paquete procede de su `package-info.java` y del contenido del paquete. Para el recorrido entre capas ver [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)).

## Resumen por paquete

Rutas relativas a `src/main/java/org/apache/ibatis/`. La columna Tipos cuenta ficheros `.java` sin `package-info.java`.

| Paquete | Tipos | Papel | Artículo |
|---|---|---|---|
| `annotations` | 33 | Anotaciones que se usan en las interfaces mapper. | [[mappers-por-anotaciones\|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) |
| `binding` | 6 | Enlaza interfaces mapper con mapped statements mediante proxies dinámicos. | [[mapper-proxy-y-binding\|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) |
| `builder` | 12 | Base del código que construye la `Configuration`: builder base, asistente de mappers, resolutores diferidos y parseo de `#{...}`. | [[construccion-xml-de-la-configuracion\|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) |
| `builder.annotation` | 5 | Parseo de anotaciones y SQL providers. | [[mappers-por-anotaciones\|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) |
| `builder.xml` | 5 | Parseo de `mybatis-config.xml` y de los mapper XML. | [[construccion-xml-de-la-configuracion\|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) |
| `cache` | 5 | Contrato `Cache`, clave de caché (`CacheKey`) y gestor de cachés transaccionales. | [[cache\|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) |
| `cache.decorators` | 10 | Decoradores de caché (expulsión, bloqueo, serialización, log, etc.). | [[cache\|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) |
| `cache.impl` | 1 | Implementación de caché por defecto. | [[cache\|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) |
| `cursor` | 1 | Contrato del cursor. | [[cursores\|Cursores]] ([Cursores](../concepts/cursores.md)) |
| `cursor.defaults` | 1 | Implementación por defecto del cursor. | [[cursores\|Cursores]] ([Cursores](../concepts/cursores.md)) |
| `datasource` | 2 | Contrato `DataSourceFactory` y su excepción. | [[datasources\|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)) |
| `datasource.jndi` | 1 | Fábrica de DataSource por JNDI. | [[datasources\|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)) |
| `datasource.pooled` | 4 | DataSource con pool de conexiones. | [[datasources\|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)) |
| `datasource.unpooled` | 2 | DataSource sin pool. | [[datasources\|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)) |
| `exceptions` | 4 | Excepciones base (`PersistenceException` y derivadas) y `ExceptionFactory`. | [[sqlsession-y-ciclo-de-vida\|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) |
| `executor` | 12 | Executors (base, simple, reuse, batch, caching), `ErrorContext` y utilidades. | [[executors\|Executors]] ([Executors](../concepts/executors.md)) |
| `executor.keygen` | 4 | Generadores de claves. | [[generacion-de-claves\|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)) |
| `executor.loader` | 8 | Carga de resultados perezosa: mapa de cargadores, proxies y serialización. | [[carga-perezosa\|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)) |
| `executor.loader.cglib` | 2 | Fábrica de proxies CGLIB. | [[carga-perezosa\|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)) |
| `executor.loader.javassist` | 2 | Fábrica de proxies Javassist. | [[carga-perezosa\|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)) |
| `executor.parameter` | 1 | Contrato `ParameterHandler`. | [[statement-handlers-y-parametros\|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) |
| `executor.result` | 4 | Result handlers y contexto de resultado. | [[mapeo-de-resultados\|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) |
| `executor.resultset` | 6 | Lógica de procesamiento de result sets. | [[mapeo-de-resultados\|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) |
| `executor.statement` | 7 | Statement handlers. | [[statement-handlers-y-parametros\|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) |
| `io` | 8 | Utilidades para leer recursos, classloaders y VFS. | [[io-recursos-y-vfs\|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)) |
| `jdbc` | 8 | Utilidades JDBC: constructor de SQL, ejecutores de scripts y sentencias. | [[utilidades-jdbc\|Utilidades JDBC (SQL, ScriptRunner, SqlRunner)]] ([Utilidades JDBC (SQL, ScriptRunner, SqlRunner)](../concepts/utilidades-jdbc.md)) |
| `logging` | 3 | Contrato `Log`, `LogFactory` y excepción. | [[logging\|Logging]] ([Logging](../concepts/logging.md)) |
| `logging.commons` | 1 | Adaptador Commons Logging. | [[logging\|Logging]] ([Logging](../concepts/logging.md)) |
| `logging.jdbc` | 5 | Proxies JDBC que registran sentencias, parámetros y resultados. | [[logging\|Logging]] ([Logging](../concepts/logging.md)) |
| `logging.jdk14` | 1 | Adaptador java.util.logging. | [[logging\|Logging]] ([Logging](../concepts/logging.md)) |
| `logging.log4j` | 1 | Adaptador Log4J 1 (paquete marcado como obsoleto desde 3.5.9 en su `package-info`). | [[logging\|Logging]] ([Logging](../concepts/logging.md)) |
| `logging.log4j2` | 3 | Adaptador Log4J 2. | [[logging\|Logging]] ([Logging](../concepts/logging.md)) |
| `logging.nologging` | 1 | Logger que no hace nada. | [[logging\|Logging]] ([Logging](../concepts/logging.md)) |
| `logging.slf4j` | 3 | Adaptador SLF4J. | [[logging\|Logging]] ([Logging](../concepts/logging.md)) |
| `logging.stdout` | 1 | Logger a salida estándar. | [[logging\|Logging]] ([Logging](../concepts/logging.md)) |
| `mapping` | 19 | Modelo de mapeo: statements, result maps, parameter maps, entorno, enums. | [[modelo-de-mapeo\|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) |
| `parsing` | 6 | Utilidades de parseo: tokens `${}`/`#{}`, propiedades, XPath. | [[parseo-de-tokens-y-xpath\|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md)) |
| `plugin` | 7 | Interceptores y cadena de plugins. | [[plugins-e-interceptores\|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)) |
| `reflection` | 14 | Utilidades de reflexión: `Reflector`, `MetaClass`, `MetaObject`, nombres de parámetros, resolución de tipos genéricos. | [[reflexion-y-metaobject\|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) |
| `reflection.factory` | 2 | Fábrica de objetos. | [[reflexion-y-metaobject\|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) |
| `reflection.invoker` | 5 | Invokers de métodos y campos (el `package-info` lo describe como "Unused."). | [[reflexion-y-metaobject\|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) |
| `reflection.property` | 3 | Herramientas para leer y escribir propiedades. | [[reflexion-y-metaobject\|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) |
| `reflection.wrapper` | 7 | Object wrappers (bean, map, colección). | [[reflexion-y-metaobject\|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) |
| `scripting` | 3 | Contrato `LanguageDriver` y su registro. | [[sql-dinamico\|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) |
| `scripting.defaults` | 3 | Lenguaje "raw" y `DefaultParameterHandler`. | [[sql-dinamico\|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)); [[statement-handlers-y-parametros\|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) |
| `scripting.xmltags` | 19 | Lenguaje XML por defecto: nodos de SQL dinámico y OGNL. | [[sql-dinamico\|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) |
| `session` | 14 | API pública: `SqlSession`, `SqlSessionFactory`, `Configuration`, enums de sesión. | [[sqlsession-y-ciclo-de-vida\|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) |
| `session.defaults` | 2 | Implementación por defecto de `SqlSession` y su fábrica. | [[sqlsession-y-ciclo-de-vida\|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) |
| `transaction` | 3 | Contrato `Transaction` y `TransactionFactory`. | [[transacciones\|Transacciones]] ([Transacciones](../concepts/transacciones.md)) |
| `transaction.jdbc` | 2 | Transacción JDBC. | [[transacciones\|Transacciones]] ([Transacciones](../concepts/transacciones.md)) |
| `transaction.managed` | 2 | Transacción gestionada externamente. | [[transacciones\|Transacciones]] ([Transacciones](../concepts/transacciones.md)) |
| `type` | 56 | Type handlers, registros de handlers y alias, `JdbcType`. | [[type-handlers\|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) |

Total: 340 tipos de primer nivel en 52 paquetes, más `package-info.java` en cada paquete y en la raíz `org.apache.ibatis`.

## Clases por paquete

La columna Declaración se ha extraído de la línea de declaración del tipo principal de cada fichero (tipo, superclase e interfaces). Cada fila cita su fichero.

### `org.apache.ibatis.annotations`

Anotaciones que se usan en las interfaces mapper. Ver [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `AnnotationConstants` | `class AnnotationConstants` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/AnnotationConstants.java` |
| `Arg` | `@interface Arg` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Arg.java` |
| `AutomapConstructor` | `@interface AutomapConstructor` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/AutomapConstructor.java` |
| `CacheNamespace` | `@interface CacheNamespace` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/CacheNamespace.java` |
| `CacheNamespaceRef` | `@interface CacheNamespaceRef` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/CacheNamespaceRef.java` |
| `Case` | `@interface Case` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Case.java` |
| `ConstructorArgs` | `@interface ConstructorArgs` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/ConstructorArgs.java` |
| `Delete` | `@interface Delete` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Delete.java` |
| `DeleteProvider` | `@interface DeleteProvider` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/DeleteProvider.java` |
| `Flush` | `@interface Flush` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Flush.java` |
| `Insert` | `@interface Insert` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Insert.java` |
| `InsertProvider` | `@interface InsertProvider` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/InsertProvider.java` |
| `Lang` | `@interface Lang` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Lang.java` |
| `Many` | `@interface Many` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Many.java` |
| `MapKey` | `@interface MapKey` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/MapKey.java` |
| `Mapper` | `@interface Mapper` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Mapper.java` |
| `NamedResultMap` | `@interface NamedResultMap` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/NamedResultMap.java` |
| `NamedResultMaps` | `@interface NamedResultMaps` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/NamedResultMaps.java` |
| `One` | `@interface One` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/One.java` |
| `Options` | `@interface Options` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Options.java` |
| `Param` | `@interface Param` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Param.java` |
| `Property` | `@interface Property` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Property.java` |
| `Result` | `@interface Result` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Result.java` |
| `ResultMap` | `@interface ResultMap` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/ResultMap.java` |
| `ResultOrdered` | `@interface ResultOrdered` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/ResultOrdered.java` |
| `ResultType` | `@interface ResultType` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/ResultType.java` |
| `Results` | `@interface Results` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Results.java` |
| `Select` | `@interface Select` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Select.java` |
| `SelectKey` | `@interface SelectKey` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/SelectKey.java` |
| `SelectProvider` | `@interface SelectProvider` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/SelectProvider.java` |
| `TypeDiscriminator` | `@interface TypeDiscriminator` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/TypeDiscriminator.java` |
| `Update` | `@interface Update` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/Update.java` |
| `UpdateProvider` | `@interface UpdateProvider` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/UpdateProvider.java` |

### `org.apache.ibatis.binding`

Enlaza interfaces mapper con mapped statements mediante proxies dinámicos. Ver [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `BindingException` | `class BindingException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/BindingException.java` |
| `MapperMethod` | `class MapperMethod` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java` |
| `MapperMethodInvoker` | `interface MapperMethodInvoker` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethodInvoker.java` |
| `MapperProxy` | `class MapperProxy<T> implements InvocationHandler, Serializable` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperProxy.java` |
| `MapperProxyFactory` | `class MapperProxyFactory<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperProxyFactory.java` |
| `MapperRegistry` | `class MapperRegistry` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java` |

### `org.apache.ibatis.builder`

Base del código que construye la `Configuration`: builder base, asistente de mappers, resolutores diferidos y parseo de `#{...}`. Ver [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `BaseBuilder` | `abstract class BaseBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/BaseBuilder.java` |
| `BuilderException` | `class BuilderException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/BuilderException.java` |
| `CacheRefResolver` | `class CacheRefResolver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/CacheRefResolver.java` |
| `IncompleteElementException` | `class IncompleteElementException extends BuilderException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/IncompleteElementException.java` |
| `InitializingObject` | `interface InitializingObject` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/InitializingObject.java` |
| `MapperBuilderAssistant` | `class MapperBuilderAssistant extends BaseBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java` |
| `ParameterExpression` | `class ParameterExpression extends HashMap<String, String>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterExpression.java` |
| `ParameterMappingTokenHandler` | `class ParameterMappingTokenHandler extends BaseBuilder implements TokenHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterMappingTokenHandler.java` |
| `ResultMapResolver` | `class ResultMapResolver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ResultMapResolver.java` |
| `ResultMappingConstructorResolver` | `class ResultMappingConstructorResolver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ResultMappingConstructorResolver.java` |
| `SqlSourceBuilder` | `class SqlSourceBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/SqlSourceBuilder.java` |
| `StaticSqlSource` | `class StaticSqlSource implements SqlSource` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/StaticSqlSource.java` |

### `org.apache.ibatis.builder.annotation`

Parseo de anotaciones y SQL providers. Ver [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `MapperAnnotationBuilder` | `class MapperAnnotationBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java` |
| `MethodResolver` | `class MethodResolver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MethodResolver.java` |
| `ProviderContext` | `final class ProviderContext` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderContext.java` |
| `ProviderMethodResolver` | `interface ProviderMethodResolver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderMethodResolver.java` |
| `ProviderSqlSource` | `class ProviderSqlSource implements SqlSource` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/ProviderSqlSource.java` |

### `org.apache.ibatis.builder.xml`

Parseo de `mybatis-config.xml` y de los mapper XML. Ver [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `XMLConfigBuilder` | `class XMLConfigBuilder extends BaseBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java` |
| `XMLIncludeTransformer` | `class XMLIncludeTransformer` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLIncludeTransformer.java` |
| `XMLMapperBuilder` | `class XMLMapperBuilder extends BaseBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java` |
| `XMLMapperEntityResolver` | `class XMLMapperEntityResolver implements EntityResolver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperEntityResolver.java` |
| `XMLStatementBuilder` | `class XMLStatementBuilder extends BaseBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java` |

### `org.apache.ibatis.cache`

Contrato `Cache`, clave de caché (`CacheKey`) y gestor de cachés transaccionales. Ver [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Cache` | `interface Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/Cache.java` |
| `CacheException` | `class CacheException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/CacheException.java` |
| `CacheKey` | `class CacheKey implements Cloneable, Serializable` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/CacheKey.java` |
| `NullCacheKey` | `final class NullCacheKey extends CacheKey` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/NullCacheKey.java` |
| `TransactionalCacheManager` | `class TransactionalCacheManager` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/TransactionalCacheManager.java` |

### `org.apache.ibatis.cache.decorators`

Decoradores de caché (expulsión, bloqueo, serialización, log, etc.). Ver [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `BlockingCache` | `class BlockingCache implements Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/BlockingCache.java` |
| `FifoCache` | `class FifoCache implements Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/FifoCache.java` |
| `LoggingCache` | `class LoggingCache implements Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/LoggingCache.java` |
| `LruCache` | `class LruCache implements Cache` | `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/cache/decorators/LruCache.java` |
| `ScheduledCache` | `class ScheduledCache implements Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/ScheduledCache.java` |
| `SerializedCache` | `class SerializedCache implements Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SerializedCache.java` |
| `SoftCache` | `class SoftCache implements Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SoftCache.java` |
| `SynchronizedCache` | `class SynchronizedCache implements Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SynchronizedCache.java` |
| `TransactionalCache` | `class TransactionalCache implements Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/TransactionalCache.java` |
| `WeakCache` | `class WeakCache implements Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/WeakCache.java` |

### `org.apache.ibatis.cache.impl`

Implementación de caché por defecto. Ver [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `PerpetualCache` | `class PerpetualCache implements Cache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/impl/PerpetualCache.java` |

### `org.apache.ibatis.cursor`

Contrato del cursor. Ver [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Cursor` | `interface Cursor<T> extends AutoCloseable, Iterable<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/Cursor.java` |

### `org.apache.ibatis.cursor.defaults`

Implementación por defecto del cursor. Ver [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `DefaultCursor` | `class DefaultCursor<T> implements Cursor<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java` |

### `org.apache.ibatis.datasource`

Contrato `DataSourceFactory` y su excepción. Ver [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `DataSourceException` | `class DataSourceException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/DataSourceException.java` |
| `DataSourceFactory` | `interface DataSourceFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/DataSourceFactory.java` |

### `org.apache.ibatis.datasource.jndi`

Fábrica de DataSource por JNDI. Ver [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `JndiDataSourceFactory` | `class JndiDataSourceFactory implements DataSourceFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/jndi/JndiDataSourceFactory.java` |

### `org.apache.ibatis.datasource.pooled`

DataSource con pool de conexiones. Ver [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `PoolState` | `class PoolState` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PoolState.java` |
| `PooledConnection` | `class PooledConnection implements InvocationHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledConnection.java` |
| `PooledDataSource` | `class PooledDataSource implements DataSource` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java` |
| `PooledDataSourceFactory` | `class PooledDataSourceFactory extends UnpooledDataSourceFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSourceFactory.java` |

### `org.apache.ibatis.datasource.unpooled`

DataSource sin pool. Ver [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `UnpooledDataSource` | `class UnpooledDataSource implements DataSource` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSource.java` |
| `UnpooledDataSourceFactory` | `class UnpooledDataSourceFactory implements DataSourceFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSourceFactory.java` |

### `org.apache.ibatis.exceptions`

Excepciones base (`PersistenceException` y derivadas) y `ExceptionFactory`. Ver [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `ExceptionFactory` | `class ExceptionFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/ExceptionFactory.java` |
| `IbatisException` | `class IbatisException extends RuntimeException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/IbatisException.java` |
| `PersistenceException` | `class PersistenceException extends IbatisException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/PersistenceException.java` |
| `TooManyResultsException` | `class TooManyResultsException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/TooManyResultsException.java` |

### `org.apache.ibatis.executor`

Executors (base, simple, reuse, batch, caching), `ErrorContext` y utilidades. Ver [[executors|Executors]] ([Executors](../concepts/executors.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `BaseExecutor` | `abstract class BaseExecutor implements Executor` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java` |
| `BatchExecutor` | `class BatchExecutor extends BaseExecutor` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java` |
| `BatchExecutorException` | `class BatchExecutorException extends ExecutorException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutorException.java` |
| `BatchResult` | `class BatchResult` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchResult.java` |
| `CachingExecutor` | `class CachingExecutor implements Executor` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java` |
| `ErrorContext` | `class ErrorContext` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ErrorContext.java` |
| `ExecutionPlaceholder` | `enum ExecutionPlaceholder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ExecutionPlaceholder.java` |
| `Executor` | `interface Executor` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/Executor.java` |
| `ExecutorException` | `class ExecutorException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ExecutorException.java` |
| `ResultExtractor` | `class ResultExtractor` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ResultExtractor.java` |
| `ReuseExecutor` | `class ReuseExecutor extends BaseExecutor` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java` |
| `SimpleExecutor` | `class SimpleExecutor extends BaseExecutor` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` |

### `org.apache.ibatis.executor.keygen`

Generadores de claves. Ver [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Jdbc3KeyGenerator` | `class Jdbc3KeyGenerator implements KeyGenerator` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java` |
| `KeyGenerator` | `interface KeyGenerator` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/KeyGenerator.java` |
| `NoKeyGenerator` | `class NoKeyGenerator implements KeyGenerator` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/NoKeyGenerator.java` |
| `SelectKeyGenerator` | `class SelectKeyGenerator implements KeyGenerator` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/SelectKeyGenerator.java` |

### `org.apache.ibatis.executor.loader`

Carga de resultados perezosa: mapa de cargadores, proxies y serialización. Ver [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `AbstractEnhancedDeserializationProxy` | `abstract class AbstractEnhancedDeserializationProxy` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/AbstractEnhancedDeserializationProxy.java` |
| `AbstractSerialStateHolder` | `abstract class AbstractSerialStateHolder implements Externalizable` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/AbstractSerialStateHolder.java` |
| `CglibProxyFactory` | `class CglibProxyFactory extends org.apache.ibatis.executor.loader.cglib.CglibProxyFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/CglibProxyFactory.java` |
| `JavassistProxyFactory` | `final class JavassistProxyFactory extends org.apache.ibatis.executor.loader.javassist.JavassistProxyFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/JavassistProxyFactory.java` |
| `ProxyFactory` | `interface ProxyFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ProxyFactory.java` |
| `ResultLoader` | `class ResultLoader` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoader.java` |
| `ResultLoaderMap` | `class ResultLoaderMap` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java` |
| `WriteReplaceInterface` | `interface WriteReplaceInterface` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/WriteReplaceInterface.java` |

### `org.apache.ibatis.executor.loader.cglib`

Fábrica de proxies CGLIB. Ver [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `CglibProxyFactory` | `class CglibProxyFactory implements ProxyFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/cglib/CglibProxyFactory.java` |
| `CglibSerialStateHolder` | `class CglibSerialStateHolder extends AbstractSerialStateHolder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/cglib/CglibSerialStateHolder.java` |

### `org.apache.ibatis.executor.loader.javassist`

Fábrica de proxies Javassist. Ver [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `JavassistProxyFactory` | `class JavassistProxyFactory implements org.apache.ibatis.executor.loader.ProxyFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java` |
| `JavassistSerialStateHolder` | `class JavassistSerialStateHolder extends AbstractSerialStateHolder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistSerialStateHolder.java` |

### `org.apache.ibatis.executor.parameter`

Contrato `ParameterHandler`. Ver [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `ParameterHandler` | `interface ParameterHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/parameter/ParameterHandler.java` |

### `org.apache.ibatis.executor.result`

Result handlers y contexto de resultado. Ver [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `DefaultMapResultHandler` | `class DefaultMapResultHandler<K, V> implements ResultHandler<V>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/result/DefaultMapResultHandler.java` |
| `DefaultResultContext` | `class DefaultResultContext<T> implements ResultContext<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/result/DefaultResultContext.java` |
| `DefaultResultHandler` | `class DefaultResultHandler implements ResultHandler<Object>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/result/DefaultResultHandler.java` |
| `ResultMapException` | `class ResultMapException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/result/ResultMapException.java` |

### `org.apache.ibatis.executor.resultset`

Lógica de procesamiento de result sets. Ver [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `DefaultResultSetHandler` | `class DefaultResultSetHandler implements ResultSetHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java` |
| `PendingConstructorCreation` | `final class PendingConstructorCreation` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/PendingConstructorCreation.java` |
| `PendingCreationKey` | `final class PendingCreationKey` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/PendingCreationKey.java` |
| `PendingCreationMetaInfo` | `final class PendingCreationMetaInfo` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/PendingCreationMetaInfo.java` |
| `ResultSetHandler` | `interface ResultSetHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/ResultSetHandler.java` |
| `ResultSetWrapper` | `class ResultSetWrapper` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/ResultSetWrapper.java` |

### `org.apache.ibatis.executor.statement`

Statement handlers. Ver [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `BaseStatementHandler` | `abstract class BaseStatementHandler implements StatementHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java` |
| `CallableStatementHandler` | `class CallableStatementHandler extends BaseStatementHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/CallableStatementHandler.java` |
| `PreparedStatementHandler` | `class PreparedStatementHandler extends BaseStatementHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/PreparedStatementHandler.java` |
| `RoutingStatementHandler` | `class RoutingStatementHandler implements StatementHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/RoutingStatementHandler.java` |
| `SimpleStatementHandler` | `class SimpleStatementHandler extends BaseStatementHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/SimpleStatementHandler.java` |
| `StatementHandler` | `interface StatementHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/StatementHandler.java` |
| `StatementUtil` | `class StatementUtil` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/StatementUtil.java` |

### `org.apache.ibatis.io`

Utilidades para leer recursos, classloaders y VFS. Ver [[io-recursos-y-vfs|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `ClassLoaderWrapper` | `class ClassLoaderWrapper` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ClassLoaderWrapper.java` |
| `DefaultVFS` | `class DefaultVFS extends VFS` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/DefaultVFS.java` |
| `ExternalResources` | `class ExternalResources` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ExternalResources.java` |
| `JBoss6VFS` | `class JBoss6VFS extends VFS` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/JBoss6VFS.java` |
| `ResolverUtil` | `class ResolverUtil<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ResolverUtil.java` |
| `Resources` | `class Resources` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/Resources.java` |
| `SerialFilterChecker` | `final class SerialFilterChecker` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/SerialFilterChecker.java` |
| `VFS` | `abstract class VFS` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/VFS.java` |

### `org.apache.ibatis.jdbc`

Utilidades JDBC: constructor de SQL, ejecutores de scripts y sentencias. Ver [[utilidades-jdbc|Utilidades JDBC (SQL, ScriptRunner, SqlRunner)]] ([Utilidades JDBC (SQL, ScriptRunner, SqlRunner)](../concepts/utilidades-jdbc.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `AbstractSQL` | `abstract class AbstractSQL<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java` |
| `Null` | `enum Null` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/Null.java` |
| `RuntimeSqlException` | `class RuntimeSqlException extends RuntimeException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/RuntimeSqlException.java` |
| `SQL` | `class SQL extends AbstractSQL<SQL>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SQL.java` |
| `ScriptRunner` | `class ScriptRunner` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java` |
| `SelectBuilder` | `class SelectBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SelectBuilder.java` |
| `SqlBuilder` | `class SqlBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlBuilder.java` |
| `SqlRunner` | `class SqlRunner` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlRunner.java` |

### `org.apache.ibatis.logging`

Contrato `Log`, `LogFactory` y excepción. Ver [[logging|Logging]] ([Logging](../concepts/logging.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Log` | `interface Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/Log.java` |
| `LogException` | `class LogException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/LogException.java` |
| `LogFactory` | `final class LogFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/LogFactory.java` |

### `org.apache.ibatis.logging.commons`

Adaptador Commons Logging. Ver [[logging|Logging]] ([Logging](../concepts/logging.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `JakartaCommonsLoggingImpl` | `class JakartaCommonsLoggingImpl implements org.apache.ibatis.logging.Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/commons/JakartaCommonsLoggingImpl.java` |

### `org.apache.ibatis.logging.jdbc`

Proxies JDBC que registran sentencias, parámetros y resultados. Ver [[logging|Logging]] ([Logging](../concepts/logging.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `BaseJdbcLogger` | `abstract class BaseJdbcLogger` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/BaseJdbcLogger.java` |
| `ConnectionLogger` | `final class ConnectionLogger extends BaseJdbcLogger implements InvocationHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ConnectionLogger.java` |
| `PreparedStatementLogger` | `final class PreparedStatementLogger extends BaseJdbcLogger implements InvocationHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/PreparedStatementLogger.java` |
| `ResultSetLogger` | `final class ResultSetLogger extends BaseJdbcLogger implements InvocationHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ResultSetLogger.java` |
| `StatementLogger` | `final class StatementLogger extends BaseJdbcLogger implements InvocationHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/StatementLogger.java` |

### `org.apache.ibatis.logging.jdk14`

Adaptador java.util.logging. Ver [[logging|Logging]] ([Logging](../concepts/logging.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Jdk14LoggingImpl` | `class Jdk14LoggingImpl implements Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdk14/Jdk14LoggingImpl.java` |

### `org.apache.ibatis.logging.log4j`

Adaptador Log4J 1 (paquete marcado como obsoleto desde 3.5.9 en su `package-info`). Ver [[logging|Logging]] ([Logging](../concepts/logging.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Log4jImpl` | `class Log4jImpl implements Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j/Log4jImpl.java` |

### `org.apache.ibatis.logging.log4j2`

Adaptador Log4J 2. Ver [[logging|Logging]] ([Logging](../concepts/logging.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Log4j2AbstractLoggerImpl` | `class Log4j2AbstractLoggerImpl implements Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j2/Log4j2AbstractLoggerImpl.java` |
| `Log4j2Impl` | `class Log4j2Impl implements Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j2/Log4j2Impl.java` |
| `Log4j2LoggerImpl` | `class Log4j2LoggerImpl implements Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j2/Log4j2LoggerImpl.java` |

### `org.apache.ibatis.logging.nologging`

Logger que no hace nada. Ver [[logging|Logging]] ([Logging](../concepts/logging.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `NoLoggingImpl` | `class NoLoggingImpl implements Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/nologging/NoLoggingImpl.java` |

### `org.apache.ibatis.logging.slf4j`

Adaptador SLF4J. Ver [[logging|Logging]] ([Logging](../concepts/logging.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Slf4jImpl` | `class Slf4jImpl implements Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/slf4j/Slf4jImpl.java` |
| `Slf4jLocationAwareLoggerImpl` | `class Slf4jLocationAwareLoggerImpl implements Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/slf4j/Slf4jLocationAwareLoggerImpl.java` |
| `Slf4jLoggerImpl` | `class Slf4jLoggerImpl implements Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/slf4j/Slf4jLoggerImpl.java` |

### `org.apache.ibatis.logging.stdout`

Logger a salida estándar. Ver [[logging|Logging]] ([Logging](../concepts/logging.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `StdOutImpl` | `class StdOutImpl implements Log` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/stdout/StdOutImpl.java` |

### `org.apache.ibatis.mapping`

Modelo de mapeo: statements, result maps, parameter maps, entorno, enums. Ver [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `BoundSql` | `class BoundSql` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/BoundSql.java` |
| `CacheBuilder` | `class CacheBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java` |
| `DatabaseIdProvider` | `interface DatabaseIdProvider` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/DatabaseIdProvider.java` |
| `DefaultDatabaseIdProvider` | `class DefaultDatabaseIdProvider extends VendorDatabaseIdProvider` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/DefaultDatabaseIdProvider.java` |
| `Discriminator` | `class Discriminator` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/Discriminator.java` |
| `Environment` | `final class Environment` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/Environment.java` |
| `FetchType` | `enum FetchType` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/FetchType.java` |
| `MappedStatement` | `final class MappedStatement` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java` |
| `ParameterMap` | `class ParameterMap` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ParameterMap.java` |
| `ParameterMapping` | `class ParameterMapping` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ParameterMapping.java` |
| `ParameterMode` | `enum ParameterMode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ParameterMode.java` |
| `ResultFlag` | `enum ResultFlag` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultFlag.java` |
| `ResultMap` | `class ResultMap` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMap.java` |
| `ResultMapping` | `class ResultMapping` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMapping.java` |
| `ResultSetType` | `enum ResultSetType` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultSetType.java` |
| `SqlCommandType` | `enum SqlCommandType` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/SqlCommandType.java` |
| `SqlSource` | `interface SqlSource` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/SqlSource.java` |
| `StatementType` | `enum StatementType` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/StatementType.java` |
| `VendorDatabaseIdProvider` | `class VendorDatabaseIdProvider implements DatabaseIdProvider` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/VendorDatabaseIdProvider.java` |

### `org.apache.ibatis.parsing`

Utilidades de parseo: tokens `${}`/`#{}`, propiedades, XPath. Ver [[parseo-de-tokens-y-xpath|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `GenericTokenParser` | `class GenericTokenParser` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/GenericTokenParser.java` |
| `ParsingException` | `class ParsingException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/ParsingException.java` |
| `PropertyParser` | `class PropertyParser` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/PropertyParser.java` |
| `TokenHandler` | `interface TokenHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/TokenHandler.java` |
| `XNode` | `class XNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/XNode.java` |
| `XPathParser` | `class XPathParser` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/XPathParser.java` |

### `org.apache.ibatis.plugin`

Interceptores y cadena de plugins. Ver [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Interceptor` | `interface Interceptor` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Interceptor.java` |
| `InterceptorChain` | `class InterceptorChain` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/InterceptorChain.java` |
| `Intercepts` | `@interface Intercepts` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Intercepts.java` |
| `Invocation` | `class Invocation` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Invocation.java` |
| `Plugin` | `class Plugin implements InvocationHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Plugin.java` |
| `PluginException` | `class PluginException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/PluginException.java` |
| `Signature` | `@interface Signature` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Signature.java` |

### `org.apache.ibatis.reflection`

Utilidades de reflexión: `Reflector`, `MetaClass`, `MetaObject`, nombres de parámetros, resolución de tipos genéricos. Ver [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `ArrayUtil` | `class ArrayUtil` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ArrayUtil.java` |
| `DefaultReflectorFactory` | `class DefaultReflectorFactory implements ReflectorFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/DefaultReflectorFactory.java` |
| `ExceptionUtil` | `class ExceptionUtil` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ExceptionUtil.java` |
| `Jdk` | `class Jdk` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Jdk.java` |
| `MetaClass` | `class MetaClass` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/MetaClass.java` |
| `MetaObject` | `class MetaObject` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/MetaObject.java` |
| `OptionalUtil` | `abstract class OptionalUtil` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/OptionalUtil.java` |
| `ParamNameResolver` | `class ParamNameResolver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java` |
| `ParamNameUtil` | `class ParamNameUtil` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameUtil.java` |
| `ReflectionException` | `class ReflectionException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ReflectionException.java` |
| `Reflector` | `class Reflector` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java` |
| `ReflectorFactory` | `interface ReflectorFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ReflectorFactory.java` |
| `SystemMetaObject` | `final class SystemMetaObject` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/SystemMetaObject.java` |
| `TypeParameterResolver` | `class TypeParameterResolver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/TypeParameterResolver.java` |

### `org.apache.ibatis.reflection.factory`

Fábrica de objetos. Ver [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `DefaultObjectFactory` | `class DefaultObjectFactory implements ObjectFactory, Serializable` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/factory/DefaultObjectFactory.java` |
| `ObjectFactory` | `interface ObjectFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/factory/ObjectFactory.java` |

### `org.apache.ibatis.reflection.invoker`

Invokers de métodos y campos (el `package-info` lo describe como "Unused."). Ver [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `AmbiguousMethodInvoker` | `class AmbiguousMethodInvoker extends MethodInvoker` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/AmbiguousMethodInvoker.java` |
| `GetFieldInvoker` | `class GetFieldInvoker implements Invoker` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/GetFieldInvoker.java` |
| `Invoker` | `interface Invoker` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/Invoker.java` |
| `MethodInvoker` | `class MethodInvoker implements Invoker` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/MethodInvoker.java` |
| `SetFieldInvoker` | `class SetFieldInvoker implements Invoker` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/SetFieldInvoker.java` |

### `org.apache.ibatis.reflection.property`

Herramientas para leer y escribir propiedades. Ver [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `PropertyCopier` | `final class PropertyCopier` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/property/PropertyCopier.java` |
| `PropertyNamer` | `final class PropertyNamer` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/property/PropertyNamer.java` |
| `PropertyTokenizer` | `class PropertyTokenizer implements Iterator<PropertyTokenizer>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/property/PropertyTokenizer.java` |

### `org.apache.ibatis.reflection.wrapper`

Object wrappers (bean, map, colección). Ver [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `BaseWrapper` | `abstract class BaseWrapper implements ObjectWrapper` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/BaseWrapper.java` |
| `BeanWrapper` | `class BeanWrapper extends BaseWrapper` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/BeanWrapper.java` |
| `CollectionWrapper` | `class CollectionWrapper implements ObjectWrapper` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/CollectionWrapper.java` |
| `DefaultObjectWrapperFactory` | `class DefaultObjectWrapperFactory implements ObjectWrapperFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/DefaultObjectWrapperFactory.java` |
| `MapWrapper` | `class MapWrapper extends BaseWrapper` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/MapWrapper.java` |
| `ObjectWrapper` | `interface ObjectWrapper` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/ObjectWrapper.java` |
| `ObjectWrapperFactory` | `interface ObjectWrapperFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/ObjectWrapperFactory.java` |

### `org.apache.ibatis.scripting`

Contrato `LanguageDriver` y su registro. Ver [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `LanguageDriver` | `interface LanguageDriver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/LanguageDriver.java` |
| `LanguageDriverRegistry` | `class LanguageDriverRegistry` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/LanguageDriverRegistry.java` |
| `ScriptingException` | `class ScriptingException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/ScriptingException.java` |

### `org.apache.ibatis.scripting.defaults`

Lenguaje "raw" y `DefaultParameterHandler`. Ver [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)); [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `DefaultParameterHandler` | `class DefaultParameterHandler implements ParameterHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/DefaultParameterHandler.java` |
| `RawLanguageDriver` | `class RawLanguageDriver extends XMLLanguageDriver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/RawLanguageDriver.java` |
| `RawSqlSource` | `class RawSqlSource implements SqlSource` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/RawSqlSource.java` |

### `org.apache.ibatis.scripting.xmltags`

Lenguaje XML por defecto: nodos de SQL dinámico y OGNL. Ver [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `ChooseSqlNode` | `class ChooseSqlNode implements SqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/ChooseSqlNode.java` |
| `DynamicContext` | `class DynamicContext` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/DynamicContext.java` |
| `DynamicSqlSource` | `class DynamicSqlSource implements SqlSource` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/DynamicSqlSource.java` |
| `ExpressionEvaluator` | `class ExpressionEvaluator` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/ExpressionEvaluator.java` |
| `ForEachSqlNode` | `class ForEachSqlNode implements SqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/ForEachSqlNode.java` |
| `IfSqlNode` | `class IfSqlNode implements SqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/IfSqlNode.java` |
| `MixedSqlNode` | `class MixedSqlNode implements SqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/MixedSqlNode.java` |
| `OgnlCache` | `final class OgnlCache` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/OgnlCache.java` |
| `OgnlClassResolver` | `class OgnlClassResolver extends DefaultClassResolver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/OgnlClassResolver.java` |
| `OgnlMemberAccess` | `class OgnlMemberAccess implements MemberAccess` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/OgnlMemberAccess.java` |
| `SetSqlNode` | `class SetSqlNode extends TrimSqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/SetSqlNode.java` |
| `SqlNode` | `interface SqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/SqlNode.java` |
| `StaticTextSqlNode` | `class StaticTextSqlNode implements SqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/StaticTextSqlNode.java` |
| `TextSqlNode` | `class TextSqlNode implements SqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/TextSqlNode.java` |
| `TrimSqlNode` | `class TrimSqlNode implements SqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/TrimSqlNode.java` |
| `VarDeclSqlNode` | `class VarDeclSqlNode implements SqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/VarDeclSqlNode.java` |
| `WhereSqlNode` | `class WhereSqlNode extends TrimSqlNode` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/WhereSqlNode.java` |
| `XMLLanguageDriver` | `class XMLLanguageDriver implements LanguageDriver` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLLanguageDriver.java` |
| `XMLScriptBuilder` | `class XMLScriptBuilder extends BaseBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLScriptBuilder.java` |

### `org.apache.ibatis.session`

API pública: `SqlSession`, `SqlSessionFactory`, `Configuration`, enums de sesión. Ver [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `AutoMappingBehavior` | `enum AutoMappingBehavior` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/AutoMappingBehavior.java` |
| `AutoMappingUnknownColumnBehavior` | `enum AutoMappingUnknownColumnBehavior` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/AutoMappingUnknownColumnBehavior.java` |
| `Configuration` | `class Configuration` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` |
| `ExecutorType` | `enum ExecutorType` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/ExecutorType.java` |
| `LocalCacheScope` | `enum LocalCacheScope` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/LocalCacheScope.java` |
| `ResultContext` | `interface ResultContext<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/ResultContext.java` |
| `ResultHandler` | `interface ResultHandler<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/ResultHandler.java` |
| `RowBounds` | `class RowBounds` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/RowBounds.java` |
| `SqlSession` | `interface SqlSession extends Closeable` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSession.java` |
| `SqlSessionException` | `class SqlSessionException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionException.java` |
| `SqlSessionFactory` | `interface SqlSessionFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionFactory.java` |
| `SqlSessionFactoryBuilder` | `class SqlSessionFactoryBuilder` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionFactoryBuilder.java` |
| `SqlSessionManager` | `class SqlSessionManager implements SqlSessionFactory, SqlSession` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionManager.java` |
| `TransactionIsolationLevel` | `enum TransactionIsolationLevel` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/TransactionIsolationLevel.java` |

### `org.apache.ibatis.session.defaults`

Implementación por defecto de `SqlSession` y su fábrica. Ver [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `DefaultSqlSession` | `class DefaultSqlSession implements SqlSession` | `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java` |
| `DefaultSqlSessionFactory` | `class DefaultSqlSessionFactory implements SqlSessionFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSessionFactory.java` |

### `org.apache.ibatis.transaction`

Contrato `Transaction` y `TransactionFactory`. Ver [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Transaction` | `interface Transaction` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/Transaction.java` |
| `TransactionException` | `class TransactionException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/TransactionException.java` |
| `TransactionFactory` | `interface TransactionFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/TransactionFactory.java` |

### `org.apache.ibatis.transaction.jdbc`

Transacción JDBC. Ver [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `JdbcTransaction` | `class JdbcTransaction implements Transaction` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java` |
| `JdbcTransactionFactory` | `class JdbcTransactionFactory implements TransactionFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransactionFactory.java` |

### `org.apache.ibatis.transaction.managed`

Transacción gestionada externamente. Ver [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `ManagedTransaction` | `class ManagedTransaction implements Transaction` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransaction.java` |
| `ManagedTransactionFactory` | `class ManagedTransactionFactory implements TransactionFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransactionFactory.java` |

### `org.apache.ibatis.type`

Type handlers, registros de handlers y alias, `JdbcType`. Ver [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)).

| Tipo | Declaración | Fichero |
|---|---|---|
| `Alias` | `@interface Alias` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/Alias.java` |
| `ArrayTypeHandler` | `class ArrayTypeHandler extends BaseTypeHandler<Object>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ArrayTypeHandler.java` |
| `BaseTypeHandler` | `abstract class BaseTypeHandler<T> implements TypeHandler<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BaseTypeHandler.java` |
| `BigDecimalTypeHandler` | `class BigDecimalTypeHandler extends BaseTypeHandler<BigDecimal>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BigDecimalTypeHandler.java` |
| `BigIntegerTypeHandler` | `class BigIntegerTypeHandler extends BaseTypeHandler<BigInteger>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BigIntegerTypeHandler.java` |
| `BlobByteObjectArrayTypeHandler` | `class BlobByteObjectArrayTypeHandler extends BaseTypeHandler<Byte[]>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BlobByteObjectArrayTypeHandler.java` |
| `BlobInputStreamTypeHandler` | `class BlobInputStreamTypeHandler extends BaseTypeHandler<InputStream>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BlobInputStreamTypeHandler.java` |
| `BlobTypeHandler` | `class BlobTypeHandler extends BaseTypeHandler<byte[]>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BlobTypeHandler.java` |
| `BooleanTypeHandler` | `class BooleanTypeHandler extends BaseTypeHandler<Boolean>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/BooleanTypeHandler.java` |
| `ByteArrayTypeHandler` | `class ByteArrayTypeHandler extends BaseTypeHandler<byte[]>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ByteArrayTypeHandler.java` |
| `ByteArrayUtils` | `class ByteArrayUtils` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ByteArrayUtils.java` |
| `ByteObjectArrayTypeHandler` | `class ByteObjectArrayTypeHandler extends BaseTypeHandler<Byte[]>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ByteObjectArrayTypeHandler.java` |
| `ByteTypeHandler` | `class ByteTypeHandler extends BaseTypeHandler<Byte>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ByteTypeHandler.java` |
| `CharacterTypeHandler` | `class CharacterTypeHandler extends BaseTypeHandler<Character>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/CharacterTypeHandler.java` |
| `ClobReaderTypeHandler` | `class ClobReaderTypeHandler extends BaseTypeHandler<Reader>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ClobReaderTypeHandler.java` |
| `ClobTypeHandler` | `class ClobTypeHandler extends BaseTypeHandler<String>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ClobTypeHandler.java` |
| `ConflictedTypeHandler` | `class ConflictedTypeHandler implements TypeHandler<Object>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ConflictedTypeHandler.java` |
| `DateOnlyTypeHandler` | `class DateOnlyTypeHandler extends BaseTypeHandler<Date>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/DateOnlyTypeHandler.java` |
| `DateTypeHandler` | `class DateTypeHandler extends BaseTypeHandler<Date>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/DateTypeHandler.java` |
| `DoubleTypeHandler` | `class DoubleTypeHandler extends BaseTypeHandler<Double>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/DoubleTypeHandler.java` |
| `EnumOrdinalTypeHandler` | `class EnumOrdinalTypeHandler<E extends Enum<E>> extends BaseTypeHandler<E>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/EnumOrdinalTypeHandler.java` |
| `EnumTypeHandler` | `class EnumTypeHandler<E extends Enum<E>> extends BaseTypeHandler<E>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/EnumTypeHandler.java` |
| `FloatTypeHandler` | `class FloatTypeHandler extends BaseTypeHandler<Float>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/FloatTypeHandler.java` |
| `InstantTypeHandler` | `class InstantTypeHandler extends BaseTypeHandler<Instant>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/InstantTypeHandler.java` |
| `IntegerTypeHandler` | `class IntegerTypeHandler extends BaseTypeHandler<Integer>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/IntegerTypeHandler.java` |
| `JapaneseDateTypeHandler` | `class JapaneseDateTypeHandler extends BaseTypeHandler<JapaneseDate>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/JapaneseDateTypeHandler.java` |
| `JdbcType` | `enum JdbcType` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/JdbcType.java` |
| `LocalDateTimeTypeHandler` | `class LocalDateTimeTypeHandler extends BaseTypeHandler<LocalDateTime>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/LocalDateTimeTypeHandler.java` |
| `LocalDateTypeHandler` | `class LocalDateTypeHandler extends BaseTypeHandler<LocalDate>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/LocalDateTypeHandler.java` |
| `LocalTimeTypeHandler` | `class LocalTimeTypeHandler extends BaseTypeHandler<LocalTime>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/LocalTimeTypeHandler.java` |
| `LongTypeHandler` | `class LongTypeHandler extends BaseTypeHandler<Long>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/LongTypeHandler.java` |
| `MappedJdbcTypes` | `@interface MappedJdbcTypes` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/MappedJdbcTypes.java` |
| `MappedTypes` | `@interface MappedTypes` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/MappedTypes.java` |
| `MonthTypeHandler` | `class MonthTypeHandler extends BaseTypeHandler<Month>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/MonthTypeHandler.java` |
| `NClobTypeHandler` | `class NClobTypeHandler extends BaseTypeHandler<String>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/NClobTypeHandler.java` |
| `NStringTypeHandler` | `class NStringTypeHandler extends BaseTypeHandler<String>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/NStringTypeHandler.java` |
| `ObjectTypeHandler` | `class ObjectTypeHandler extends BaseTypeHandler<Object>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ObjectTypeHandler.java` |
| `OffsetDateTimeTypeHandler` | `class OffsetDateTimeTypeHandler extends BaseTypeHandler<OffsetDateTime>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/OffsetDateTimeTypeHandler.java` |
| `OffsetTimeTypeHandler` | `class OffsetTimeTypeHandler extends BaseTypeHandler<OffsetTime>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/OffsetTimeTypeHandler.java` |
| `ShortTypeHandler` | `class ShortTypeHandler extends BaseTypeHandler<Short>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ShortTypeHandler.java` |
| `SimpleTypeRegistry` | `class SimpleTypeRegistry` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/SimpleTypeRegistry.java` |
| `SqlDateTypeHandler` | `class SqlDateTypeHandler extends BaseTypeHandler<Date>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/SqlDateTypeHandler.java` |
| `SqlTimeTypeHandler` | `class SqlTimeTypeHandler extends BaseTypeHandler<Time>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/SqlTimeTypeHandler.java` |
| `SqlTimestampTypeHandler` | `class SqlTimestampTypeHandler extends BaseTypeHandler<Timestamp>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/SqlTimestampTypeHandler.java` |
| `SqlxmlTypeHandler` | `class SqlxmlTypeHandler extends BaseTypeHandler<String>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/SqlxmlTypeHandler.java` |
| `StringTypeHandler` | `class StringTypeHandler extends BaseTypeHandler<String>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/StringTypeHandler.java` |
| `TimeOnlyTypeHandler` | `class TimeOnlyTypeHandler extends BaseTypeHandler<Date>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TimeOnlyTypeHandler.java` |
| `TypeAliasRegistry` | `class TypeAliasRegistry` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeAliasRegistry.java` |
| `TypeException` | `class TypeException extends PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeException.java` |
| `TypeHandler` | `interface TypeHandler<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandler.java` |
| `TypeHandlerRegistry` | `final class TypeHandlerRegistry` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java` |
| `TypeReference` | `abstract class TypeReference<T>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeReference.java` |
| `UnknownTypeHandler` | `class UnknownTypeHandler extends BaseTypeHandler<Object>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/UnknownTypeHandler.java` |
| `YearMonthTypeHandler` | `class YearMonthTypeHandler extends BaseTypeHandler<YearMonth>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/YearMonthTypeHandler.java` |
| `YearTypeHandler` | `class YearTypeHandler extends BaseTypeHandler<Year>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/YearTypeHandler.java` |
| `ZonedDateTimeTypeHandler` | `class ZonedDateTimeTypeHandler extends BaseTypeHandler<ZonedDateTime>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/ZonedDateTimeTypeHandler.java` |

## Recursos

| Fichero | Contenido |
|---|---|
| `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-3-config.dtd` | DTD de `mybatis-config.xml` |
| `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-3-mapper.dtd` | DTD de los mapper XML |
| `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-config.xsd` | XSD equivalente de configuración |
| `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/resources/org/apache/ibatis/builder/xml/mybatis-mapper.xsd` | XSD equivalente de mapper |

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — cómo se relacionan estos paquetes en el flujo principal
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — settings y alias que referencian muchas de estas clases
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — el paquete con más subpaquetes
- [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) — el paquete con más tipos
- [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) — artículo del subsistema que remite a esta página
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — artículo del subsistema que remite a esta página
- [[utilidades-jdbc|Utilidades JDBC (SQL, ScriptRunner, SqlRunner)]] ([Utilidades JDBC (SQL, ScriptRunner, SqlRunner)](../concepts/utilidades-jdbc.md)) — artículo del subsistema que remite a esta página
- [[mybatis-historial-de-cambios|Historial de cambios de MyBatis]] ([Historial de cambios de MyBatis](../references/mybatis-historial-de-cambios.md)) — qué rutas han cambiado en cada delta ingerido

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; se citan todos los ficheros `.java` de `src/main/java` (salvo los `package-info.java`, usados solo para la descripción de cada paquete) y los cuatro ficheros de `src/main/resources`
- [Collection: mybatis @ 860c800740dd (delta)](../../raw/repos/2026-12-22-mybatis-0002-860c800740dd.md) — manifiesto delta `71f98d09d59f..860c800740dd`; ficheros citados: `cache/decorators/LruCache.java`, `session/defaults/DefaultSqlSession.java` (declaraciones sin cambios)
