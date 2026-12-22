---
title: "Transacciones"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, transaction, jdbc, managed, autocommit]
aliases: [Transaction, TransactionFactory, JdbcTransaction, JdbcTransactionFactory, ManagedTransaction, ManagedTransactionFactory, TransactionException]
confidence: medium-high
volatility: warm
summary: "Una Transaction envuelve la conexión JDBC y su ciclo de vida (obtención perezosa, commit, rollback, close, timeout). Hay dos implementaciones: JdbcTransaction, que usa commit/rollback de JDBC y admite la propiedad skipSetAutoCommitOnClose (false por defecto), y ManagedTransaction, que ignora commit/rollback y admite closeConnection (true por defecto)."
---

# Transacciones

> El paquete `org.apache.ibatis.transaction` es pequeño: una interfaz `Transaction` que envuelve una conexión, una `TransactionFactory` que la crea, y dos parejas de implementación (`jdbc` y `managed`). El executor nunca habla con el `DataSource`: pide la conexión a la `Transaction` y delega en ella commit, rollback, cierre y timeout, de modo que cambiar de fábrica cambia quién controla realmente la transacción.

## Piezas del paquete

| Clase | Papel |
|---|---|
| `Transaction` | Interfaz que envuelve una conexión: `getConnection()`, `commit()`, `rollback()`, `close()`, `getTimeout()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/Transaction.java` |
| `TransactionFactory` | Interfaz que crea `Transaction` a partir de una conexión o de un `DataSource`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/TransactionFactory.java` |
| `TransactionException` | Excepción del paquete; extiende `PersistenceException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/TransactionException.java` |
| `JdbcTransaction` | Usa directamente commit/rollback de JDBC sobre la conexión. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java` |
| `JdbcTransactionFactory` | Crea `JdbcTransaction`; alias `JDBC`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransactionFactory.java` |
| `ManagedTransaction` | Deja commit/rollback a un gestor externo (contenedor). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransaction.java` |
| `ManagedTransactionFactory` | Crea `ManagedTransaction`; alias `MANAGED`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransactionFactory.java` |

Los alias `JDBC` → `JdbcTransactionFactory` y `MANAGED` → `ManagedTransactionFactory` se registran en el constructor de `Configuration`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

## La interfaz Transaction

Según su Javadoc, envuelve una conexión de base de datos y gestiona su ciclo de vida: creación, preparación, commit/rollback y cierre. Los cinco métodos declaran `throws SQLException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/Transaction.java`

| Método | Contrato |
|---|---|
| `Connection getConnection()` | Devuelve la conexión interna |
| `void commit()` | Commit de la conexión interna |
| `void rollback()` | Rollback de la conexión interna |
| `void close()` | Cierra la conexión interna |
| `Integer getTimeout()` | Timeout de la transacción "si está establecido"; puede ser `null` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/Transaction.java`

## La interfaz TransactionFactory

| Método | Notas |
|---|---|
| `default void setProperties(Properties props)` | Implementación por defecto vacía (NOP) |
| `Transaction newTransaction(Connection conn)` | A partir de una conexión existente (desde 3.1.0) |
| `Transaction newTransaction(DataSource dataSource, TransactionIsolationLevel level, boolean autoCommit)` | A partir de un `DataSource`, con nivel de aislamiento y autocommit deseados (desde 3.1.0) |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/TransactionFactory.java`

## Propiedades admitidas y valores por defecto

| Fábrica | Propiedad | Por defecto | Conversión | Efecto |
|---|---|---|---|---|
| `JdbcTransactionFactory` | `skipSetAutoCommitOnClose` | `false` | `Boolean.parseBoolean` | Si es `true`, `close()` no restablece autocommit a `true` antes de cerrar |
| `ManagedTransactionFactory` | `closeConnection` | `true` | `Boolean.parseBoolean` | Si es `false`, `close()` no cierra la conexión |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransactionFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransactionFactory.java`

En ambas fábricas `setProperties` tolera `props == null` (no hace nada) y solo modifica el campo si la propiedad está presente; cualquier otra propiedad se ignora. Como se usa `Boolean.parseBoolean`, todo valor que no sea `"true"` (sin distinguir mayúsculas) equivale a `false`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransactionFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransactionFactory.java`

## JdbcTransaction

Campos (`protected`): `connection`, `dataSource`, `level`, `autoCommit`, `skipSetAutoCommitOnClose`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`

| Constructor | Estado resultante |
|---|---|
| `JdbcTransaction(DataSource ds, TransactionIsolationLevel desiredLevel, boolean desiredAutoCommit)` | Delega en el de cuatro argumentos con `skipSetAutoCommitOnClose = false` |
| `JdbcTransaction(DataSource ds, TransactionIsolationLevel desiredLevel, boolean desiredAutoCommit, boolean skipSetAutoCommitOnClose)` | Guarda los cuatro valores; la conexión queda sin abrir |
| `JdbcTransaction(Connection connection)` | Solo guarda la conexión; `dataSource` y `level` quedan en `null`, `autoCommit` y `skipSetAutoCommitOnClose` en `false` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`

Comportamiento de cada método:

- **`getConnection()`**: apertura perezosa. Si `connection == null` llama a `openConnection()`; después devuelve la conexión.
- **`openConnection()`**: `connection = dataSource.getConnection()`; si `level != null`, `connection.setTransactionIsolation(level.getLevel())`; por último `setDesiredAutoCommit(autoCommit)`.
- **`setDesiredAutoCommit(desired)`**: solo llama a `connection.setAutoCommit(desired)` si `connection.getAutoCommit() != desired`. Una `SQLException` se convierte en `TransactionException` con el mensaje `"Error configuring AutoCommit.  Your driver may not support getAutoCommit() or setAutoCommit(). Requested setting: " + desiredAutoCommit + ".  Cause: " + e`.
- **`commit()`**: llama a `connection.commit()` solo si `connection != null && !connection.getAutoCommit()`.
- **`rollback()`**: llama a `connection.rollback()` solo si `connection != null && !connection.getAutoCommit()`.
- **`close()`**: si `connection != null`, llama a `resetAutoCommit()` y después a `connection.close()`. No pone el campo a `null`.
- **`resetAutoCommit()`**: si `!skipSetAutoCommitOnClose && !connection.getAutoCommit()`, llama a `connection.setAutoCommit(true)`. Una `SQLException` aquí se traga: solo se registra en debug (`"Error resetting autocommit to true before closing the connection.  Cause: " + e`).
- **`getTimeout()`**: devuelve siempre `null`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`

Consecuencias que se leen del código:

- Si nunca se pidió la conexión, `commit`, `rollback` y `close` no hacen nada (ni siquiera abren una conexión). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`
- Con autocommit activo en la conexión, `commit` y `rollback` son no-ops; la decisión se toma consultando la conexión real (`connection.getAutoCommit()`), no el campo `autoCommit`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`
- Cuando la transacción se crea a partir de una conexión existente no se llama nunca a `openConnection()`, así que no se toca ni el aislamiento ni el autocommit de esa conexión al empezar; pero `close()` sí puede ponerle autocommit a `true` y la cierra. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`
- El motivo de restablecer autocommit, según el comentario del código: MyBatis no hace commit/rollback si solo hubo selects, algunas bases de datos inician transacción con un select y exigen commit/rollback antes de cerrar; poner autocommit a `true` es el rodeo. El mismo comentario indica que Sybase lanza una excepción ahí; `skipSetAutoCommitOnClose` permite saltarse ese paso. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`

Mensajes de log (nivel debug): `"Opening JDBC Connection"`, `"Setting autocommit to <valor> on JDBC Connection [<conn>]"`, `"Committing JDBC Connection [<conn>]"`, `"Rolling back JDBC Connection [<conn>]"`, `"Resetting autocommit to true on JDBC Connection [<conn>]"`, `"Closing JDBC Connection [<conn>]"`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`

### JdbcTransactionFactory

- `newTransaction(Connection conn)` → `new JdbcTransaction(conn)`. La propiedad `skipSetAutoCommitOnClose` **no** se propaga por este camino (el constructor de un argumento la deja en `false`).
- `newTransaction(DataSource ds, TransactionIsolationLevel level, boolean autoCommit)` → `new JdbcTransaction(ds, level, autoCommit, skipSetAutoCommitOnClose)`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransactionFactory.java`

## ManagedTransaction

Campos (`private`): `dataSource`, `level`, `connection` y `closeConnection` (`final`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransaction.java`

| Constructor | Estado resultante |
|---|---|
| `ManagedTransaction(Connection connection, boolean closeConnection)` | Conexión ya dada |
| `ManagedTransaction(DataSource ds, TransactionIsolationLevel level, boolean closeConnection)` | Conexión sin abrir |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransaction.java`

- **`getConnection()`**: apertura perezosa mediante `openConnection()` si la conexión es `null`.
- **`openConnection()`**: `dataSource.getConnection()` y, si `level != null`, `connection.setTransactionIsolation(level.getLevel())`. No toca el autocommit.
- **`commit()`** y **`rollback()`**: cuerpo vacío (`// Does nothing`).
- **`close()`**: cierra la conexión solo si `closeConnection && connection != null`.
- **`getTimeout()`**: devuelve siempre `null`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransaction.java`

### ManagedTransactionFactory

- Campo `closeConnection` inicializado a `true`.
- `newTransaction(Connection conn)` → `new ManagedTransaction(conn, closeConnection)`.
- `newTransaction(DataSource ds, TransactionIsolationLevel level, boolean autoCommit)` → `new ManagedTransaction(ds, level, closeConnection)`: el argumento `autoCommit` se descarta.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransactionFactory.java`

Hay una incoherencia entre comentario y código: el comentario de ese método dice "Silently ignores autocommit and isolation level", pero el `level` sí se pasa al constructor y `ManagedTransaction.openConnection()` lo aplica con `setTransactionIsolation` cuando no es `null`. Lo único que se ignora de verdad es `autoCommit`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransactionFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransaction.java`

## Comparación Jdbc frente a Managed

| Aspecto | `JdbcTransaction` | `ManagedTransaction` |
|---|---|---|
| Obtención de conexión | Perezosa, en `getConnection()` | Perezosa, en `getConnection()` |
| Nivel de aislamiento | Se aplica al abrir si `level != null` | Se aplica al abrir si `level != null` |
| Autocommit | Se ajusta al valor deseado al abrir | No se toca |
| `commit()` / `rollback()` | Ejecutan sobre la conexión si existe y no está en autocommit | No hacen nada |
| `close()` | Restablece autocommit (salvo `skipSetAutoCommitOnClose`) y cierra | Cierra solo si `closeConnection` |
| `getTimeout()` | `null` | `null` |
| Propiedad de la fábrica | `skipSetAutoCommitOnClose` (def. `false`) | `closeConnection` (def. `true`) |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransaction.java`

## TransactionIsolationLevel

El `level` que reciben las fábricas es el enum `TransactionIsolationLevel` del paquete `session`, cuyo `getLevel()` devuelve la constante JDBC que se pasa a `setTransactionIsolation`:

| Valor | `getLevel()` |
|---|---|
| `NONE` | `Connection.TRANSACTION_NONE` |
| `READ_COMMITTED` | `Connection.TRANSACTION_READ_COMMITTED` |
| `READ_UNCOMMITTED` | `Connection.TRANSACTION_READ_UNCOMMITTED` |
| `REPEATABLE_READ` | `Connection.TRANSACTION_REPEATABLE_READ` |
| `SERIALIZABLE` | `Connection.TRANSACTION_SERIALIZABLE` |
| `SQL_SERVER_SNAPSHOT` | `0x1000` (nivel no estándar de Microsoft SQL Server, desde 3.5.6) |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/TransactionIsolationLevel.java`

## Cómo se configura y quién la usa

**Configuración XML.** `XMLConfigBuilder.transactionManagerElement` lee el atributo `type` de `<transactionManager>`, resuelve la clase (alias o nombre), la instancia con el constructor sin argumentos y le pasa los `<property>` hijos mediante `setProperties`. Si el elemento falta lanza `BuilderException("Environment declaration requires a TransactionFactory.")`. La fábrica se guarda en el `Environment` junto con el `DataSource`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

**Apertura de sesión.** `DefaultSqlSessionFactory` obtiene la fábrica con `getTransactionFactoryFromEnvironment`: si el `Environment` es `null` o no tiene fábrica, usa `new ManagedTransactionFactory()` (con `closeConnection = true`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSessionFactory.java`

- `openSessionFromDataSource(execType, level, autoCommit)` llama a `transactionFactory.newTransaction(environment.getDataSource(), level, autoCommit)` y crea el executor con `configuration.newExecutor(tx, execType)`. Si algo falla, cierra la transacción (`closeTransaction`, que ignora la `SQLException` del cierre) y envuelve el error con el mensaje `"Error opening session.  Cause: " + e`.
- `openSessionFromConnection(execType, connection)` lee `connection.getAutoCommit()` (si lanza `SQLException` asume `true`) y llama a `transactionFactory.newTransaction(connection)`.
- Las sobrecargas de `openSession` sin argumento de autocommit pasan `autoCommit = false`, y las que no reciben nivel pasan `level = null`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSessionFactory.java`

**Uso desde el executor.** `BaseExecutor` es quien opera sobre la transacción: `getConnection` llama a `transaction.getConnection()`; `commit(required)` y `rollback(required)` llaman a `transaction.commit()` / `transaction.rollback()` solo si `required`; `close` llama a `transaction.close()` y captura la `SQLException` con un `log.warn`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

**Timeout.** Los executors pasan `transaction.getTimeout()` a `handler.prepare(...)` y a `StatementUtil.applyTransactionTimeout`, que no hace nada cuando el valor es `null`. Como las dos implementaciones del paquete devuelven `null`, el timeout de transacción solo tiene efecto con una `Transaction` externa que devuelva un valor. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/StatementUtil.java`

Más detalle en [[executors|Executors]] ([Executors](../concepts/executors.md)) y [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)).

## TransactionException

Extiende `PersistenceException` (no es una `SQLException`) y ofrece los cuatro constructores habituales: vacío, `(String)`, `(String, Throwable)` y `(Throwable)`. Dentro del paquete solo se lanza en `JdbcTransaction.setDesiredAutoCommit`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/TransactionException.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`

## Casos límite y rarezas

- El comentario de `ManagedTransactionFactory.newTransaction(DataSource, ...)` afirma que se ignora el nivel de aislamiento, pero el código lo aplica. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransactionFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransaction.java`
- `skipSetAutoCommitOnClose` no llega a las transacciones creadas con `newTransaction(Connection)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransactionFactory.java`
- `JdbcTransaction.close()` cierra también las conexiones que le dieron ya abiertas, y antes puede cambiarles el autocommit a `true`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`
- Un fallo al fijar autocommit al abrir es `TransactionException` (no comprobada), mientras que un fallo al restablecerlo al cerrar se silencia. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/jdbc/JdbcTransaction.java`
- Sin `Environment` (o sin fábrica en él) las sesiones usan `ManagedTransactionFactory`, de modo que `commit()` y `rollback()` de la transacción no hacen nada. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSessionFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/transaction/managed/ManagedTransaction.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — lugar de la transacción entre la sesión, el executor y el `DataSource`
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — quién llama a `getConnection`, `commit`, `rollback`, `close` y `getTimeout`
- [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) — `DefaultSqlSessionFactory` crea la transacción al abrir la sesión
- [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)) — origen de las conexiones que envuelve la transacción
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — parseo de `<environment>` y `<transactionManager>`
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — alias `JDBC` / `MANAGED` y propiedades

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/transaction/Transaction.java, TransactionFactory.java, TransactionException.java; transaction/jdbc/JdbcTransaction.java y JdbcTransactionFactory.java; transaction/managed/ManagedTransaction.java y ManagedTransactionFactory.java; session/TransactionIsolationLevel.java; executor/BaseExecutor.java; executor/statement/StatementUtil.java; consultados parcialmente: session/Configuration.java, session/defaults/DefaultSqlSessionFactory.java, builder/xml/XMLConfigBuilder.java
