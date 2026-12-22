---
title: "Executors"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, executor, batch, cache-local, error-context]
aliases: [Executor, BaseExecutor, SimpleExecutor, ReuseExecutor, BatchExecutor, CachingExecutor, ErrorContext, BatchResult, ResultExtractor]
confidence: medium-high
volatility: warm
summary: "El Executor es la capa que ejecuta MappedStatements sobre una Transaction: BaseExecutor aporta caché local, queryStack, cargas diferidas y la semántica de commit/rollback/close; Simple, Reuse y Batch difieren en cómo gestionan los Statement JDBC. CachingExecutor envuelve a cualquiera de ellos para añadir la caché de segundo nivel."
---

# Executors

> El paquete `org.apache.ibatis.executor` (ficheros raíz) contiene la interfaz `Executor`, la clase plantilla `BaseExecutor`, sus tres implementaciones concretas (`SimpleExecutor`, `ReuseExecutor`, `BatchExecutor`), el decorador `CachingExecutor` y varias clases de apoyo (`ErrorContext`, `BatchResult`, `ResultExtractor`, excepciones). Es el punto donde confluyen la sesión, la transacción, las cachés y los handlers de statement, por lo que casi todo el comportamiento observable de una `SqlSession` (cuándo se vacía la caché, cuándo se envía un batch, qué pasa al cerrar) se decide aquí.

## Piezas del paquete

| Clase | Papel |
|---|---|
| `Executor` | Interfaz: `update`, dos sobrecargas de `query`, `queryCursor`, `flushStatements`, `commit(boolean required)`, `rollback(boolean required)`, `createCacheKey`, `isCached`, `clearLocalCache`, `deferLoad`, `getTransaction`, `close(boolean forceRollback)`, `isClosed`, `setExecutorWrapper`. Declara la constante `NO_RESULT_HANDLER = null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/Executor.java` |
| `BaseExecutor` | Clase abstracta (patrón plantilla). Implementa caché local, `queryStack`, cargas diferidas, `CacheKey`, commit/rollback/close; delega en `doUpdate`, `doQuery`, `doQueryCursor`, `doFlushStatements`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java` |
| `SimpleExecutor` | Un `Statement` nuevo por operación, cerrado al terminar. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` |
| `ReuseExecutor` | Reutiliza `Statement` por texto SQL en un `HashMap`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java` |
| `BatchExecutor` | Acumula updates con `addBatch` y los ejecuta en `flushStatements`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java` |
| `CachingExecutor` | Decorador que añade la caché de segundo nivel; no extiende `BaseExecutor`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java` |
| `BatchResult` | Resultado de un grupo de batch: `MappedStatement`, SQL, lista de objetos parámetro y `int[] updateCounts`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchResult.java` |
| `BatchExecutorException` | Fallo de un batch; extiende `ExecutorException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutorException.java` |
| `ExecutorException` | Excepción base del paquete; extiende `PersistenceException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ExecutorException.java` |
| `ErrorContext` | Contexto de error por hilo (`ThreadLocal`) con el que se componen los mensajes. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ErrorContext.java` |
| `ExecutionPlaceholder` | Enum con un único valor, `EXECUTION_PLACEHOLDER`, usado como marcador en la caché local. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ExecutionPlaceholder.java` |
| `ResultExtractor` | Convierte la `List` devuelta por una query al tipo de destino de una propiedad. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ResultExtractor.java` |

Los subpaquetes se documentan aparte: [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)), [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)), [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) y [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)).

## Cómo se elige y se envuelve el executor

`Configuration.newExecutor(transaction, executorType)` usa `defaultExecutorType` si el tipo es `null`; crea `BatchExecutor` para `ExecutorType.BATCH`, `ReuseExecutor` para `REUSE` y `SimpleExecutor` en cualquier otro caso. Si `cacheEnabled` es `true` lo envuelve en `CachingExecutor`, y por último pasa el resultado por `interceptorChain.pluginAll` (ver [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md))). Los valores iniciales de los campos son `defaultExecutorType = ExecutorType.SIMPLE` y `cacheEnabled = true`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

`ExecutorType` tiene exactamente tres valores: `SIMPLE`, `REUSE`, `BATCH`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/ExecutorType.java`

El constructor de `CachingExecutor` llama a `delegate.setExecutorWrapper(this)`, de modo que el campo `wrapper` del `BaseExecutor` (inicialmente `this`) pasa a apuntar al decorador. `CachingExecutor.setExecutorWrapper` lanza `UnsupportedOperationException("This method should not be called")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

Ese `wrapper` es el executor que los `doQuery`/`doQueryCursor` pasan a `configuration.newStatementHandler(...)`, para que las queries anidadas vuelvan a pasar por el decorador. En cambio, los tres `doUpdate` pasan `this` (no `wrapper`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

## Estado de BaseExecutor

| Campo | Valor inicial | Uso |
|---|---|---|
| `transaction` | la recibida en el constructor | Fuente de la conexión y destino de commit/rollback/close; ver [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)) |
| `wrapper` | `this` | Executor que se entrega a los handlers |
| `deferredLoads` | `ConcurrentLinkedQueue` vacía | Cargas diferidas pendientes |
| `localCache` | `new PerpetualCache("LocalCache")` | Caché local (primer nivel) |
| `localOutputParameterCache` | `new PerpetualCache("LocalOutputParameterCache")` | Parámetros de salida de statements `CALLABLE` |
| `queryStack` | `0` | Profundidad de queries anidadas |
| `closed` | `false` | Marca de cierre |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

## Flujo de query

`query(ms, parameter, rowBounds, resultHandler)` obtiene el `BoundSql` con `ms.getBoundSql(parameter)`, construye la `CacheKey` con `createCacheKey` y delega en la sobrecarga de seis argumentos, que hace por este orden:

1. Registra el contexto: `ErrorContext.instance().resource(ms.getResource()).activity("executing a query").object(ms.getId())`.
2. Si `closed`, lanza `ExecutorException("Executor was closed.")`.
3. Si `queryStack == 0 && ms.isFlushCacheRequired()`, llama a `clearLocalCache()`. En queries anidadas (`queryStack > 0`) el flag se ignora.
4. Incrementa `queryStack` y busca en la caché local **solo si `resultHandler == null`**; con un `ResultHandler` no se lee la caché.
5. Si hay acierto, `handleLocallyCachedOutputParameters`; si no, `queryFromDatabase`.
6. En `finally`, decrementa `queryStack`.
7. Si `queryStack` ha vuelto a `0`: ejecuta `load()` de todas las `deferredLoads`, vacía la cola y, si `configuration.getLocalCacheScope() == LocalCacheScope.STATEMENT`, llama a `clearLocalCache()`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

`queryFromDatabase` primero guarda `EXECUTION_PLACEHOLDER` en `localCache` bajo la clave, ejecuta `doQuery`, y en `finally` elimina la entrada; solo si `doQuery` no lanzó, guarda la lista real. Si el statement es `StatementType.CALLABLE` guarda además el objeto parámetro en `localOutputParameterCache`. La lista se escribe en la caché local aunque se haya pasado un `ResultHandler` (lo que se omite con handler es la lectura, no la escritura). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

`handleLocallyCachedOutputParameters` solo actúa para `CALLABLE`: si hay parámetro cacheado y el parámetro actual no es `null`, copia con `MetaObject` las propiedades de cada `ParameterMapping` cuyo modo no sea `ParameterMode.IN` desde el parámetro cacheado al actual. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

`queryCursor` es distinto: obtiene el `BoundSql` y llama a `doQueryCursor` sin comprobar `closed`, sin tocar `queryStack`, sin `ErrorContext` y sin caché local. Ver [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

`getConnection(statementLog)` pide la conexión a `transaction.getConnection()` y, si el log del statement tiene debug activo, la envuelve con `ConnectionLogger.newInstance(connection, statementLog, queryStack)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

## Flujo de update

`update(ms, parameter)` registra `ErrorContext` con la actividad `"executing an update"`, lanza `ExecutorException("Executor was closed.")` si está cerrado, llama **siempre** a `clearLocalCache()` y devuelve `doUpdate(ms, parameter)`. No consulta `isFlushCacheRequired`: cualquier insert/update/delete vacía la caché local. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

## Cargas diferidas (deferLoad)

`deferLoad(ms, resultObject, property, key, targetType)` lanza `ExecutorException("Executor was closed.")` si está cerrado. Crea un `DeferredLoad` y, si `canLoad()` es verdadero, lo carga en el acto; si no, añade a la cola `deferredLoads` **otra instancia nueva** de `DeferredLoad` con los mismos argumentos (no la que acaba de comprobar). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

- `canLoad()`: el valor en `localCache` para la clave no es `null` ni es `EXECUTION_PLACEHOLDER`.
- `load()`: lee la lista de `localCache`, la convierte con `ResultExtractor.extractObjectFromList(list, targetType)` y la asigna con `resultObject.setValue(property, value)`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

El marcador `EXECUTION_PLACEHOLDER` es lo que permite resolver referencias circulares: mientras una query está en curso su clave existe en la caché pero no es cargable, así que la asignación se pospone hasta que la query exterior termina (`queryStack == 0`). Quien llama a `deferLoad` es `DefaultResultSetHandler`, y solo cuando `executor.isCached(nestedQuery, key)` es verdadero. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

`isCached(ms, key)` devuelve `localCache.getObject(key) != null` (por tanto es `true` también para el placeholder) y no comprueba `closed`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

### ResultExtractor

`extractObjectFromList(list, targetType)` evalúa en este orden:

1. `targetType != null` y asignable desde la clase de la lista: devuelve la propia lista.
2. `targetType != null` y `objectFactory.isCollection(targetType)`: crea la colección con `objectFactory.create` y hace `addAll` vía `MetaObject`.
3. `targetType != null` y es array: crea un array del tipo componente; si el componente es primitivo copia elemento a elemento con `Array.set`, si no usa `list.toArray`.
4. Lista no nula con más de un elemento: `ExecutorException("Statement returned more than one row, where no more than one was expected.")`.
5. Lista no nula con exactamente un elemento: ese elemento.
6. En otro caso: `null`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ResultExtractor.java`

## Cuándo se limpia la caché local

`clearLocalCache()` vacía `localCache` y `localOutputParameterCache`, y no hace nada si el executor está cerrado. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

| Momento | Condición |
|---|---|
| `update` | Siempre, antes de `doUpdate` |
| `query` | Antes de ejecutar, si `queryStack == 0 && ms.isFlushCacheRequired()` |
| `query` | Al terminar la query exterior (`queryStack == 0`), si `localCacheScope == STATEMENT` |
| `commit` | Siempre, antes de `flushStatements()` |
| `rollback` | Siempre que no esté cerrado, antes de `flushStatements(true)` |
| `close` | Vía el `rollback` interno; además los campos `localCache` y `localOutputParameterCache` se ponen a `null` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

El detalle de la caché y de `LocalCacheScope` está en [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)).

## Construcción de la CacheKey

`createCacheKey(ms, parameterObject, rowBounds, boundSql)` lanza `ExecutorException("Executor was closed.")` si está cerrado y aplica `cacheKey.update(...)` en este orden:

1. `ms.getId()`
2. `rowBounds.getOffset()`
3. `rowBounds.getLimit()`
4. `boundSql.getSql()`
5. El valor de cada `ParameterMapping` cuyo modo no sea `ParameterMode.OUT`, en orden.
6. `configuration.getEnvironment().getId()`, solo si el entorno no es `null`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

El valor de cada parámetro se resuelve imitando a `DefaultParameterHandler` (así lo dice el comentario del código), con esta cascada:

1. `parameterMapping.hasValue()` → `parameterMapping.getValue()`.
2. `boundSql.hasAdditionalParameter(propertyName)` → `boundSql.getAdditionalParameter(propertyName)`.
3. `parameterObject == null` → `null`.
4. Si se cumple la condición siguiente → el propio `parameterObject`:
   `paramNameResolver != null && !(parameterObject instanceof ParamMap) && typeHandlerRegistry.hasTypeHandler(paramNameResolver.getType(paramNameResolver.getNames()[0])) || typeHandlerRegistry.hasTypeHandler(parameterObject.getClass())`
   (por precedencia de operadores, los tres primeros términos van unidos por `&&` y el último es la alternativa `||`).
5. En otro caso → `metaObject.getValue(propertyName)`, con un `MetaObject` de `parameterObject` creado perezosamente una sola vez por clave.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

`CachingExecutor.createCacheKey` delega sin más en el executor envuelto, así que primer y segundo nivel usan la misma clave. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java`

## flushStatements, commit, rollback y close en BaseExecutor

- `flushStatements()` equivale a `flushStatements(false)`; la versión con argumento lanza `ExecutorException("Executor was closed.")` si está cerrado y devuelve `doFlushStatements(isRollBack)`.
- `commit(required)`: si está cerrado lanza `ExecutorException("Cannot commit, transaction is already closed")`. Después `clearLocalCache()`, `flushStatements()` y, solo si `required`, `transaction.commit()`.
- `rollback(required)`: si está cerrado **no hace nada y no lanza**. Si no, `clearLocalCache()` y `flushStatements(true)` dentro de un `try`, y en el `finally`, si `required`, `transaction.rollback()` (se ejecuta aunque el flush falle).
- `close(forceRollback)`: llama a `rollback(forceRollback)` y, en un `finally`, a `transaction.close()` si la transacción no es `null`. Una `SQLException` se captura y solo se registra con `log.warn("Unexpected exception on closing transaction.  Cause: " + e)`. En el `finally` exterior pone a `null` `transaction`, `deferredLoads`, `localCache` y `localOutputParameterCache`, y marca `closed = true`.
- `getTransaction()` lanza `ExecutorException("Executor was closed.")` si está cerrado.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

Consecuencias directas del código: `close(false)` no hace rollback de la transacción pero sí ejecuta `flushStatements(true)`, que en `BatchExecutor` descarta el batch pendiente sin enviarlo; y una segunda llamada a `close` es inocua (el `rollback` se salta por `closed` y `transaction` ya es `null`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

Quién decide el valor de `required` y `forceRollback` es la sesión; ver [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)).

## Timeout de transacción

Cuando se prepara un statement nuevo, los tres executors llaman a `handler.prepare(connection, transaction.getTimeout())`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

Cuando se reutiliza un statement ya preparado (acierto en `ReuseExecutor`, mismo grupo en `BatchExecutor.doUpdate`, y cada statement antes de `executeBatch` en `doFlushStatements`) se llama a `BaseExecutor.applyTransactionTimeout(statement)`, que delega en `StatementUtil.applyTransactionTimeout(statement, statement.getQueryTimeout(), transaction.getTimeout())`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

La regla de `StatementUtil.applyTransactionTimeout(statement, queryTimeout, transactionTimeout)` es:

- si `transactionTimeout == null`, no hace nada;
- si `queryTimeout == null`, o `queryTimeout == 0`, o `transactionTimeout < queryTimeout`, llama a `statement.setQueryTimeout(transactionTimeout)`.

Es decir, el timeout de transacción solo acorta (o establece) el timeout del statement, nunca lo alarga. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/StatementUtil.java`

Las dos transacciones incluidas (`JdbcTransaction` y `ManagedTransaction`) devuelven `null` en `getTimeout()`, por lo que con ellas esta lógica es un no-op. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransaction.java`

## Diferencias exactas entre Simple, Reuse y Batch

| Aspecto | `SimpleExecutor` | `ReuseExecutor` | `BatchExecutor` |
|---|---|---|---|
| Estado propio | Ninguno | `Map<String, Statement> statementMap` (`HashMap`, clave = texto SQL) | `statementList`, `batchResultList`, `currentSql`, `currentStatement` |
| `doUpdate` | prepara, `handler.update(stmt)`, cierra el statement en `finally` | prepara o reutiliza, `handler.update(stmt)`, **no cierra** | prepara o reutiliza el último, `handler.batch(stmt)`, devuelve `BATCH_UPDATE_RETURN_VALUE` |
| Valor devuelto por `doUpdate` | filas afectadas | filas afectadas | `Integer.MIN_VALUE + 1002` |
| `doQuery` | prepara, `handler.query`, cierra en `finally` | prepara o reutiliza, `handler.query`, no cierra | `flushStatements()` primero; después prepara, `handler.query`, cierra en `finally` |
| `doQueryCursor` | prepara, `handler.queryCursor`, `stmt.closeOnCompletion()` | prepara o reutiliza, `handler.queryCursor`; sin `closeOnCompletion` | `flushStatements()` primero; prepara, `handler.queryCursor`, `stmt.closeOnCompletion()` |
| `doFlushStatements` | devuelve `List.of()` | cierra todos los statements del mapa, lo vacía y devuelve `List.of()` | ejecuta los batches (salvo rollback) y devuelve los `BatchResult` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

### SimpleExecutor

`prepareStatement(handler, statementLog)` obtiene la conexión con `getConnection`, llama a `handler.prepare(connection, transaction.getTimeout())` y después a `handler.parameterize(stmt)`. No hay ninguna reutilización: cada operación abre y cierra su statement, salvo el cursor, cuyo statement se deja abierto con `closeOnCompletion()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java`

### ReuseExecutor

`prepareStatement` toma `handler.getBoundSql().getSql()` como clave. Si `hasStatementFor(sql)` es verdadero, recupera el statement del mapa y le aplica `applyTransactionTimeout`; si no, prepara uno nuevo y lo guarda con `putStatement`. En ambos casos termina con `handler.parameterize(stmt)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java`

`hasStatementFor(sql)` exige que haya un statement en el mapa **y** que `!statement.getConnection().isClosed()`; si esa comprobación lanza `SQLException` devuelve `false` (y se preparará uno nuevo que sustituye al anterior en el mapa, sin cerrar el antiguo). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java`

Los statements solo se cierran en `doFlushStatements`, que ignora el argumento `isRollback`. Como `commit` y `rollback` de `BaseExecutor` llaman a `flushStatements`, la reutilización dura como mucho hasta el siguiente commit, rollback, close o `flushStatements` explícito. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

### BatchExecutor

`doUpdate` crea el `StatementHandler`, obtiene el SQL y decide:

- Si `sql.equals(currentSql) && ms.equals(currentStatement)`: reutiliza el **último** statement de `statementList`, le aplica `applyTransactionTimeout`, lo parametriza y añade el objeto parámetro al último `BatchResult`.
- Si no: prepara un statement nuevo, lo parametriza, actualiza `currentSql` y `currentStatement`, y añade el statement a `statementList` y un `new BatchResult(ms, sql, parameterObject)` a `batchResultList`.

En ambos casos llama a `handler.batch(stmt)` y devuelve `BATCH_UPDATE_RETURN_VALUE`. La reutilización solo ocurre entre updates **consecutivos** con el mismo SQL y el mismo `MappedStatement`: alternar dos statements genera un grupo nuevo en cada cambio. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

`doQuery` y `doQueryCursor` llaman a `flushStatements()` antes de ejecutar, así que cualquier select envía primero el batch pendiente. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

`doFlushStatements(isRollback)`:

1. Si `isRollback` es `true` devuelve `List.of()` sin ejecutar nada.
2. Para cada statement, en orden: `applyTransactionTimeout(stmt)`, `batchResult.setUpdateCounts(stmt.executeBatch())`, tratamiento de claves generadas y `closeStatement(stmt)`; después añade el `BatchResult` a la lista de resultados.
3. Claves generadas: si la clase del `KeyGenerator` es exactamente `Jdbc3KeyGenerator`, llama a `processBatch(ms, stmt, parameterObjects)`; si no, y la clase no es exactamente `NoKeyGenerator`, llama a `keyGenerator.processAfter(this, ms, stmt, parameter)` para cada objeto parámetro.
4. Si `executeBatch` (o el tratamiento de claves) lanza `BatchUpdateException`, se lanza `BatchExecutorException` con el mensaje `<id del statement> (batch index #<i+1>) failed.` y, si `i > 0`, el añadido ` <i> prior sub executor(s) completed successfully, but will be rolled back.`. La excepción lleva la lista de resultados previos y el `BatchResult` que falló.
5. En `finally`, siempre (también en rollback y en error): cierra todos los statements de `statementList`, pone `currentSql = null` y vacía `statementList` y `batchResultList`. `currentStatement` no se reinicia.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

`BatchExecutorException` antepone al mensaje `" Cause: " + cause` y expone `getBatchUpdateException()`, `getSuccessfulBatchResults()`, `getFailingSqlStatement()` (el SQL del `BatchResult` fallido) y `getFailingStatementId()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutorException.java`

`BatchResult.getParameterObject()` está marcado `@Deprecated` y devuelve el primer elemento de la lista; lo vigente es `getParameterObjects()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchResult.java`

## CachingExecutor

Mantiene un `delegate` y un `TransactionalCacheManager` propio (`tcm`), es decir, un búfer transaccional por executor/sesión. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java`

| Método | Comportamiento |
|---|---|
| `update` | `flushCacheIfRequired(ms)` y delega |
| `queryCursor` | `flushCacheIfRequired(ms)` y delega (los cursores nunca se cachean) |
| `query` (6 args) | Si `ms.getCache() != null`: `flushCacheIfRequired(ms)`; si además `ms.isUseCache() && resultHandler == null`: `ensureNoOutParams`, busca en `tcm`; si el resultado es `null` delega y hace `tcm.putObject(cache, key, list)`. En cualquier otro caso delega directamente |
| `flushStatements` | delega |
| `commit(required)` | `delegate.commit(required)` y después `tcm.commit()` (sin mirar `required`) |
| `rollback(required)` | `delegate.rollback(required)` y, en `finally`, `tcm.rollback()` **solo si `required`** |
| `close(forceRollback)` | si `forceRollback`, `tcm.rollback()`; si no, `tcm.commit()`; en `finally`, `delegate.close(forceRollback)` |
| `createCacheKey`, `isCached`, `deferLoad`, `clearLocalCache`, `getTransaction`, `isClosed` | delegan |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java`

- `flushCacheIfRequired(ms)`: si `ms.getCache() != null && ms.isFlushCacheRequired()`, llama a `tcm.clear(cache)`.
- `ensureNoOutParams(ms, boundSql)`: para statements `CALLABLE`, si algún `ParameterMapping` tiene modo distinto de `ParameterMode.IN` lanza `ExecutorException("Caching stored procedures with OUT params is not supported.  Please configure useCache=false in " + ms.getId() + " statement.")`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java`

Llama la atención que `close(false)` haga `tcm.commit()`: cerrar sin forzar rollback vuelca al segundo nivel las entradas pendientes aunque no se haya llamado a `commit`. Y que `rollback(false)` no descarte el búfer transaccional. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java`

## ErrorContext

`ErrorContext` es un objeto por hilo guardado en `ThreadLocal.withInitial(ErrorContext::new)`; el constructor es privado y se accede con `ErrorContext.instance()`. Tiene setters encadenables `resource`, `activity`, `object`, `message`, `sql` y `cause`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ErrorContext.java`

- `store()` crea un contexto nuevo, guarda el actual en su campo `stored` y lo instala en el `ThreadLocal`; `recall()` restaura el guardado (si lo hay) y pone `stored` a `null`. Sirven para ejecutar algo anidado sin pisar el contexto exterior: `BaseStatementHandler.generateKeys` llama a `store()` antes de `keyGenerator.processBefore(...)` y a `recall()` después. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ErrorContext.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java`
- `reset()` pone a `null` los seis campos y hace `LOCAL.remove()`. No toca `stored`.
- `toString()` compone, solo con los campos no nulos y en este orden, líneas con los prefijos `### <message>`, `### The error may exist in <resource>`, `### The error may involve <object>`, `### The error occurred while <activity>`, `### SQL: <sql>` (sustituyendo `\n`, `\r` y `\t` por espacios y aplicando `trim`) y `### Cause: <cause>`. Cada línea va precedida de `System.lineSeparator()`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ErrorContext.java`

`ExceptionFactory.wrapException` construye la `PersistenceException` con `ErrorContext.instance().message(message).cause(e).toString()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/ExceptionFactory.java`

## Casos límite y rarezas

- Con un `ResultHandler` la caché local no se lee, pero el resultado de `doQuery` se escribe igualmente en ella. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`
- `queryCursor` e `isCached` no comprueban `closed`; tras `close`, `localCache` es `null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`
- `rollback` sobre un executor cerrado es silencioso, mientras que `commit` lanza `ExecutorException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`
- `SimpleExecutor.doFlushStatements` y `ReuseExecutor.doFlushStatements` devuelven `List.of()` (lista inmutable), igual que `BatchExecutor` en rollback; en el camino normal `BatchExecutor` devuelve un `ArrayList`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`
- En `BatchExecutor`, una `SQLException` que no sea `BatchUpdateException` se propaga tal cual, sin envolver en `BatchExecutorException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión de conjunto y lugar del executor en la cadena de llamadas
- [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) — `CacheKey`, caché local y `TransactionalCache` que usan estos executors
- [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)) — la `Transaction` sobre la que opera cada executor
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — `prepare`, `parameterize`, `update`, `batch`, `query` que invocan los `doXxx`
- [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) — quién crea el executor y decide `required` / `forceRollback`
- [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)) — `processBatch` y `processAfter` en el flush de batch
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — `defaultExecutorType`, `cacheEnabled`, `localCacheScope`
- [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)) — artículo relacionado que remite a este
- [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)) — artículo relacionado que remite a este
- [[logging|Logging]] ([Logging](../concepts/logging.md)) — artículo relacionado que remite a este
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — artículo relacionado que remite a este
- [[mybatis-mapa-de-paquetes-y-clases|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)) — artículo relacionado que remite a este
- [[plugins-e-interceptores|Plugins e interceptores]] ([Plugins e interceptores](../concepts/plugins-e-interceptores.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/executor/Executor.java, BaseExecutor.java, SimpleExecutor.java, ReuseExecutor.java, BatchExecutor.java, CachingExecutor.java, BatchResult.java, BatchExecutorException.java, ExecutorException.java, ErrorContext.java, ExecutionPlaceholder.java, ResultExtractor.java (todos en executor/); executor/statement/StatementUtil.java; session/Configuration.java y session/ExecutorType.java; transaction/jdbc/JdbcTransaction.java y transaction/managed/ManagedTransaction.java; consultados parcialmente: executor/resultset/DefaultResultSetHandler.java, executor/statement/BaseStatementHandler.java, exceptions/ExceptionFactory.java
