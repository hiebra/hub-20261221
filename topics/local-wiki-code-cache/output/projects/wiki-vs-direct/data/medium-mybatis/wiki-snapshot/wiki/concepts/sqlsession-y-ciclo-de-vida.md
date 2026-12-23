---
title: "SqlSession y su ciclo de vida"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
  - raw/repos/2026-12-22-mybatis-0002-860c800740dd.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, sqlsession, session, sqlsessionfactory, executor-type, rowbounds]
aliases: [SqlSession, SqlSessionFactory, SqlSessionFactoryBuilder, DefaultSqlSessionFactory, DefaultSqlSession, SqlSessionManager, ExecutorType, RowBounds, ResultHandler, ResultContext, LocalCacheScope, AutoMappingBehavior, AutoMappingUnknownColumnBehavior, TransactionIsolationLevel, SqlSessionException, org.apache.ibatis.session]
confidence: medium-high
volatility: warm
summary: "El paquete session es la API pública de MyBatis: SqlSessionFactoryBuilder parsea la configuración y crea un DefaultSqlSessionFactory, que abre DefaultSqlSession (no thread-safe) combinando Transaction + Executor. Documenta las sobrecargas de openSession, la regla exacta de commit/rollback (flag dirty, autoCommit, force), SqlSessionManager con sesión por hilo, y los enums y tipos auxiliares (ExecutorType, RowBounds, ResultHandler, niveles de aislamiento)."
---

# SqlSession y su ciclo de vida

> `org.apache.ibatis.session` ("Base package. Contains the SqlSession") es la fachada con la que trabaja el código de aplicación. El recorrido es: `SqlSessionFactoryBuilder` → `SqlSessionFactory` → `SqlSession` → cierre. La implementación por defecto (`session/defaults`) es fina: `DefaultSqlSession` solo localiza el `MappedStatement`, lleva un flag `dirty` y delega en un `Executor`. Las reglas que importan están en cómo se abre la sesión (transacción, tipo de executor, autocommit) y en cuándo un `commit()`/`rollback()`/`close()` llega realmente a la conexión.

## Mapa del paquete

| Tipo | Clase | Papel | Cita |
|---|---|---|---|
| Clase | `SqlSessionFactoryBuilder` | Construye un `SqlSessionFactory` desde XML (`Reader`/`InputStream`) o desde una `Configuration` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionFactoryBuilder.java` |
| Interfaz | `SqlSessionFactory` | 8 sobrecargas de `openSession` + `getConfiguration()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionFactory.java` |
| Clase | `DefaultSqlSessionFactory` | Implementación única de la fábrica en este paquete | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSessionFactory.java` |
| Interfaz | `SqlSession` | API de ejecución; extiende `Closeable` y redeclara `close()` sin excepción comprobada | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSession.java` |
| Clase | `DefaultSqlSession` | Implementación por defecto; su javadoc indica que no es thread-safe | `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java` |
| Clase | `SqlSessionManager` | Es a la vez `SqlSessionFactory` y `SqlSession`; sesión por hilo con `ThreadLocal` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionManager.java` |
| Clase | `Configuration` | Estado global; aquí solo interesa `newExecutor` y la delegación de mappers | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` |
| Clase | `RowBounds` | Paginación en memoria: `offset` y `limit` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/RowBounds.java` |
| Interfaces | `ResultHandler<T>`, `ResultContext<T>` | Procesamiento fila a fila | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/ResultHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/ResultContext.java` |
| Enums | `ExecutorType`, `LocalCacheScope`, `AutoMappingBehavior`, `AutoMappingUnknownColumnBehavior`, `TransactionIsolationLevel` | Valores de configuración | ver sección de enums |
| Excepción | `SqlSessionException` | Extiende `PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionException.java` |

Los settings de `Configuration` y sus valores por defecto están en [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)).

## `SqlSessionFactoryBuilder`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionFactoryBuilder.java`

- Hay cuatro sobrecargas con `Reader` y cuatro con `InputStream`: `(fuente)`, `(fuente, String environment)`, `(fuente, Properties properties)` y `(fuente, environment, properties)`. Las tres primeras delegan en la cuarta pasando `null` en lo que falta.
- La sobrecarga completa crea `new XMLConfigBuilder(fuente, environment, properties)`, llama a `parser.parse()` y pasa la `Configuration` resultante a `build(Configuration)` (ver [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md))).
- Cualquier `Exception` se envuelve con `ExceptionFactory.wrapException("Error building SqlSession.", e)`.
- En el `finally`: `ErrorContext.instance().reset()` y cierre de la fuente si no es `null`; la `IOException` del cierre se ignora ("Prefer previous error"). El builder **siempre cierra** el `Reader`/`InputStream` recibido, haya ido bien o mal.
- `build(Configuration config)` devuelve directamente `new DefaultSqlSessionFactory(config)`; es la vía para configurar por código sin XML.

`ExceptionFactory.wrapException(message, e)` devuelve una `PersistenceException` cuyo mensaje es `ErrorContext.instance().message(message).cause(e).toString()` y cuya causa es `e`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/ExceptionFactory.java`

## Apertura de sesiones: `DefaultSqlSessionFactory`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSessionFactory.java`

| Sobrecarga | ExecutorType | Nivel de aislamiento | autoCommit | Origen |
|---|---|---|---|---|
| `openSession()` | `configuration.getDefaultExecutorType()` | `null` | `false` | DataSource |
| `openSession(boolean autoCommit)` | por defecto | `null` | argumento | DataSource |
| `openSession(ExecutorType)` | argumento | `null` | `false` | DataSource |
| `openSession(TransactionIsolationLevel)` | por defecto | argumento | `false` | DataSource |
| `openSession(ExecutorType, TransactionIsolationLevel)` | argumento | argumento | `false` | DataSource |
| `openSession(ExecutorType, boolean autoCommit)` | argumento | `null` | argumento | DataSource |
| `openSession(Connection)` | por defecto | — | el de la conexión | Connection |
| `openSession(ExecutorType, Connection)` | argumento | — | el de la conexión | Connection |

El `defaultExecutorType` de `Configuration` se inicializa a `ExecutorType.SIMPLE`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

### Desde el `DataSource` (`openSessionFromDataSource`)

1. Lee `configuration.getEnvironment()`.
2. Elige la `TransactionFactory`: si el `Environment` es `null` o su `getTransactionFactory()` es `null`, usa `new ManagedTransactionFactory()`; si no, la del environment.
3. `tx = transactionFactory.newTransaction(environment.getDataSource(), level, autoCommit)`.
4. `executor = configuration.newExecutor(tx, execType)`.
5. `createSqlSession(configuration, executor, autoCommit)`, método `protected` que por defecto hace `new DefaultSqlSession(configuration, executor, autoCommit)`.

Si algo falla: `closeTransaction(tx)` (solo si `tx != null`; la `SQLException` de `tx.close()` se ignora), y se lanza `ExceptionFactory.wrapException("Error opening session.  Cause: " + e, e)`. En el `finally`, `ErrorContext.instance().reset()`.

Detalle observable: el fallback a `ManagedTransactionFactory` contempla un `environment == null`, pero el paso 3 llama a `environment.getDataSource()` sin comprobación; con environment nulo esa llamada produce un `NullPointerException`, que acaba envuelto como "Error opening session.".

### Desde una `Connection` (`openSessionFromConnection`)

1. `autoCommit = connection.getAutoCommit()`; si lanza `SQLException`, se asume `autoCommit = true` (comentario del código: "most poor drivers or databases won't support transactions").
2. Misma elección de `TransactionFactory`; `tx = transactionFactory.newTransaction(connection)`.
3. `configuration.newExecutor(tx, execType)` y `createSqlSession(...)`.

En error se lanza el mismo "Error opening session.  Cause: ..." pero aquí **no** se cierra la transacción. No hay sobrecarga que combine `Connection` con nivel de aislamiento.

Las transacciones se detallan en [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)).

### `Configuration.newExecutor`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

1. Si `executorType` es `null`, se usa `defaultExecutorType`.
2. `BATCH` → `new BatchExecutor(this, transaction)`; `REUSE` → `new ReuseExecutor(this, transaction)`; cualquier otro → `new SimpleExecutor(this, transaction)`.
3. Si `cacheEnabled` (campo inicializado a `true`), se envuelve: `new CachingExecutor(executor)`.
4. Se devuelve `interceptorChain.pluginAll(executor)`: los plugins envuelven al executor ya decorado.

`newExecutor(Transaction)` equivale a pasar `defaultExecutorType`. Ver [[executors|Executors]] ([Executors](../concepts/executors.md)), [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) y [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)).

## `DefaultSqlSession`

Estado: `configuration`, `executor`, `autoCommit` (los tres finales), `dirty` (empieza en `false`) y `cursorList` (se crea al registrar el primer cursor). El constructor de dos argumentos equivale a `autoCommit = false`. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java`

### Lecturas

`mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java`

| Método | Comportamiento |
|---|---|
| `selectList(statement[, parameter[, rowBounds]])` | Los valores omitidos son `null` y `RowBounds.DEFAULT`; llega al privado `selectList(statement, parameter, rowBounds, handler)` con `Executor.NO_RESULT_HANDLER` |
| `selectOne(statement[, parameter])` | Llama a `selectList(statement, parameter)`; lista vacía (`list.isEmpty()`) → `null`; en otro caso → `list.get(0)`, la primera fila, haya una o varias. No lanza excepción cuando hay más de un resultado |
| `selectMap(statement[, parameter], mapKey[, rowBounds])` | Ejecuta `selectList` y luego pasa cada elemento por un `DefaultMapResultHandler` (creado con `mapKey` y las fábricas `ObjectFactory`, `ObjectWrapperFactory`, `ReflectorFactory` de la configuración) usando un `DefaultResultContext`; devuelve `getMappedResults()` |
| `selectCursor(statement[, parameter[, rowBounds]])` | `executor.queryCursor(ms, wrapCollection(parameter), rowBounds)`; el cursor se añade a `cursorList` |
| `select(statement[, parameter[, rowBounds]], handler)` | Llama al `selectList` privado con el `ResultHandler` y descarta la lista devuelta |

- `Executor.NO_RESULT_HANDLER` es la constante `null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/Executor.java`
- `selectOne` carga la lista completa y se queda con el primer elemento: no hay límite de filas implícito, y las filas sobrantes se descartan en silencio. Qué fila es "la primera" depende del orden que devuelva la consulta.
- Hasta el commit `71f98d09d59f`, `selectOne` lanzaba `TooManyResultsException` con más de un resultado. Desde `860c800740dd` esa clase sigue existiendo en `org.apache.ibatis.exceptions`, pero ningún código de `src/main` la lanza.
- `selectMap` se construye sobre la lista ya materializada; el mapa se arma en la sesión, no en el executor.
- El núcleo común (`selectList` privado y `selectCursor`): obtiene `ms = configuration.getMappedStatement(statement)`, hace `dirty |= ms.isDirtySelect()` y llama al executor. Un select puede, por tanto, marcar la sesión como sucia si su statement está marcado como `dirtySelect`.
- Errores: cualquier `Exception` → `ExceptionFactory.wrapException("Error querying database.  Cause: " + e, e)`; `finally` → `ErrorContext.instance().reset()`. `selectOne` no añade ningún `try` propio: los únicos errores que salen de él son los de `selectList`, ya envueltos.

### Escrituras

`mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java`

- `insert(statement, parameter)` y `delete(statement, parameter)` llaman a `update(statement, parameter)`; las versiones de un argumento pasan `null`. No hay distinción en la sesión entre insert, update y delete: el tipo real lo lleva el `MappedStatement`.
- `update`: pone `dirty = true` **como primera instrucción del `try`**, antes de buscar el statement; después `executor.update(ms, wrapCollection(parameter))`. Consecuencia: la sesión queda sucia aunque el id de statement no exista o la ejecución falle.
- Errores: `ExceptionFactory.wrapException("Error updating database.  Cause: " + e, e)`; `finally` con `ErrorContext.instance().reset()`.

### Envoltura del parámetro

`wrapCollection(object)` es `ParamNameResolver.wrapToMapIfCollection(object, null)`: una `Collection` se convierte en un `ParamMap` con la clave `collection` (y `list` si es `List`), un array en un `ParamMap` con la clave `array`, y cualquier otro objeto pasa tal cual. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

La clase anidada `DefaultSqlSession.StrictMap` está marcada `@Deprecated` ("Since 3.5.5") y ya no se usa en esta clase; su `get` lanza `BindingException("Parameter '" + key + "' not found. Available parameters are " + this.keySet())`. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java`

### Commit, rollback y cierre

Todo gira en torno a un método: `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java`

```java
private boolean isCommitOrRollbackRequired(boolean force) {
  return !autoCommit && dirty || force;
}
```

Es decir, `(!autoCommit && dirty) || force`.

| Operación | Llamada al executor | Después | Mensaje de error |
|---|---|---|---|
| `commit()` | = `commit(false)` | | |
| `commit(force)` | `executor.commit(isCommitOrRollbackRequired(force))` | `dirty = false` | `Error committing transaction.  Cause: ...` |
| `rollback()` | = `rollback(false)` | | |
| `rollback(force)` | `executor.rollback(isCommitOrRollbackRequired(force))` | `dirty = false` | `Error rolling back transaction.  Cause: ...` |
| `flushStatements()` | `executor.flushStatements()` | — | `Error flushing statements.  Cause: ...` |
| `close()` | `executor.close(isCommitOrRollbackRequired(false))`, luego `closeCursors()` | `dirty = false` | (sin `catch`) |

Consecuencias:

- El executor se invoca **siempre**; lo que cambia es el booleano `required` que recibe. Con `autoCommit = true` o sin escrituras previas (`dirty = false`), `commit()` y `rollback()` pasan `false`, salvo que se use `force = true`.
- `dirty` solo se pone a `false` si la llamada al executor no lanza excepción (la asignación está dentro del `try`, después de la llamada).
- `close()` no hace commit: pasa al executor como argumento (`forceRollback`) si quedaba trabajo pendiente. Una sesión con escrituras no confirmadas y `autoCommit = false` se cierra pidiendo rollback.
- `close()` no tiene `catch`: las excepciones del executor salen sin envolver, y en ese caso no se llega a `closeCursors()`. El `finally` solo hace `ErrorContext.instance().reset()`.
- `closeCursors()` cierra cada cursor registrado y vacía la lista.
- Todos estos métodos resetean el `ErrorContext` en `finally`.

### Otros métodos

`mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java`

- `getMapper(type)` → `configuration.getMapper(type, this)` (ver [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md))).
- `getConnection()` → `executor.getTransaction().getConnection()`; una `SQLException` se envuelve como `Error getting a new connection.  Cause: ...`.
- `clearCache()` → `executor.clearLocalCache()` (caché local de la sesión).
- `getConfiguration()` devuelve la configuración.

## `SqlSessionManager`

Implementa `SqlSessionFactory` y `SqlSession` a la vez. Constructor privado; se crea con `newInstance(...)`: seis variantes (`Reader` o `InputStream`, solas o con `String environment` o `Properties`) que construyen la fábrica con `SqlSessionFactoryBuilder`, y una que recibe un `SqlSessionFactory` ya hecho. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionManager.java`

Estado: la fábrica envuelta, un `ThreadLocal<SqlSession> localSqlSession` y un `sqlSessionProxy`, proxy JDK de `SqlSession` (creado con el classloader de `SqlSessionFactory.class`) cuyo handler es la clase interna `SqlSessionInterceptor`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionManager.java`

### Tres grupos de métodos

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionManager.java`

| Grupo | Métodos | Destino |
|---|---|---|
| Fábrica | las 8 `openSession(...)`, `getConfiguration()` | Delegan en la fábrica envuelta; **no** tocan el `ThreadLocal` |
| Ejecución | `selectOne`, `selectMap`, `selectCursor`, `selectList`, `select`, `insert`, `update`, `delete` | `sqlSessionProxy` |
| Control | `getConnection`, `clearCache`, `commit`, `rollback`, `flushStatements`, `close` | La sesión del `ThreadLocal`; si no hay, `SqlSessionException` |

`getMapper(type)` hace `getConfiguration().getMapper(type, this)`: el mapper queda ligado al manager, así que sus llamadas pasan por el proxy.

### Sesión gestionada

- `startManagedSession(...)` tiene 8 sobrecargas, una por cada `openSession(...)`; cada una abre la sesión y la guarda en el `ThreadLocal` del hilo actual. No comprueba si ya había una: la sustituye sin cerrarla.
- `isManagedSessionStarted()` devuelve `localSqlSession.get() != null`.
- `close()` cierra la sesión del hilo y, en `finally`, hace `localSqlSession.remove()`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionManager.java`

### `SqlSessionInterceptor`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionManager.java`

- **Hay sesión gestionada en el hilo**: invoca el método sobre ella. No hace commit ni la cierra; eso queda en manos de quien la abrió.
- **No hay**: abre una con `openSession()` en un try-with-resources, invoca el método, llama a `autoSqlSession.commit()` y devuelve el resultado. Si algo lanza un `Throwable`, llama a `autoSqlSession.rollback()` y relanza. La sesión se cierra al salir del bloque: una sesión por llamada.
- En ambos casos la excepción se relanza desenrollada con `ExceptionUtil.unwrapThrowable`.

El commit automático es `commit()` sin `force`, de modo que sigue la regla de `dirty` descrita arriba.

### Mensajes de `SqlSessionException` sin sesión gestionada

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/SqlSessionManager.java`

| Método | Mensaje |
|---|---|
| `getConnection()` | `Error:  Cannot get connection.  No managed session is started.` |
| `clearCache()` | `Error:  Cannot clear the cache.  No managed session is started.` |
| `commit()`, `commit(force)` | `Error:  Cannot commit.  No managed session is started.` |
| `rollback()`, `rollback(force)` | `Error:  Cannot rollback.  No managed session is started.` |
| `flushStatements()` | `Error:  Cannot rollback.  No managed session is started.` |
| `close()` | `Error:  Cannot close.  No managed session is started.` |

El mensaje de `flushStatements()` dice "Cannot rollback": es el texto literal del código.

## Tipos auxiliares

### `RowBounds`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/RowBounds.java`

| Constante | Valor |
|---|---|
| `NO_ROW_OFFSET` | `0` |
| `NO_ROW_LIMIT` | `Integer.MAX_VALUE` |
| `DEFAULT` | `new RowBounds()` → `offset = 0`, `limit = Integer.MAX_VALUE` |

Clase inmutable (campos finales) con `getOffset()` y `getLimit()`. El constructor `RowBounds(int offset, int limit)` no valida los valores. Cómo se aplican al recorrer el `ResultSet` se explica en [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)).

### `ResultHandler` y `ResultContext`

- `ResultHandler<T>`: un método, `void handleResult(ResultContext<? extends T> resultContext)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/ResultHandler.java`
- `ResultContext<T>`: `getResultObject()`, `getResultCount()`, `isStopped()`, `stop()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/ResultContext.java`
- La implementación `DefaultResultContext` arranca con `resultCount = 0` y `stopped = false`; `nextResultObject(obj)` incrementa el contador y guarda el objeto; `stop()` pone `stopped = true`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/result/DefaultResultContext.java`

### Enums

| Enum | Valores | Valor inicial en `Configuration` | Cita |
|---|---|---|---|
| `ExecutorType` | `SIMPLE`, `REUSE`, `BATCH` | `defaultExecutorType = SIMPLE` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/ExecutorType.java` |
| `LocalCacheScope` | `SESSION`, `STATEMENT` | `localCacheScope = SESSION` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/LocalCacheScope.java` |
| `AutoMappingBehavior` | `NONE`, `PARTIAL`, `FULL` | `autoMappingBehavior = PARTIAL` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/AutoMappingBehavior.java` |
| `AutoMappingUnknownColumnBehavior` | `NONE`, `WARNING`, `FAILING` | `autoMappingUnknownColumnBehavior = NONE` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/AutoMappingUnknownColumnBehavior.java` |
| `TransactionIsolationLevel` | ver tabla | — (se pasa en `openSession`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/TransactionIsolationLevel.java` |

Los valores iniciales están en las declaraciones de campo de `Configuration`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

`AutoMappingBehavior` según su javadoc: `NONE` desactiva el auto-mapeo; `PARTIAL` solo auto-mapea resultados sin result mappings anidados; `FULL` auto-mapea result mappings de cualquier complejidad. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/AutoMappingBehavior.java`

`AutoMappingUnknownColumnBehavior` tiene comportamiento propio: cada constante implementa `doAction(mappedStatement, columnName, propertyName, propertyType)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/AutoMappingUnknownColumnBehavior.java`

| Constante | `doAction` |
|---|---|
| `NONE` | No hace nada |
| `WARNING` | `log.warn(mensaje)` con el logger de la propia clase `AutoMappingUnknownColumnBehavior` (creado de forma perezosa en la clase interna `LogHolder`); el javadoc indica que ese logger debe estar a nivel `WARN` |
| `FAILING` | `throw new SqlSessionException(mensaje)` |

El mensaje es: `Unknown column is detected on '<id del statement>' auto-mapping. Mapping parameters are [columnName=<c>,propertyName=<p>,propertyType=<t>]`, donde `<t>` es `propertyType.getTypeName()` o `null`. Según el javadoc, un `propertyType` no nulo significa que no hay `TypeHandler` registrado para ese tipo de propiedad.

`TransactionIsolationLevel` asocia cada constante con un entero accesible con `getLevel()`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/TransactionIsolationLevel.java`

| Constante | `level` |
|---|---|
| `NONE` | `Connection.TRANSACTION_NONE` |
| `READ_COMMITTED` | `Connection.TRANSACTION_READ_COMMITTED` |
| `READ_UNCOMMITTED` | `Connection.TRANSACTION_READ_UNCOMMITTED` |
| `REPEATABLE_READ` | `Connection.TRANSACTION_REPEATABLE_READ` |
| `SERIALIZABLE` | `Connection.TRANSACTION_SERIALIZABLE` |
| `SQL_SERVER_SNAPSHOT` | `0x1000` (nivel no estándar de Microsoft SQL Server; `@since 3.5.6`) |

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión global del flujo sesión → executor → JDBC
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — qué hacen `commit(required)`, `rollback(required)`, `close(forceRollback)` y los tres tipos de executor
- [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)) — `TransactionFactory`, `ManagedTransactionFactory` y el uso de nivel de aislamiento y autocommit
- [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) — `getMapper` y cómo los mappers llaman a la sesión
- [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) — `CachingExecutor`, `clearCache()` y `LocalCacheScope`
- [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)) — envoltura del executor en `newExecutor`
- [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)) — los cursores que la sesión registra y cierra
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — settings y valores por defecto de `Configuration`
- [[mybatis-historial-de-cambios|Historial de cambios de MyBatis]] ([Historial de cambios de MyBatis](../references/mybatis-historial-de-cambios.md)) — registro del cambio de `selectOne` (primera fila en lugar de `TooManyResultsException`)

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/session/SqlSessionFactoryBuilder.java, session/SqlSessionFactory.java, session/SqlSession.java, session/SqlSessionManager.java, session/SqlSessionException.java, session/Configuration.java, session/RowBounds.java, session/ResultHandler.java, session/ResultContext.java, session/ExecutorType.java, session/LocalCacheScope.java, session/AutoMappingBehavior.java, session/AutoMappingUnknownColumnBehavior.java, session/TransactionIsolationLevel.java, session/defaults/DefaultSqlSessionFactory.java, session/defaults/DefaultSqlSession.java, exceptions/ExceptionFactory.java, executor/Executor.java, executor/result/DefaultResultContext.java, reflection/ParamNameResolver.java
- [Collection: mybatis @ 860c800740dd (delta)](../../raw/repos/2026-12-22-mybatis-0002-860c800740dd.md) — manifiesto delta `71f98d09d59f..860c800740dd`; ficheros citados: session/defaults/DefaultSqlSession.java
