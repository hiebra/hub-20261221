---
title: "Logging"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, logging, jdbc-logging, proxies, slf4j, log4j]
aliases: [Log, LogFactory, LogException, BaseJdbcLogger, ConnectionLogger, PreparedStatementLogger, StatementLogger, ResultSetLogger, Slf4jImpl, StdOutImpl, MARKER]
confidence: medium-high
volatility: warm
summary: "MyBatis define su propia interfaz Log y un LogFactory que al cargarse prueba adaptadores en orden fijo (SLF4J, Commons Logging, Log4j 2, Log4j, JDK, sin logging) y se queda con el primero que funciona. El subpaquete logging/jdbc envuelve Connection, Statement, PreparedStatement y ResultSet en proxies que loguean SQL y parámetros a nivel debug y filas a nivel trace, con prefijos ==> y <==."
---

# Logging

> El paquete `org.apache.ibatis.logging` aísla a MyBatis de cualquier framework de logging concreto: todo el código interno escribe contra la interfaz `Log`, y `LogFactory` decide una sola vez qué adaptador usar. El subpaquete `logging.jdbc` aporta proxies JDK sobre los objetos JDBC que producen las conocidas líneas `==>  Preparing:`, `==> Parameters:` y `<==      Total:`. Importa conocer el orden de detección (determina a dónde va el log cuando hay varios frameworks en el classpath) y los niveles exactos (qué aparece con debug y qué solo con trace).

## La interfaz Log

`Log` declara solo siete métodos: `isDebugEnabled()`, `isTraceEnabled()`, `error(String, Throwable)`, `error(String)`, `debug(String)`, `trace(String)` y `warn(String)`. No hay nivel info ni comprobaciones `isWarnEnabled`/`isErrorEnabled`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/Log.java`

`LogException` extiende `PersistenceException` con los cuatro constructores habituales. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/LogException.java`

## LogFactory

`LogFactory` es una clase `final` con constructor privado; todo su estado es estático: el campo `logConstructor` (un `Constructor<? extends Log>` que recibe un `String`), un `ReentrantLock` y la constante pública `MARKER = "MYBATIS"`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/LogFactory.java`

### Orden exacto de detección

El bloque `static` ejecuta seis `tryImplementation(...)` en este orden: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/LogFactory.java`

| # | Método | Clase adaptadora |
|---|---|---|
| 1 | `useSlf4jLogging` | `org.apache.ibatis.logging.slf4j.Slf4jImpl` |
| 2 | `useCommonsLogging` | `org.apache.ibatis.logging.commons.JakartaCommonsLoggingImpl` |
| 3 | `useLog4J2Logging` | `org.apache.ibatis.logging.log4j2.Log4j2Impl` |
| 4 | `useLog4JLogging` (marcado `@Deprecated`, "Since 3.5.9") | `org.apache.ibatis.logging.log4j.Log4jImpl` |
| 5 | `useJdkLogging` | `org.apache.ibatis.logging.jdk14.Jdk14LoggingImpl` |
| 6 | `useNoLogging` | `org.apache.ibatis.logging.nologging.NoLoggingImpl` |

`tryImplementation(Runnable)` solo ejecuta el runnable si `logConstructor == null`, y traga cualquier `Throwable`. Por tanto gana el primer adaptador cuya clase carga y cuyo constructor funciona; los siguientes ni se intentan. `StdOutImpl` **no** participa en la detección automática: solo se activa con `useStdOutLogging()` o como implementación personalizada. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/LogFactory.java`

### setImplementation

Todos los `useXxx` (y `useCustomLogging(Class<? extends Log>)`) delegan en `setImplementation(implClass)`, que bajo el lock: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/LogFactory.java`

1. Obtiene el constructor `implClass.getConstructor(String.class)` (el adaptador debe tener un constructor público con un `String`).
2. Crea una instancia de prueba con el nombre `LogFactory.class.getName()`.
3. Si esa instancia tiene debug activo, loguea `Logging initialized using '<implClass>' adapter.`
4. Guarda el constructor en `logConstructor`.

Cualquier `Throwable` se envuelve en `LogException("Error setting Log implementation.  Cause: " + t, t)`. Durante la detección automática esa excepción es la que `tryImplementation` ignora.

Los métodos `useXxx` son públicos y, a diferencia de `tryImplementation`, **no** comprueban si ya hay implementación: llamarlos después sustituye la elegida. Es lo que hace `Configuration.setLogImpl(logImpl)` cuando `logImpl` no es `null`: guarda la clase y llama a `LogFactory.useCustomLogging`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/LogFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

El cambio solo afecta a los `Log` que se creen a partir de ese momento: los ya obtenidos (habitualmente guardados en campos `static final`) conservan su adaptador original, porque `getLog` crea una instancia nueva en cada llamada y no hay registro de las anteriores. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/LogFactory.java`

### getLog

`getLog(Class<?>)` delega en `getLog(clazz.getName())`, que hace `logConstructor.newInstance(logger)`; un fallo produce `LogException("Error creating logger for logger " + logger + ".  Cause: " + t, t)`. No hay caché de instancias. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/LogFactory.java`

## Adaptadores

| Adaptador | Backend | debug / trace | error / warn | Marker `MYBATIS` | Notas | Cita |
|---|---|---|---|---|---|---|
| `Slf4jImpl` | `org.slf4j.LoggerFactory.getLogger(clazz)` | delega | delega | según delegado | Elige delegado en el constructor (ver abajo) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/slf4j/Slf4jImpl.java` |
| `Slf4jLocationAwareLoggerImpl` | `LocationAwareLogger.log(MARKER, FQCN, nivel, s, null, e)` | `DEBUG_INT` / `TRACE_INT` | `ERROR_INT` / `WARN_INT` | Sí | `FQCN = Slf4jImpl.class.getName()`; clase de visibilidad de paquete | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/slf4j/Slf4jLocationAwareLoggerImpl.java` |
| `Slf4jLoggerImpl` | `org.slf4j.Logger` | `debug` / `trace` | `error` / `warn` | No | Clase de visibilidad de paquete | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/slf4j/Slf4jLoggerImpl.java` |
| `JakartaCommonsLoggingImpl` | `org.apache.commons.logging.LogFactory.getLog(clazz)` | `debug` / `trace` | `error` / `warn` | No | Delegación directa | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/commons/JakartaCommonsLoggingImpl.java` |
| `Log4j2Impl` | `LogManager.getLogger(clazz)` | delega | delega | según delegado | Elige delegado en el constructor (ver abajo) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j2/Log4j2Impl.java` |
| `Log4j2AbstractLoggerImpl` | `ExtendedLoggerWrapper.logIfEnabled(FQCN, nivel, MARKER, new SimpleMessage(s), e)` | `Level.DEBUG` / `Level.TRACE` | `Level.ERROR` / `Level.WARN` | Sí | `FQCN = Log4j2Impl.class.getName()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j2/Log4j2AbstractLoggerImpl.java` |
| `Log4j2LoggerImpl` | `org.apache.logging.log4j.Logger` | `debug(MARKER, s)` / `trace(MARKER, s)` | `error(MARKER, ...)` / `warn(MARKER, s)` | Sí | — | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j2/Log4j2LoggerImpl.java` |
| `Log4jImpl` | `org.apache.log4j.Logger.getLogger(clazz)`, `log.log(FQCN, nivel, s, e)` | `Level.DEBUG` / `Level.TRACE` | `Level.ERROR` / `Level.WARN` | No | `@Deprecated` desde 3.5.9; `FQCN = Log4jImpl.class.getName()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j/Log4jImpl.java` |
| `Jdk14LoggingImpl` | `java.util.logging.Logger.getLogger(clazz)` | `Level.FINE` / `Level.FINER` | `Level.SEVERE` / `Level.WARNING` | No | `isDebugEnabled` = `isLoggable(FINE)`, `isTraceEnabled` = `isLoggable(FINER)` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdk14/Jdk14LoggingImpl.java` |
| `StdOutImpl` | `System.out` / `System.err` | `System.out.println` | `error` → `System.err` (más `printStackTrace(System.err)` si hay excepción); `warn` → `System.out` | No | `isDebugEnabled` e `isTraceEnabled` devuelven siempre `true`; ignora el nombre del logger | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/stdout/StdOutImpl.java` |
| `NoLoggingImpl` | ninguno | no hace nada | no hace nada | No | `isDebugEnabled` e `isTraceEnabled` devuelven siempre `false` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/nologging/NoLoggingImpl.java` |

**Selección de delegado en `Slf4jImpl`**: si el `Logger` obtenido es `LocationAwareLogger`, comprueba por reflexión que su clase tenga el método `log(Marker, String, int, String, Object[], Throwable)` (firma de slf4j >= 1.6, según el comentario) y en ese caso usa `Slf4jLocationAwareLoggerImpl`. Si no es `LocationAwareLogger`, o la comprobación lanza `SecurityException`/`NoSuchMethodException`, usa `Slf4jLoggerImpl`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/slf4j/Slf4jImpl.java`

**Selección de delegado en `Log4j2Impl`**: si el `Logger` es `AbstractLogger` usa `Log4j2AbstractLoggerImpl`; si no, `Log4j2LoggerImpl`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j2/Log4j2Impl.java`

El `FQCN` que pasan los adaptadores "location aware" sirve para que el backend atribuya la línea de log al llamante y no al propio adaptador. El marker se obtiene de `LogFactory.MARKER` mediante `MarkerFactory.getMarker` (SLF4J) o `MarkerManager.getMarker` (Log4j 2). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/slf4j/Slf4jLocationAwareLoggerImpl.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j2/Log4j2AbstractLoggerImpl.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j2/Log4j2LoggerImpl.java`

## Logging JDBC (logging/jdbc)

Cuatro clases `final` que extienden `BaseJdbcLogger` e implementan `InvocationHandler`. Cada una tiene constructor privado y un `newInstance(...)` estático que crea un proxy JDK. La cadena arranca en `BaseExecutor.getConnection(Log statementLog)`: solo si `statementLog.isDebugEnabled()` devuelve `ConnectionLogger.newInstance(connection, statementLog, queryStack)`; si no, entrega la conexión sin envolver y no se crea ningún proxy (véase [[executors|Executors]] ([Executors](../concepts/executors.md))). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

| Clase | Interfaces del proxy | Objeto real accesible con | Cita |
|---|---|---|---|
| `ConnectionLogger` | `Connection` | `getConnection()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ConnectionLogger.java` |
| `PreparedStatementLogger` | `PreparedStatement`, `CallableStatement` | `getPreparedStatement()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/PreparedStatementLogger.java` |
| `StatementLogger` | `Statement` | `getStatement()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/StatementLogger.java` |
| `ResultSetLogger` | `ResultSet` | `getRs()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ResultSetLogger.java` |

En los cuatro, `invoke` empieza igual: si el método está declarado en `Object`, se invoca sobre el propio handler (`method.invoke(this, params)`), no sobre el objeto JDBC. Y cualquier `Throwable` se relanza tras `ExceptionUtil.unwrapThrowable`.

### BaseJdbcLogger

**Constructor** `(Log log, int queryStack)`: guarda el log como `statementLog`; si `queryStack == 0` lo sustituye por `1`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/BaseJdbcLogger.java`

**Conjuntos de métodos** (estáticos): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/BaseJdbcLogger.java`

- `SET_METHODS`: se calcula por reflexión como los nombres de los métodos declarados en `PreparedStatement` cuyo nombre empieza por `set` y que tienen **más de un parámetro**.
- `EXECUTE_METHODS`: exactamente `execute`, `executeUpdate`, `executeQuery` y `addBatch`.

**Prefijo**: `prefix(isInput)` construye un array de `queryStack * 2 + 2` caracteres relleno de `=`, pone un espacio en la última posición y, si es entrada, `>` en la penúltima; si es salida, `<` en la primera. Con `queryStack = 1` resulta `==> ` (entrada) y `<== ` (salida); con `queryStack = 2`, `====> ` y `<==== `. Así las consultas anidadas se distinguen por la longitud de la flecha. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/BaseJdbcLogger.java`

**Emisión**: `debug(text, input)` y `trace(text, input)` comprueban el nivel correspondiente en `statementLog` y escriben `prefix(input) + text`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/BaseJdbcLogger.java`

**Registro de parámetros**: `setColumn(key, value)` guarda en un mapa y en dos listas paralelas (nombres y valores); `clearColumnInfo()` vacía las tres. `getParameterValueString()` recorre los valores: `null` se pinta como `null`; el resto como `<valor>(<SimpleName de la clase>)`, y devuelve la lista separada por `, ` sin los corchetes. `objectValueString` trata especialmente `java.sql.Array`: usa `ArrayUtil.toString(array.getArray())` y, si eso lanza `SQLException`, cae a `toString()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/BaseJdbcLogger.java`

**SQL en una línea**: `removeExtraWhitespace` delega en `SqlSourceBuilder.removeExtraWhitespaces`, que hace `original.replaceAll("\\s+", " ").trim()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/BaseJdbcLogger.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/SqlSourceBuilder.java`

### ConnectionLogger

| Método interceptado | Qué hace |
|---|---|
| `prepareStatement`, `prepareCall` | Si debug está activo, loguea (entrada) `" Preparing: " + SQL sin espacios sobrantes` usando `params[0]`; invoca el método real y devuelve `PreparedStatementLogger.newInstance(stmt, statementLog, queryStack)` |
| `createStatement` | Invoca el método real y devuelve `StatementLogger.newInstance(stmt, statementLog, queryStack)`; no loguea nada |
| cualquier otro | Delegación directa en la conexión real |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ConnectionLogger.java`

La línea resultante con `queryStack = 1` es `==>  Preparing: select ...` (dos espacios: el del prefijo y el inicial del texto).

### PreparedStatementLogger

Las comprobaciones se hacen en este orden: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/PreparedStatementLogger.java`

| Condición sobre el nombre del método | Qué hace |
|---|---|
| Está en `EXECUTE_METHODS` | Si debug está activo, loguea (entrada) `"Parameters: " + getParameterValueString()`. Después **siempre** `clearColumnInfo()`. Si es `executeQuery`, envuelve el `ResultSet` devuelto en `ResultSetLogger` (o devuelve `null` si es `null`); para los demás devuelve el resultado real |
| Está en `SET_METHODS` | Registra el parámetro: `setColumn(params[0], null)` si el método es `setNull`, `setColumn(params[0], params[1])` en otro caso; luego invoca el método real |
| `getResultSet` | Envuelve el `ResultSet` en `ResultSetLogger` (o `null`) |
| `getUpdateCount` | Invoca el real; si el resultado es distinto de `-1`, loguea a debug (salida) `"   Updates: " + updateCount`; devuelve el valor |
| cualquier otro | Delegación directa |

Ejemplo de línea de parámetros: `==> Parameters: 1(Integer), foo(String), null`.

### StatementLogger

| Condición | Qué hace |
|---|---|
| Está en `EXECUTE_METHODS` | Si debug está activo, loguea (entrada) `" Executing: " + SQL sin espacios sobrantes` usando `params[0]`. `executeQuery` devuelve el `ResultSet` envuelto en `ResultSetLogger` (o `null`); el resto, el resultado real |
| `getResultSet` | Envuelve en `ResultSetLogger` (o `null`) |
| cualquier otro | Delegación directa |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/StatementLogger.java`

A diferencia de `PreparedStatementLogger`, no intercepta `getUpdateCount`, así que con `Statement` simple no aparece la línea `Updates:`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/StatementLogger.java`

### ResultSetLogger

**Tipos BLOB** (`BLOB_TYPES`, constantes de `java.sql.Types`): `BINARY`, `BLOB`, `CLOB`, `LONGNVARCHAR`, `LONGVARBINARY`, `LONGVARCHAR`, `NCLOB`, `VARBINARY`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ResultSetLogger.java`

`invoke` siempre ejecuta primero el método real sobre el `ResultSet`. Solo si el método es `next`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ResultSetLogger.java`

- **Devuelve `true`**: incrementa el contador `rows`. Si **trace** está activo: obtiene el `ResultSetMetaData`; la primera vez (`first`) imprime la cabecera con `printColumnHeaders`; y siempre imprime la fila con `printColumnValues`.
- **Devuelve `false`**: loguea a **debug** (salida) `"     Total: " + rows`.

Después de cualquier método (no solo `next`) llama a `clearColumnInfo()` y devuelve el resultado real.

| Línea | Nivel | Texto | Detalle |
|---|---|---|---|
| Cabecera | trace | `"   Columns: "` + etiquetas (`getColumnLabel`) separadas por `, ` | Durante este recorrido se anotan en `blobColumns` los índices cuyo `getColumnType` está en `BLOB_TYPES` |
| Fila | trace | `"       Row: "` + valores separados por `, ` | Columna BLOB → `<<BLOB>>`; el resto → `rs.getString(i)`; si `getString` lanza `SQLException` → `<<Cannot Display>>` |
| Total | debug | `"     Total: "` + número de filas | Se emite cuando `next()` devuelve `false` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ResultSetLogger.java`

### Resumen: qué se ve en cada nivel

| Nivel del logger del statement | Líneas |
|---|---|
| debug | `==>  Preparing: ...`, `==> Parameters: ...`, `==>  Executing: ...` (Statement simple), `<==    Updates: n`, `<==      Total: n` |
| trace (además) | `<==    Columns: ...`, `<==        Row: ...` |
| por debajo de debug | Nada: ni siquiera se crea el proxy de conexión |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ConnectionLogger.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/PreparedStatementLogger.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/StatementLogger.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ResultSetLogger.java`

## Observaciones

- La detección de columnas BLOB ocurre dentro de `printColumnHeaders`, que solo se ejecuta con trace activo y en la primera fila en que lo esté. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ResultSetLogger.java`
- El contador `rows` cuenta llamadas a `next()` con resultado `true`, se esté o no en trace; el `Total` refleja las filas recorridas por quien consume el `ResultSet`, no necesariamente todas las del resultado. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/ResultSetLogger.java`
- `SET_METHODS` exige más de un parámetro, por lo que solo entran setters "posicionales" de `PreparedStatement`; los setters declarados en `CallableStatement` (por nombre de parámetro) no forman parte del conjunto salvo que compartan nombre con uno de `PreparedStatement`, ya que la comparación es solo por nombre de método. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/BaseJdbcLogger.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/jdbc/PreparedStatementLogger.java`
- `Slf4jLoggerImpl` y `JakartaCommonsLoggingImpl`, `Log4jImpl` y `Jdk14LoggingImpl` no usan el marker `MYBATIS`; solo los dos delegados de Log4j 2 y el delegado location-aware de SLF4J lo adjuntan. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/slf4j/Slf4jLoggerImpl.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/log4j2/Log4j2LoggerImpl.java`
- `StdOutImpl.warn` escribe en `System.out`, no en `System.err`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/logging/stdout/StdOutImpl.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión general de las capas
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — `BaseExecutor.getConnection` decide si envolver la conexión en `ConnectionLogger` y aporta el `queryStack`
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — quienes llaman a `prepareStatement`, a los `setXxx` y a `execute` sobre los proxies
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — cada `MappedStatement` lleva su `statementLog`
- [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)) — `PooledDataSource` es un consumidor típico de `LogFactory`
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — settings `logImpl` y `logPrefix`

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: `src/main/java/org/apache/ibatis/logging/Log.java`, `LogFactory.java`, `LogException.java`, `slf4j/Slf4jImpl.java`, `slf4j/Slf4jLocationAwareLoggerImpl.java`, `slf4j/Slf4jLoggerImpl.java`, `commons/JakartaCommonsLoggingImpl.java`, `log4j2/Log4j2Impl.java`, `log4j2/Log4j2AbstractLoggerImpl.java`, `log4j2/Log4j2LoggerImpl.java`, `log4j/Log4jImpl.java`, `jdk14/Jdk14LoggingImpl.java`, `stdout/StdOutImpl.java`, `nologging/NoLoggingImpl.java`, `jdbc/BaseJdbcLogger.java`, `jdbc/ConnectionLogger.java`, `jdbc/PreparedStatementLogger.java`, `jdbc/StatementLogger.java`, `jdbc/ResultSetLogger.java`; y fuera del paquete `session/Configuration.java`, `executor/BaseExecutor.java`, `builder/SqlSourceBuilder.java`
