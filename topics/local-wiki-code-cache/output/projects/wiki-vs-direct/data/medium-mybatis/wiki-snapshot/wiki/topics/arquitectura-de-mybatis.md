---
title: "Arquitectura de MyBatis"
category: topic
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
  - raw/repos/2026-12-22-mybatis-0002-860c800740dd.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, arquitectura, flujo-de-ejecucion, sqlsession, executor]
aliases: [arquitectura general de MyBatis, flujo principal de MyBatis, MyBatis 3]
confidence: medium-high
volatility: warm
summary: "Visión general del código de MyBatis 3 en este repositorio: las dos fases (construcción de la Configuration y ejecución de statements), las capas por las que pasa una llamada a un mapper y el artículo que documenta cada subsistema."
---

# Arquitectura de MyBatis

> MyBatis es un *data mapper*: asocia métodos de interfaces Java (mappers) con sentencias SQL declaradas en XML o en anotaciones, y convierte parámetros y filas mediante type handlers y result maps. El código se organiza en dos fases —**construcción**, que produce un objeto `Configuration` inmutable en la práctica, y **ejecución**, que parte de un `SqlSession`— y en una cadena de capas con una responsabilidad cada una. Este artículo recorre el flujo principal y remite al artículo de cada mecanismo.

## Fase 1: construcción

1. `SqlSessionFactoryBuilder.build(...)` recibe un `Reader` o `InputStream` (más, opcionalmente, un entorno y unas `Properties`), crea un `XMLConfigBuilder`, llama a `parse()` y construye un `DefaultSqlSessionFactory` con la `Configuration` resultante. Cualquier excepción se envuelve con el mensaje `"Error building SqlSession."`; al terminar se reinicia el `ErrorContext` y se cierra el flujo de entrada (los errores de cierre se ignoran). También existe `build(Configuration)` para una configuración creada por código. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionFactoryBuilder.java`
2. `XMLConfigBuilder` procesa `mybatis-config.xml` en un orden fijo (properties, settings, alias, plugins, fábricas, entornos, databaseIdProvider, type handlers, mappers). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java` El detalle de settings, valores por defecto y validaciones está en [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)).
3. Cada mapper se incorpora por XML (`XMLMapperBuilder`) o por interfaz (`MapperRegistry.addMapper`, que dispara el parseo de anotaciones). Ambas vías terminan registrando en `Configuration` objetos del modelo: `MappedStatement`, `ResultMap`, `ParameterMap`, `Cache` y `KeyGenerator`. Ver [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)), [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) y [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)).
4. El texto SQL de cada statement se convierte en un `SqlSource` mediante un `LanguageDriver` (por defecto `XMLLanguageDriver`). Ver [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) y [[parseo-de-tokens-y-xpath|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md)).

`Configuration` es el objeto central: guarda los settings, los registros (`MapperRegistry`, `TypeHandlerRegistry`, `TypeAliasRegistry`, `LanguageDriverRegistry`, `InterceptorChain`), los mapas de statements, result maps, cachés y generadores de claves, y actúa como fábrica de los objetos de ejecución (`newExecutor`, `newStatementHandler`, `newParameterHandler`, `newResultSetHandler`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

Los elementos que referencian algo aún no cargado (un result map de otro mapper, un cache-ref, un statement, un método anotado) quedan en colas de pendientes dentro de `Configuration` y se reintentan más tarde; la primera consulta de un statement con validación fuerza su resolución (`buildAllStatements`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

## Fase 2: ejecución

### Apertura de sesión

`DefaultSqlSessionFactory.openSession(...)` tiene dos caminos. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSessionFactory.java`

- **Desde el DataSource** (`openSessionFromDataSource`): obtiene el `TransactionFactory` del `Environment` —o un `ManagedTransactionFactory` nuevo si no hay entorno o el entorno no tiene fábrica—, crea la transacción con `newTransaction(dataSource, level, autoCommit)`, pide el executor a `configuration.newExecutor(tx, execType)` y crea un `DefaultSqlSession`. Las sobrecargas sin argumento de autocommit usan `autoCommit = false`, y las que no indican tipo de executor usan `configuration.getDefaultExecutorType()`. Si algo falla, cierra la transacción (por si ya se había obtenido conexión) y lanza la excepción envuelta con `"Error opening session.  Cause: ..."`.
- **Desde una conexión dada** (`openSessionFromConnection`): lee `connection.getAutoCommit()`; si esa llamada lanza `SQLException` asume `autoCommit = true`. La transacción se crea con `newTransaction(connection)`.

`newExecutor` elige `BatchExecutor`, `ReuseExecutor` o `SimpleExecutor` según el `ExecutorType`, lo envuelve en `CachingExecutor` si `cacheEnabled` es `true` y aplica los plugins. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` Ver [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)), [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)) y [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)).

### Recorrido de una llamada a un mapper

| # | Capa | Qué hace | Artículo |
|---|---|---|---|
| 1 | `MapperProxy` | Proxy dinámico de la interfaz mapper. Los métodos de `Object` se invocan sobre el propio proxy handler; el resto se resuelve con un invoker cacheado por método. | [[mapper-proxy-y-binding\|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) |
| 2 | `MapperMethod` | Según el tipo de comando (`INSERT`, `UPDATE`, `DELETE`, `SELECT`, `FLUSH`) y el tipo de retorno del método, llama al método adecuado de `SqlSession`. | ídem |
| 3 | `DefaultSqlSession` | Busca el `MappedStatement` por id, envuelve colecciones y arrays del parámetro y delega en el `Executor`. Lleva la marca `dirty`. | [[sqlsession-y-ciclo-de-vida\|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) |
| 4 | `CachingExecutor` | Caché de segundo nivel por namespace, transaccional. | [[cache\|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) |
| 5 | `BaseExecutor` y subclases | Caché local de sesión, cargas diferidas, gestión de la transacción y de los `Statement`. | [[executors\|Executors]] ([Executors](../concepts/executors.md)) |
| 6 | `StatementHandler` | Prepara el `Statement` JDBC, aplica timeout y fetch size, y lo ejecuta. | [[statement-handlers-y-parametros\|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) |
| 7 | `ParameterHandler` | Asigna los parámetros `#{...}` usando type handlers. | ídem y [[type-handlers\|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) |
| 8 | `ResultSetHandler` | Convierte las filas en objetos según los result maps. | [[mapeo-de-resultados\|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) |

Puntos concretos de ese recorrido, leídos del código:

- **Proxy.** `MapperRegistry.getMapper` lanza `BindingException("Type <tipo> is not known to the MapperRegistry.")` si la interfaz no está registrada. `MapperProxy.invoke` desenvuelve las excepciones con `ExceptionUtil.unwrapThrowable`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperProxy.java`
- **Despacho.** En un `SELECT`, `MapperMethod.execute` comprueba por este orden: retorno `void` con `ResultHandler`, retorno múltiple, retorno `Map` (con `@MapKey`), retorno `Cursor`, y en otro caso `selectOne` (envolviendo en `Optional` cuando procede). Si el resultado es `null` y el método devuelve un primitivo distinto de `void`, lanza `BindingException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java`
- **Sesión.** `selectOne` se implementa sobre `selectList`: devuelve `null` con cero resultados y, en otro caso, el primer elemento de la lista, aunque haya varios (ya no lanza `TooManyResultsException`). `update` (en el que delegan insert y delete) marca la sesión como `dirty`; un select solo la marca si el statement es `dirtySelect`. `commit(force)` y `close()` solo piden commit/rollback real cuando `(!autoCommit && dirty) || force`. Los errores se envuelven con `"Error querying database.  Cause: ..."`, `"Error updating database.  Cause: ..."` o `"Error committing transaction.  Cause: ..."`. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java`
- **Segundo nivel.** `CachingExecutor.query` solo consulta la caché del namespace si el statement tiene caché, `useCache` es `true` y no se pasó `ResultHandler`; antes vacía la caché si el statement lo requiere. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java`
- **Primer nivel.** `BaseExecutor.query` lanza `ExecutorException("Executor was closed.")` si el executor está cerrado; limpia la caché local cuando `queryStack == 0` y el statement exige flush; consulta la caché local solo si no hay `ResultHandler`; y al volver al nivel 0 ejecuta las cargas diferidas y, con `localCacheScope = STATEMENT`, vuelve a limpiar la caché local. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`
- **Statement.** `SimpleExecutor.doQuery` crea un `StatementHandler` nuevo, lo prepara con el timeout de la transacción, lo parametriza, ejecuta y cierra el `Statement` en un `finally`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` `RoutingStatementHandler` elige el handler real por `StatementType`: `STATEMENT` → `SimpleStatementHandler`, `PREPARED` → `PreparedStatementHandler`, `CALLABLE` → `CallableStatementHandler`; otro valor lanza `ExecutorException("Unknown statement type: ...")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/RoutingStatementHandler.java`

### Puntos de extensión

Cuatro tipos de objeto pasan por `InterceptorChain.pluginAll` al crearse en `Configuration`: `Executor`, `StatementHandler`, `ParameterHandler` y `ResultSetHandler`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` Ver [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)). El resto de la extensibilidad va por interfaces sustituibles desde la configuración: `ObjectFactory`, `ObjectWrapperFactory`, `ReflectorFactory`, `ProxyFactory`, `LanguageDriver`, `TypeHandler`, `Cache`, `TransactionFactory`, `DataSourceFactory`, `DatabaseIdProvider`, `Log` y `VFS`.

## Excepciones

Las excepciones propias de MyBatis son de tipo runtime y comparten raíz: `PersistenceException` extiende `IbatisException` (marcada `@Deprecated`), que extiende `RuntimeException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/PersistenceException.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/IbatisException.java` `TooManyResultsException` extiende `PersistenceException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/TooManyResultsException.java` Desde el commit `860c800740dd` ningún código de `src/main` la lanza: `DefaultSqlSession.selectOne`, que era su único uso, devuelve ahora la primera fila. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java` Las capas de sesión no propagan las excepciones tal cual: las pasan por `ExceptionFactory.wrapException(message, e)`, que devuelve una `PersistenceException` cuyo mensaje es el `ErrorContext` del hilo (recurso, actividad, objeto, SQL) con ese mensaje y la causa añadidos. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/ExceptionFactory.java` Cada subsistema define su propia subclase (por ejemplo `BindingException`, `BuilderException`, `ExecutorException`, `CacheException`, `DataSourceException`, `LogException`); sus declaraciones están en el [[mybatis-mapa-de-paquetes-y-clases|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)).

## Subsistemas de apoyo

| Subsistema | Papel | Artículo |
|---|---|---|
| Reflexión | Acceso a propiedades por nombre (`MetaObject`), creación de objetos, nombres de parámetros | [[reflexion-y-metaobject\|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) |
| Type handlers | Conversión Java ↔ JDBC y alias de tipos | [[type-handlers\|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) |
| Generación de claves | Claves autogeneradas y `<selectKey>` | [[generacion-de-claves\|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)) |
| Carga perezosa | Proxies que cargan asociaciones bajo demanda | [[carga-perezosa\|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)) |
| Cursores | Iteración perezosa sobre el result set | [[cursores\|Cursores]] ([Cursores](../concepts/cursores.md)) |
| Logging | Adaptadores de log y proxies JDBC que registran SQL | [[logging\|Logging]] ([Logging](../concepts/logging.md)) |
| IO | Carga de recursos, classloaders y escaneo de paquetes | [[io-recursos-y-vfs\|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)) |
| Utilidades JDBC | Constructor de SQL, ejecución de scripts | [[utilidades-jdbc\|Utilidades JDBC (SQL, ScriptRunner, SqlRunner)]] ([Utilidades JDBC (SQL, ScriptRunner, SqlRunner)](../concepts/utilidades-jdbc.md)) |

## See Also

- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — settings, valores por defecto y reglas de validación
- [[mybatis-mapa-de-paquetes-y-clases|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)) — dónde vive cada clase
- [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) — punto de entrada de la fase de ejecución
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — núcleo de la ejecución
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — núcleo de la fase de construcción
- [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) — artículo del subsistema que remite a esta página
- [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)) — artículo del subsistema que remite a esta página
- [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)) — artículo del subsistema que remite a esta página
- [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)) — artículo del subsistema que remite a esta página
- [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)) — artículo del subsistema que remite a esta página
- [[io-recursos-y-vfs|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)) — artículo del subsistema que remite a esta página
- [[logging|Logging]] ([Logging](../concepts/logging.md)) — artículo del subsistema que remite a esta página
- [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) — artículo del subsistema que remite a esta página
- [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) — artículo del subsistema que remite a esta página
- [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) — artículo del subsistema que remite a esta página
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — artículo del subsistema que remite a esta página
- [[parseo-de-tokens-y-xpath|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md)) — artículo del subsistema que remite a esta página
- [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)) — artículo del subsistema que remite a esta página
- [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) — artículo del subsistema que remite a esta página
- [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) — artículo del subsistema que remite a esta página
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — artículo del subsistema que remite a esta página
- [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)) — artículo del subsistema que remite a esta página
- [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) — artículo del subsistema que remite a esta página
- [[utilidades-jdbc|Utilidades JDBC (SQL, ScriptRunner, SqlRunner)]] ([Utilidades JDBC (SQL, ScriptRunner, SqlRunner)](../concepts/utilidades-jdbc.md)) — artículo del subsistema que remite a esta página
- [[mybatis-historial-de-cambios|Historial de cambios de MyBatis]] ([Historial de cambios de MyBatis](../references/mybatis-historial-de-cambios.md)) — registro de cambios de comportamiento entre commits ingeridos

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: `session/SqlSessionFactoryBuilder.java`, `session/Configuration.java`, `session/defaults/DefaultSqlSessionFactory.java`, `session/defaults/DefaultSqlSession.java`, `binding/MapperRegistry.java`, `binding/MapperProxy.java`, `binding/MapperMethod.java`, `executor/CachingExecutor.java`, `executor/BaseExecutor.java`, `executor/SimpleExecutor.java`, `executor/statement/RoutingStatementHandler.java`, `builder/xml/XMLConfigBuilder.java`, `exceptions/ExceptionFactory.java`, `exceptions/PersistenceException.java`, `exceptions/IbatisException.java`, `exceptions/TooManyResultsException.java`
- [Collection: mybatis @ 860c800740dd (delta)](../../raw/repos/2026-12-22-mybatis-0002-860c800740dd.md) — manifiesto delta `71f98d09d59f..860c800740dd`; ficheros citados: `session/defaults/DefaultSqlSession.java`
