---
title: "DataSources (pooled, unpooled, JNDI)"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, datasource, connection-pool, jdbc, jndi]
aliases: [DataSourceFactory, UnpooledDataSource, PooledDataSource, PooledConnection, PoolState, JndiDataSourceFactory, pool de conexiones]
confidence: medium-high
volatility: warm
summary: "MyBatis trae tres fábricas de DataSource: UNPOOLED (una conexión nueva por petición vía DriverManager), POOLED (pool síncrono propio con 10 activas / 5 ociosas por defecto, reclamación de conexiones vencidas a los 20000 ms y ping opcional) y JNDI (lookup con claves initial_context, data_source y prefijo env.). Este artículo recoge propiedades, valores por defecto y el algoritmo exacto de popConnection/pushConnection."
---

# DataSources (pooled, unpooled, JNDI)

> El paquete `org.apache.ibatis.datasource` contiene las implementaciones de `javax.sql.DataSource` que MyBatis incluye de serie y las fábricas que las configuran a partir de un `Properties`. Hay tres variantes: `UnpooledDataSource` (abre una conexión física en cada `getConnection()`), `PooledDataSource` (un pool síncrono y thread-safe construido encima de un `UnpooledDataSource`) y `JndiDataSourceFactory` (obtiene un `DataSource` externo por JNDI). Conocer sus valores por defecto y el algoritmo del pool es imprescindible para diagnosticar esperas, conexiones "robadas" y errores `Could not get a good connection`.

## Contrato: DataSourceFactory y DataSourceException

`DataSourceFactory` es una interfaz con dos métodos: `void setProperties(Properties props)` y `DataSource getDataSource()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/DataSourceFactory.java`

`DataSourceException` extiende `PersistenceException` y ofrece los cuatro constructores habituales (sin argumentos, mensaje, mensaje + causa, causa). La lanzan las fábricas ante propiedades desconocidas o fallos de JNDI. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/DataSourceException.java`

| Fábrica | DataSource que entrega | Cita |
|---|---|---|
| `UnpooledDataSourceFactory` | `new UnpooledDataSource()` creado en el constructor de la fábrica | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSourceFactory.java` |
| `PooledDataSourceFactory` | `new PooledDataSource()`; la clase extiende `UnpooledDataSourceFactory` y solo sustituye el campo `dataSource` en su constructor | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSourceFactory.java` |
| `JndiDataSourceFactory` | El objeto devuelto por el lookup JNDI (puede quedar `null` si no se da `data_source`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/jndi/JndiDataSourceFactory.java` |

## UnpooledDataSourceFactory: cómo se aplican las propiedades

`setProperties` envuelve el `DataSource` en un `MetaObject` (`SystemMetaObject.forObject(dataSource)`, véase [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md))) y recorre todas las claves del `Properties`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSourceFactory.java`

1. Si la clave empieza por `driver.` (constante `DRIVER_PROPERTY_PREFIX`), se le quita el prefijo y se acumula en un `Properties` aparte de propiedades del driver.
2. Si no, y el `DataSource` tiene setter para ese nombre (`metaDataSource.hasSetter`), el valor (leído como `String`) se convierte y se asigna con `setValue`.
3. En cualquier otro caso se lanza `DataSourceException("Unknown DataSource property: " + propertyName)`.

Al terminar, si se acumuló al menos una propiedad `driver.*`, se asigna el conjunto a la propiedad `driverProperties` del `DataSource`.

La conversión (`convertValue`) mira el tipo del setter: `Integer`/`int` → `Integer.valueOf`, `Long`/`long` → `Long.valueOf`, `Boolean`/`boolean` → `Boolean.valueOf`; cualquier otro tipo recibe el `String` tal cual. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSourceFactory.java`

Como la misma lógica sirve para la fábrica POOLED, los nombres de propiedad válidos son exactamente los setters de la clase concreta (`UnpooledDataSource` o `PooledDataSource`). Nótese que el autocommit se llama `autoCommit` en `UnpooledDataSource` y `defaultAutoCommit` en `PooledDataSource`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSource.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

## UnpooledDataSource

### Propiedades

Ningún campo tiene valor inicial: todos empiezan en `null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSource.java`

| Propiedad (setter) | Tipo | Efecto |
|---|---|---|
| `driver` | `String` | Nombre de la clase del driver JDBC a registrar |
| `url` | `String` | URL pasada a `DriverManager.getConnection(url, props)` |
| `username` | `String` | Si no es `null`, se pone como propiedad `user` |
| `password` | `String` | Si no es `null`, se pone como propiedad `password` |
| `autoCommit` | `Boolean` | Si no es `null` y difiere de `conn.getAutoCommit()`, se llama a `conn.setAutoCommit` |
| `defaultTransactionIsolationLevel` | `Integer` | Si no es `null`, `conn.setTransactionIsolation` |
| `defaultNetworkTimeout` | `Integer` (ms) | Si no es `null`, `conn.setNetworkTimeout(Executors.newSingleThreadExecutor(), valor)` |
| `driverProperties` | `Properties` | Base de las propiedades de conexión (se copian antes de añadir `user`/`password`) |
| `driverClassLoader` | `ClassLoader` | Classloader para cargar la clase del driver |
| `loginTimeout`, `logWriter` | `int`, `PrintWriter` | Delegan en `DriverManager.setLoginTimeout` / `setLogWriter` (estado global de `DriverManager`) |

Constructores: vacío; `(driver, url, username, password)`; `(driver, url, driverProperties)`; y las dos variantes anteriores precedidas de `ClassLoader driverClassLoader`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSource.java`

### Obtención de una conexión

`getConnection()` y `getConnection(username, password)` llaman a `doGetConnection`, que: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSource.java`

1. Construye un `Properties` con `driverProperties` (si hay), más `user` y `password` cuando no son `null`.
2. `initializeDriver()`: registra el driver si no estaba registrado.
3. `DriverManager.getConnection(url, properties)`.
4. `configureConnection(conn)`, en este orden: network timeout, autocommit, nivel de aislamiento (cada uno solo si su propiedad no es `null`).

### Registro de drivers

La clase mantiene un mapa estático `registeredDrivers` (`ConcurrentHashMap<String, Driver>`), que un bloque `static` precarga con todos los drivers de `DriverManager.getDrivers()` indexados por nombre de clase. `initializeDriver()` usa `computeIfAbsent(driver, ...)`: si el driver no está, carga la clase (con `Class.forName(x, true, driverClassLoader)` si hay classloader propio, o con `Resources.classForName(x)` si no), la instancia con su constructor sin argumentos y registra en `DriverManager` un `DriverProxy` que la envuelve. Cualquier fallo se convierte en `SQLException("Error setting driver on UnpooledDataSource.", causa)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSource.java`

`DriverProxy` es una clase interna estática que delega todos los métodos de `Driver` en el driver real, excepto `getParentLogger()`, que devuelve `Logger.getLogger(Logger.GLOBAL_LOGGER_NAME)`. Existe porque `DriverManager` rechaza drivers cargados por un classloader distinto al del llamante; el proxy sí pertenece al classloader de MyBatis. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSource.java`

`unwrap` lanza `SQLException(<nombre de clase> + " is not a wrapper.")` e `isWrapperFor` devuelve siempre `false`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSource.java`

## PooledDataSource

`PooledDataSource` es, según su propio Javadoc, "a simple, synchronous, thread-safe database connection pool". Contiene un `UnpooledDataSource` interno (que crea las conexiones físicas), un `PoolState` (listas y estadísticas), un `ReentrantLock` y una `Condition` asociada a ese lock para las esperas. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

### Parámetros del pool y valores por defecto

| Propiedad | Valor por defecto | Significado |
|---|---|---|
| `poolMaximumActiveConnections` | `10` | Máximo de conexiones activas (prestadas) |
| `poolMaximumIdleConnections` | `5` | Máximo de conexiones ociosas retenidas |
| `poolMaximumCheckoutTime` | `20000` (ms) | Tiempo tras el cual una conexión prestada puede ser reclamada por otro hilo |
| `poolTimeToWait` | `20000` (ms) | Tiempo máximo de cada espera antes de reintentar |
| `poolMaximumLocalBadConnectionTolerance` | `3` | Tolerancia de conexiones malas por petición (se suma a `poolMaximumIdleConnections`, ver abajo) |
| `poolPingQuery` | `"NO PING QUERY SET"` | Consulta de ping |
| `poolPingEnabled` | `false` (campo sin inicializar) | Activa la consulta de ping |
| `poolPingConnectionsNotUsedFor` | `0` (campo sin inicializar) | Milisegundos de inactividad a partir de los cuales se hace ping |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

Además expone, delegando en el `UnpooledDataSource` interno: `driver`, `url`, `username`, `password`, `defaultAutoCommit` (setter con `boolean` primitivo, que llama a `dataSource.setAutoCommit`), `defaultTransactionIsolationLevel`, `driverProperties`, `defaultNetworkTimeout`, y `loginTimeout`/`logWriter` (sobre `DriverManager`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

**Todos los setters llaman a `forceCloseAll()` después de asignar**, con una única excepción: `setPoolMaximumLocalBadConnectionTolerance`, que solo asigna el campo. Es decir, reconfigurar cualquier otro parámetro en caliente vacía el pool. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

`isAutoCommit()` devuelve `boolean` primitivo a partir del `Boolean` del `UnpooledDataSource`; si nunca se fijó (`null`), el unboxing lanzaría `NullPointerException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSource.java`

### Código de tipo de conexión

`assembleConnectionTypeCode(url, username, password)` devuelve `(url + username + password).hashCode()` (concatenación de `String`, por lo que un `null` aporta el texto `"null"`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

- `expectedConnectionTypeCode` se calcula en los cuatro constructores que reciben `driver`/`url` y se **recalcula en cada `forceCloseAll()`**. Los constructores `PooledDataSource()` y `PooledDataSource(UnpooledDataSource)` no lo calculan: queda en `0` hasta que algún setter dispare `forceCloseAll()`.
- En `popConnection`, a cada conexión entregada se le asigna el código calculado con `dataSource.getUrl()` y el `username`/`password` **de la llamada**.
- En `pushConnection`, la conexión solo vuelve a la lista de ociosas si su código coincide con el esperado; si no, se cierra.

Consecuencia observable: `getConnection(username, password)` con credenciales distintas de las configuradas no abre la conexión con esas credenciales (la conexión nueva se crea con `dataSource.getConnection()`, sin argumentos); las credenciales solo alteran el código de tipo, de modo que esa conexión se cerrará al devolverse en lugar de reutilizarse. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

### popConnection: algoritmo de préstamo

`getConnection()` llama a `popConnection(dataSource.getUsername(), dataSource.getPassword()).getProxyConnection()`. `popConnection` anota el instante de inicio `t`, pone `localBadConnectionCount = 0` y `countedWait = false`, y repite un bucle `while (conn == null)`; cada iteración toma el lock y lo libera en `finally`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

Dentro de cada iteración, en este orden:

1. **Hay ociosas** (`!state.idleConnections.isEmpty()`): toma `idleConnections.remove(0)` (la más antigua de la lista; las devoluciones se añaden al final). Log debug `Checked out connection <hash> from pool.`
2. **No hay ociosas y `activeConnections.size() < poolMaximumActiveConnections`**: crea `new PooledConnection(dataSource.getConnection(), this)`. Log debug `Created connection <hash>.`
3. **No se puede crear**: mira solo `activeConnections.get(0)` (la que lleva más tiempo prestada) y su `getCheckoutTime()`:
   - **Si `longestCheckoutTime > poolMaximumCheckoutTime`** (comparación estricta) la reclama: incrementa `claimedOverdueConnectionCount`, suma el tiempo a `accumulatedCheckoutTimeOfOverdueConnections` y a `accumulatedCheckoutTime`, la quita de activas, y si la conexión real no está en autocommit intenta `rollback()` (un `SQLException` aquí solo se loguea como `Bad connection. Could not roll back` y se continúa). Luego envuelve **la misma conexión real** en un `PooledConnection` nuevo, copiándole `createdTimestamp` y `lastUsedTimestamp`, e invalida el envoltorio antiguo (el hilo que lo tenía recibirá `SQLException` en su siguiente uso). Log debug `Claimed overdue connection <hash>.`
   - **Si no**, espera: incrementa `hadToWaitCount` solo la primera vez por petición (`countedWait`), loguea `Waiting as long as <poolTimeToWait> milliseconds for connection.`, y hace `condition.await(poolTimeToWait, MILLISECONDS)`. Si `await` devuelve `false` (timeout) loguea `Wait failed...`. Suma el tiempo esperado a `accumulatedWaitTime`. Si llega `InterruptedException`, restaura el flag de interrupción y hace `break` del bucle.
4. **Validación**, si se obtuvo `conn`:
   - **`conn.isValid()`**: si la conexión real no está en autocommit hace `rollback()`; asigna el código de tipo, `checkoutTimestamp` y `lastUsedTimestamp` a ahora; la añade a `activeConnections`; incrementa `requestCount` y suma `now - t` a `accumulatedRequestTime`.
   - **No válida**: log debug `A bad connection (<hash>) was returned from the pool, getting another connection.`, incrementa `state.badConnectionCount` y `localBadConnectionCount`, pone `conn = null` y, si `localBadConnectionCount > poolMaximumIdleConnections + poolMaximumLocalBadConnectionTolerance`, lanza `SQLException("PooledDataSource: Could not get a good connection to the database.")`. Con los valores por defecto el umbral es 5 + 3 = 8: la excepción salta en la novena conexión mala de una misma petición.

Tras el bucle, si `conn` sigue siendo `null` (solo ocurre por la interrupción) lanza `SQLException("PooledDataSource: Unknown severe error condition.  The connection pool returned a null connection.")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

Tras una espera (con o sin timeout) no se lanza ninguna excepción: el bucle simplemente vuelve a evaluar los pasos 1-3, de modo que una petición puede esperar indefinidamente en tramos de `poolTimeToWait` mientras no haya ociosas, no quepa crear y la activa más antigua no supere `poolMaximumCheckoutTime`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

### pushConnection: algoritmo de devolución

Se invoca cuando el cliente llama a `close()` sobre el proxy. Bajo el lock: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

1. Quita `conn` de `activeConnections`.
2. Si `conn.isValid()`:
   - **Si `idleConnections.size() < poolMaximumIdleConnections` y `conn.getConnectionTypeCode() == expectedConnectionTypeCode`**: suma `conn.getCheckoutTime()` a `accumulatedCheckoutTime`; `rollback()` si no hay autocommit; crea un `PooledConnection` nuevo sobre la misma conexión real, lo añade a `idleConnections`, le copia `createdTimestamp` y `lastUsedTimestamp`; invalida el envoltorio devuelto; log debug `Returned connection <hash> to pool.`; y `condition.signal()` (despierta a un único hilo en espera).
   - **Si no**: suma el tiempo de checkout, `rollback()` si no hay autocommit, **cierra la conexión real**, log debug `Closed connection <hash>.` e invalida el envoltorio. En esta rama no se hace `signal()`.
3. Si no es válida: log debug `A bad connection (<hash>) attempted to return to the pool, discarding connection.` e incrementa `badConnectionCount`. No se cierra explícitamente aquí.

### Ping y validez

`PooledConnection.isValid()` es `valid && realConnection != null && dataSource.pingConnection(this)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledConnection.java`

`pingConnection(conn)`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

1. `result = !realConnection.isClosed()`; si `isClosed()` lanza `SQLException`, `result = false` (log debug `Connection <hash> is BAD: <mensaje>`).
2. Solo si `result && poolPingEnabled && poolPingConnectionsNotUsedFor >= 0 && conn.getTimeElapsedSinceLastUse() > poolPingConnectionsNotUsedFor` se ejecuta la consulta: `createStatement()`, `executeQuery(poolPingQuery).close()`, y `rollback()` si la conexión no está en autocommit. Log debug `Testing connection <hash> ...` antes y `Connection <hash> is GOOD!` después.
3. Si la consulta falla con cualquier `Exception`: `log.warn("Execution of ping query '<query>' failed: <mensaje>")`, se intenta cerrar la conexión real (ignorando errores), `result = false` y log debug `... is BAD: ...`.

Con los valores por defecto (`poolPingEnabled = false`) el ping se reduce a `!isClosed()`. Si se activa sin cambiar `poolPingQuery`, se ejecutará literalmente `NO PING QUERY SET`. Un `poolPingConnectionsNotUsedFor` negativo desactiva la consulta aunque `poolPingEnabled` sea `true`.

### forceCloseAll

Bajo el lock: recalcula `expectedConnectionTypeCode` y recorre primero `activeConnections` y luego `idleConnections` de atrás hacia delante; para cada una la quita de la lista, la invalida, hace `rollback()` si no está en autocommit y cierra la conexión real. Cualquier excepción por conexión se ignora. Al salir del lock loguea en debug `PooledDataSource forcefully closed/removed all connections.` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

Además de los setters, lo invoca `finalize()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

### Otros métodos

- `PooledDataSource.unwrapConnection(Connection)` (estático): si el objeto es un proxy JDK cuyo `InvocationHandler` es un `PooledConnection`, devuelve la conexión real; si no, devuelve el argumento. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`
- `unwrap` lanza `SQLException(<clase> + " is not a wrapper.")`; `isWrapperFor` devuelve `false`; `getParentLogger` devuelve el logger global. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`
- `getPoolState()` devuelve el `PoolState` vivo (no una copia). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`

## PooledConnection

Clase de visibilidad de paquete que implementa `InvocationHandler`. En el constructor guarda el `hashCode` de la conexión real, fija `createdTimestamp` y `lastUsedTimestamp` a ahora, `valid = true`, y crea un proxy JDK de `Connection` (`IFACES = { Connection.class }`, classloader de `Connection`) cuyo handler es él mismo. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledConnection.java`

`invoke`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledConnection.java`

- Si el método se llama `close` (constante `CLOSE`), llama a `dataSource.pushConnection(this)` y devuelve `null`: la conexión real no se cierra, vuelve al pool.
- Para cualquier otro método cuya clase declarante no sea `Object`, ejecuta `checkConnection()`, que lanza `SQLException("Error accessing PooledConnection. Connection is invalid.")` si `valid` es `false`. Los métodos de `Object` (`toString`, etc.) se saltan la comprobación.
- Delega en la conexión real; cualquier `Throwable` se desenvuelve con `ExceptionUtil.unwrapThrowable`.

Otros detalles: `getRealHashCode()` devuelve 0 si la conexión real es `null`; `getTimeElapsedSinceLastUse()`, `getAge()` y `getCheckoutTime()` son `currentTimeMillis()` menos el timestamp respectivo; `equals` compara por `hashCode` de la conexión real (contra otro `PooledConnection`) o por `hashCode` guardado (contra un `Connection`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledConnection.java`

## PoolState: estadísticas

Mantiene `idleConnections` y `activeConnections` (ambas `ArrayList`) y los contadores `requestCount`, `accumulatedRequestTime`, `accumulatedCheckoutTime`, `claimedOverdueConnectionCount`, `accumulatedCheckoutTimeOfOverdueConnections`, `accumulatedWaitTime`, `hadToWaitCount` y `badConnectionCount`, todos `protected` y modificados directamente por `PooledDataSource`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PoolState.java`

| Getter | Cálculo |
|---|---|
| `getAverageRequestTime()` | `accumulatedRequestTime / requestCount` (0 si `requestCount == 0`) |
| `getAverageCheckoutTime()` | `accumulatedCheckoutTime / requestCount` (0 si `requestCount == 0`) |
| `getAverageWaitTime()` | `accumulatedWaitTime / hadToWaitCount` (0 si `hadToWaitCount == 0`) |
| `getAverageOverdueCheckoutTime()` | `accumulatedCheckoutTimeOfOverdueConnections / claimedOverdueConnectionCount` (0 si no hay reclamadas) |
| `getIdleConnectionCount()` / `getActiveConnectionCount()` | tamaño de cada lista |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PoolState.java`

`PoolState` usa su propio `ReentrantLock`, distinto del lock de `PooledDataSource`; el comentario del código advierte de que "This lock does not guarantee consistency" porque los campos pueden modificarse desde `PooledDataSource` después de devolver la instancia. `toString()` vuelca un bloque `===CONFIGURATION===` (driver, url, usuario, contraseña enmascarada como `************` o `NULL`, y los parámetros del pool) y un bloque `---STATUS---` con los contadores. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PoolState.java`

## JndiDataSourceFactory

| Constante | Clave | Uso |
|---|---|---|
| `INITIAL_CONTEXT` | `initial_context` | Nombre del contexto en el que buscar el `DataSource` (opcional) |
| `DATA_SOURCE` | `data_source` | Nombre JNDI del `DataSource` |
| `ENV_PREFIX` | `env.` | Las claves con este prefijo se pasan (sin el prefijo) como entorno del `InitialContext` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/jndi/JndiDataSourceFactory.java`

`setProperties`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/jndi/JndiDataSourceFactory.java`

1. `getEnvProperties` recoge las claves `env.*`; devuelve `null` si no hay ninguna. Con `null` se usa `new InitialContext()`; en caso contrario `new InitialContext(env)`.
2. Si existen **ambas** claves `initial_context` y `data_source`: primero `initCtx.lookup(initial_context)` (convertido a `Context`) y sobre ese contexto `lookup(data_source)`.
3. Si solo existe `data_source`: `initCtx.lookup(data_source)` directamente.
4. Si no existe `data_source`, no se hace ningún lookup y `getDataSource()` devolverá `null` sin error.
5. Un `NamingException` se envuelve en `DataSourceException("There was an error configuring JndiDataSourceTransactionPool. Cause: " + e, e)`.

A diferencia de las otras fábricas, aquí las claves desconocidas se ignoran en silencio.

## Observaciones

- Un `PooledDataSource` creado con el constructor vacío o con `PooledDataSource(UnpooledDataSource)` y al que no se le llame ningún setter que dispare `forceCloseAll()` conserva `expectedConnectionTypeCode = 0`; como las conexiones prestadas llevan `(url + username + password).hashCode()`, `pushConnection` las cerrará en vez de guardarlas como ociosas (salvo que ese hash sea 0). Al configurarse por la fábrica esto no ocurre porque cada setter recalcula el código. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/pooled/PooledDataSource.java`
- El mensaje de error de JNDI menciona `JndiDataSourceTransactionPool`, un nombre que no corresponde a ninguna clase del paquete. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/jndi/JndiDataSourceFactory.java`
- `defaultNetworkTimeout` crea un `Executors.newSingleThreadExecutor()` nuevo por cada conexión configurada y no guarda referencia para cerrarlo. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/datasource/unpooled/UnpooledDataSource.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión general; el DataSource forma parte del `Environment`
- [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)) — las `Transaction` obtienen su conexión del DataSource descrito aquí
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — donde se instancia la `DataSourceFactory` y se le pasan las propiedades
- [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) — `MetaObject` es el mecanismo con el que la fábrica asigna las propiedades
- [[logging|Logging]] ([Logging](../concepts/logging.md)) — `PooledDataSource` loguea a nivel debug/warn mediante `LogFactory`
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — referencia de configuración

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: `src/main/java/org/apache/ibatis/datasource/DataSourceFactory.java`, `DataSourceException.java`, `unpooled/UnpooledDataSource.java`, `unpooled/UnpooledDataSourceFactory.java`, `pooled/PooledDataSource.java`, `pooled/PooledDataSourceFactory.java`, `pooled/PooledConnection.java`, `pooled/PoolState.java`, `jndi/JndiDataSourceFactory.java`
