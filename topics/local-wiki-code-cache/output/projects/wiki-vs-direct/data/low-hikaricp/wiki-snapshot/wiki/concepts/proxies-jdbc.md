---
title: "Proxies JDBC y restauración de estado"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, jdbc, proxy, connection-state, statement-tracking]
aliases: [ProxyConnection, ProxyStatement, ProxyResultSet, ProxyDatabaseMetaData, dirty bits, ClosedConnection]
summary: "Las clases Proxy* que envuelven Connection, Statement, ResultSet y DatabaseMetaData: seguimiento de estado modificado con dirty bits, seguimiento de sentencias abiertas, estado de commit sucio con rollback automático, y la secuencia exacta de ProxyConnection.close()."
---

# Proxies JDBC y restauración de estado

> La aplicación nunca recibe la conexión física, sino un `ProxyConnection` (y, a partir de él, proxies de sentencias, *result sets* y metadatos). Los proxies delegan casi todo, pero interceptan lo necesario para que la conexión vuelva al pool limpia: qué propiedades se cambiaron, qué sentencias quedan abiertas y si hay trabajo transaccional sin confirmar.

## Jerarquía

| Clase abstracta | Envuelve | Notas |
|-----------------|----------|-------|
| `ProxyConnection` | `Connection` | Estado, sentencias, cierre, evaluación de excepciones |
| `ProxyStatement` | `Statement` | Base de las demás sentencias |
| `ProxyPreparedStatement` | `PreparedStatement` | Extiende `ProxyStatement` |
| `ProxyCallableStatement` | `CallableStatement` | Extiende `ProxyPreparedStatement`; no sobrescribe ningún método |
| `ProxyResultSet` | `ResultSet` | |
| `ProxyDatabaseMetaData` | `DatabaseMetaData` | |

Las clases concretas `HikariProxy*` y los cuerpos de `ProxyFactory` se generan en el build (ver [[generacion-de-proxies-javassist|Generación de proxies con Javassist]] ([Generación de proxies con Javassist](../concepts/generacion-de-proxies-javassist.md))). En el código fuente, cada método de `ProxyFactory` lanza `IllegalStateException("You need to run the CLI build and you need target/classes in your classpath to run.")`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyFactory.java`

## `ProxyConnection`: seguimiento de estado

Todo en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyConnection.java`. Cada *setter* interceptado delega, recuerda el valor y activa un bit:

| Constante | Valor | *Setter* |
|-----------|-------|----------|
| `DIRTY_BIT_READONLY` | `0b000001` | `setReadOnly` |
| `DIRTY_BIT_AUTOCOMMIT` | `0b000010` | `setAutoCommit` |
| `DIRTY_BIT_ISOLATION` | `0b000100` | `setTransactionIsolation` |
| `DIRTY_BIT_CATALOG` | `0b001000` | `setCatalog` |
| `DIRTY_BIT_NETTIMEOUT` | `0b010000` | `setNetworkTimeout` |
| `DIRTY_BIT_SCHEMA` | `0b100000` | `setSchema` |

Los *getters* correspondientes devuelven el valor recordado si el bit está activo y, si no, consultan al driver. `setSchema` es el único que no guarda el argumento: guarda `delegate.getSchema()` tras el cambio. Al cerrar, los bits se pasan a `PoolBase.resetConnectionState()`, que deshace solo lo necesario (tabla en [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md))).

## Estado de commit sucio

`isCommitStateDirty` indica que puede haber una transacción abierta. `markCommitStateDirty()` solo lo activa cuando `autoCommit` es `false`. Lo marcan:

- todos los `execute*` de `ProxyStatement` y `ProxyPreparedStatement` (incluidos `executeBatch` y las variantes `Large`); `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyStatement.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyPreparedStatement.java`
- `ProxyResultSet.updateRow()`, `insertRow()` y `deleteRow()`; `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyResultSet.java`
- `ProxyConnection.getMetaData()`;
- `rollback(Savepoint)` (lo deja en `true`).

Lo limpian `commit()` y `rollback()`.

## Seguimiento de sentencias

Cada `createStatement`, `prepareStatement` y `prepareCall` registra la sentencia **física** en `openStatements` (`trackStatement`, sincronizado) antes de envolverla. `openStatements` es un `FastList<Statement>` de capacidad inicial 16 que pertenece a la `PoolEntry` y se reutiliza entre préstamos. `ProxyStatement.close()` es idempotente (flag `isClosed` bajo `synchronized`), llama a `connection.untrackStatement(delegate)` y cierra el delegado pasando las excepciones por `checkException`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolEntry.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyStatement.java`

## `ProxyConnection.close()`

1. `closeStatements()`: cierra las sentencias que sigan abiertas. Si alguna lanza `SQLException`, la conexión se da por rota: aviso en el log, cancelación de la tarea de fugas, `poolEntry.evict("(exception closing Statements during Connection.close())")` y `delegate = CLOSED_CONNECTION`. Después vacía la lista.
2. Si el delegado no es ya `CLOSED_CONNECTION`:
   - cancela la tarea de [[deteccion-de-fugas|detección de fugas]] ([detección de fugas](../concepts/deteccion-de-fugas.md));
   - si `isCommitStateDirty && !isAutoCommit` → `delegate.rollback()` (mensaje *debug* `Executed rollback on connection … due to dirty commit state on close()`);
   - si `dirtyBits != 0` → `poolEntry.resetConnectionState(this, dirtyBits)`;
   - `delegate.clearWarnings()`;
   - una `SQLException` en lo anterior se relanza (tras `checkException`) solo si la entrada no está marcada como expulsada;
   - `finally`: `delegate = CLOSED_CONNECTION` y `poolEntry.recycle()`.

Un segundo `close()` no hace nada. `isClosed()` devuelve `delegate == CLOSED_CONNECTION`.

### `ClosedConnection`

`CLOSED_CONNECTION` es un `java.lang.reflect.Proxy` de `Connection` compartido: `isClosed()` → `true`, `isValid()` → `false`, `abort()` y `close()` no hacen nada, `toString()` devuelve el nombre de la clase, y cualquier otro método lanza `SQLException("Connection is closed")`. Así, usar un proxy ya cerrado (o roto) produce un error limpio en vez de tocar una conexión que ya es de otro hilo.

## Otros proxies

- **`ProxyStatement`**: `getConnection()` devuelve el `ProxyConnection`; `executeQuery`, `getResultSet` y `getGeneratedKeys` envuelven el resultado en un `ProxyResultSet`, reutilizando el último proxy si el delegado es el mismo objeto.
- **`ProxyResultSet`**: `getStatement()` devuelve el `ProxyStatement` que lo creó.
- **`ProxyDatabaseMetaData`**: `getConnection()` devuelve el `ProxyConnection`; los métodos que devuelven `ResultSet` (`getTables`, `getColumns`, `getPrimaryKeys`, `getTypeInfo`, etc.) envuelven el resultado y, si tiene sentencia asociada, también esta. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyDatabaseMetaData.java`
- **`unwrap` / `isWrapperFor`**: en todos los proxies se comprueba primero el delegado directo y después se delega en él; si no hay coincidencia se lanza `SQLException("Wrapped … is not an instance of …")`.
- **`toString()`**: `<ClaseSimple>@<identityHashCode> wrapping <delegado>`.

## See Also

- [[generacion-de-proxies-javassist|Generación de proxies con Javassist]] ([Generación de proxies con Javassist](../concepts/generacion-de-proxies-javassist.md)) — de dónde salen las clases concretas
- [[evaluacion-de-excepciones-sql|Evaluación de excepciones SQL]] ([Evaluación de excepciones SQL](../concepts/evaluacion-de-excepciones-sql.md)) — `checkException()`
- [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)) — `resetConnectionState()`
- [[deteccion-de-fugas|Detección de fugas]] ([Detección de fugas](../concepts/deteccion-de-fugas.md)) — la tarea que `close()` cancela
- [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)) — creación del proxy y reciclado
- [[apagado-del-pool|Apagado del pool]] ([Apagado del pool](../concepts/apagado-del-pool.md)) — `close()` sobre conexiones abortadas
- [[fastlist|FastList]] ([FastList](../concepts/fastlist.md)) — la lista de sentencias abiertas
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
