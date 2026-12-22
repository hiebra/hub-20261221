---
title: "Utilidades JDBC (SQL, ScriptRunner, SqlRunner)"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, jdbc, sql-builder, script-runner, utilidades]
aliases: [AbstractSQL, SQL, ScriptRunner, SqlRunner, Null, RuntimeSqlException, SelectBuilder, SqlBuilder, paquete jdbc]
confidence: medium-high
volatility: warm
summary: "El paquete org.apache.ibatis.jdbc reúne utilidades independientes del núcleo de mapeo: el constructor fluido de SQL (AbstractSQL/SQL), ScriptRunner para ejecutar scripts SQL con sus flags y delimitadores, SqlRunner para lanzar sentencias sueltas sobre una Connection, el enum Null para nulos tipados y los builders estáticos obsoletos SelectBuilder/SqlBuilder."
---

# Utilidades JDBC (SQL, ScriptRunner, SqlRunner)

> `org.apache.ibatis.jdbc` es un paquete de utilidades que no participa en el flujo `SqlSession` → `Executor`: trabaja directamente con cadenas SQL o con una `java.sql.Connection`. Contiene un constructor fluido de sentencias (`SQL`), un ejecutor de scripts (`ScriptRunner`), un ejecutor mínimo de sentencias (`SqlRunner`) y piezas de apoyo (`Null`, `RuntimeSqlException`), además de dos fachadas estáticas obsoletas (`SelectBuilder`, `SqlBuilder`).

## Contenido del paquete

| Clase | Papel | Cita |
|---|---|---|
| `AbstractSQL<T>` | Constructor fluido de sentencias SELECT/INSERT/UPDATE/DELETE; genérico en su propio tipo (`getSelf()`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java` |
| `SQL` | Subclase concreta: `AbstractSQL<SQL>` cuyo `getSelf()` devuelve `this`; no añade nada más | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SQL.java` |
| `ScriptRunner` | Ejecuta un script SQL leído de un `Reader` sobre una `Connection` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java` |
| `SqlRunner` | Ejecuta sentencias sueltas con parámetros posicionales y devuelve filas como `Map` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlRunner.java` |
| `Null` | Enum de nulos tipados (par `TypeHandler` + `JdbcType`) para `SqlRunner` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/Null.java` |
| `RuntimeSqlException` | `RuntimeException` del paquete (cuatro constructores estándar) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/RuntimeSqlException.java` |
| `SelectBuilder` | `@Deprecated`: fachada estática sobre un `SQL` en `ThreadLocal`, solo SELECT | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SelectBuilder.java` |
| `SqlBuilder` | `@Deprecated`: igual, con INSERT/UPDATE/DELETE además de SELECT | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlBuilder.java` |

## AbstractSQL / SQL: constructor de sentencias

`AbstractSQL` acumula fragmentos en un objeto interno `SQLStatement` (listas de cadenas por cláusula) y los ensambla al llamar a `toString()` o a `usingAppender(Appendable)`. Todos los métodos de construcción devuelven `getSelf()`, lo que permite encadenarlos o usarlos dentro de un bloque inicializador de clase anónima. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

### Métodos y tipo de sentencia

El tipo de sentencia (`SQLStatement.StatementType`: `DELETE`, `INSERT`, `SELECT`, `UPDATE`) lo fija el **último** método "de cabecera" invocado: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

| Método | Fija el tipo | Efecto |
|---|---|---|
| `UPDATE(table)` | `UPDATE` | añade a `tables` |
| `INSERT_INTO(tableName)` | `INSERT` | añade a `tables` |
| `SELECT(columns)` / `SELECT(String...)` | `SELECT` | añade a `select` |
| `SELECT_DISTINCT(...)` | `SELECT` | pone `distinct = true` y delega en `SELECT` |
| `DELETE_FROM(table)` | `DELETE` | añade a `tables` |
| `SET`, `FROM`, `JOIN`, `INNER_JOIN`, `LEFT_OUTER_JOIN`, `RIGHT_OUTER_JOIN`, `OUTER_JOIN`, `GROUP_BY`, `ORDER_BY` | no | añaden a su lista; todos tienen variante `String` y `String...` |
| `WHERE(...)`, `HAVING(...)` | no | añaden a su lista y la marcan como `lastList` |
| `OR()`, `AND()` | no | añaden a `lastList` el marcador `") \nOR ("` o `") \nAND ("` |
| `VALUES(columns, values)` | no | equivale a `INTO_COLUMNS(columns)` + `INTO_VALUES(values)` |
| `INTO_COLUMNS(String...)` | no | añade a `columns` |
| `INTO_VALUES(String...)` | no | añade a la **última** fila de `valuesList` |
| `ADD_ROW()` | no | añade una fila vacía nueva a `valuesList` (insert multifila) |
| `LIMIT(String\|int)`, `OFFSET(String\|long)` | no | fijan `limit`/`offset` y la estrategia `OFFSET_LIMIT` |
| `FETCH_FIRST_ROWS_ONLY(String\|int)`, `OFFSET_ROWS(String\|long)` | no | fijan `limit`/`offset` y la estrategia `ISO` |

Si no se ha fijado ningún tipo (`statementType == null`), `SQLStatement.sql()` devuelve `null` sin escribir nada, así que `toString()` devuelve la cadena vacía. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

`lastList` empieza siendo una lista propia que no pertenece a ninguna cláusula: llamar a `OR()`/`AND()` antes de cualquier `WHERE`/`HAVING` no tiene efecto en el SQL generado. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

### Ensamblado por tipo

Cada cláusula se emite con `sqlClause(builder, keyword, parts, open, close, conjunction)`: se omite si la lista está vacía; si ya se ha escrito algo antes, se antepone `"\n"`; luego `keyword`, un espacio, `open`, las partes separadas por `conjunction` y `close`. La conjunción **no** se inserta junto a un marcador `AND`/`OR` (ni antes ni después de él). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

| Tipo | Orden de cláusulas (keyword, apertura/cierre, conjunción) |
|---|---|
| SELECT | `SELECT` o `SELECT DISTINCT` (`, `) → `FROM` (`, `) → joins → `WHERE` (`(`…`)`, ` AND `) → `GROUP BY` (`, `) → `HAVING` (`(`…`)`, ` AND `) → `ORDER BY` (`, `) → limitación de filas con `offset` y `limit` |
| INSERT | `INSERT INTO` (sin conjunción) → columnas con keyword vacío (`(`…`)`, `, `) → por cada fila de `valuesList`: keyword `VALUES` para la primera y `,` para las siguientes (`(`…`)`, `, `) |
| DELETE | `DELETE FROM` → `WHERE` → limitación de filas solo con `limit` (el `offset` se pasa como `null`) |
| UPDATE | `UPDATE` → joins → `SET` (`, `) → `WHERE` → limitación de filas solo con `limit` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

Los joins se emiten siempre en este orden fijo, con independencia del orden de las llamadas: `JOIN`, `INNER JOIN`, `OUTER JOIN`, `LEFT OUTER JOIN`, `RIGHT OUTER JOIN`; varias entradas del mismo tipo se separan con `"\n<KEYWORD> "`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

Consecuencias del algoritmo: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

- `WHERE("a").WHERE("b")` produce `WHERE (a AND b)`; `WHERE("a").OR().WHERE("b")` produce `WHERE (a) \nOR (b)` (el marcador contiene el cierre y la reapertura de paréntesis y un salto de línea).
- En INSERT, `tables` se concatena sin separador (conjunción `""`), igual que en `UPDATE` y `DELETE FROM`: llamar dos veces al método de cabecera pega los nombres de tabla.
- En INSERT la cláusula de columnas usa keyword vacío, por lo que el texto generado es `INSERT INTO t`, salto de línea, un espacio y `(c1, c2)`.
- El constructor de `SQLStatement` ya crea la primera fila de `valuesList`; `ADD_ROW()` solo hace falta a partir de la segunda.

### Limitación de filas

`SQLStatement.LimitingRowsStrategy` (por defecto `NOP`): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

| Estrategia | La activan | Texto añadido |
|---|---|---|
| `NOP` | valor inicial | nada |
| `OFFSET_LIMIT` | `LIMIT`, `OFFSET` | ` LIMIT <limit>` y después ` OFFSET <offset>` (cada uno solo si no es `null`) |
| `ISO` | `FETCH_FIRST_ROWS_ONLY`, `OFFSET_ROWS` | ` OFFSET <offset> ROWS` y después ` FETCH FIRST <limit> ROWS ONLY` (cada uno solo si no es `null`) |

`limit` y `offset` son campos únicos compartidos por ambas estrategias; la estrategia vigente es la del último método llamado. Las variantes `String` admiten una variable como `"#{limit}"`; las numéricas convierten con `String.valueOf`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

### Aplicación condicional e iteración

- `applyIf(boolean, Consumer<T>)` y `applyIf(BooleanSupplier, Consumer<T>)`: ejecutan el consumidor sobre `getSelf()` solo si la condición es verdadera. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`
- `applyForEach(Iterable<E>, ForEachConsumer<T, E>)`: invoca `accept(self, element, elementIndex)` por cada elemento, con índice desde 0. `ForEachConsumer` es una interfaz anidada pública. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`
- `usingAppender(A a)`: escribe el SQL en cualquier `Appendable` y lo devuelve. La escritura pasa por `SafeAppendable`, que convierte una `IOException` en `RuntimeException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/AbstractSQL.java`

`SQL` es el tipo que se usa normalmente dentro de los métodos de un SQL provider; ver [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)).

## SelectBuilder y SqlBuilder (obsoletos)

Ambas clases están marcadas `@Deprecated` con la indicación "Use the SQL Class", tienen constructor privado y exponen métodos estáticos que delegan en un `SQL` guardado en un `ThreadLocal<SQL>`. `BEGIN()` equivale a `RESET()`, que guarda un `SQL` nuevo en el hilo actual; `SQL()` devuelve `toString()` y hace `RESET()` en un `finally`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SelectBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlBuilder.java`

El `ThreadLocal` se crea sin valor inicial y solo el bloque `static` llama a `BEGIN()`: el `SQL` inicial existe únicamente para el hilo que carga la clase. En cualquier otro hilo `localSQL.get()` devuelve `null` hasta que ese hilo llame a `BEGIN()` o `RESET()` (o a `SQL()`, cuyo `finally` hace `RESET()` aunque el `toString()` previo haya fallado). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SelectBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlBuilder.java`

`SelectBuilder` solo expone la parte SELECT (`SELECT`, `SELECT_DISTINCT`, `FROM`, joins, `WHERE`, `OR`, `AND`, `GROUP_BY`, `HAVING`, `ORDER_BY`); `SqlBuilder` añade `UPDATE`, `SET`, `INSERT_INTO`, `VALUES` y `DELETE_FROM`. Ninguna de las dos expone las variantes varargs, `LIMIT`/`OFFSET`, `ADD_ROW` ni `applyIf`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SelectBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlBuilder.java`

## ScriptRunner

El Javadoc lo define como "an internal testing utility" y pide que quien necesite mejoras haga su propia copia en lugar de solicitar cambios. Se construye con una `Connection` y se ejecuta con `runScript(Reader)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

### Flags y valores por defecto

| Propiedad (setter) | Valor por defecto | Efecto |
|---|---|---|
| `stopOnError` | `false` | Si es `true`, una `SQLException` al ejecutar una sentencia se relanza; si es `false`, se escribe `Error executing: <comando>.  Cause: <e>` en el log de errores y se continúa |
| `throwWarning` | `false` | Si es `true`, tras cada resultado se consulta `statement.getWarnings()` y, si hay un `SQLWarning`, se lanza |
| `autoCommit` | `false` | Valor que se impone a la conexión al empezar (solo se llama a `setAutoCommit` si difiere del actual) |
| `sendFullScript` | `false` | `true`: el script entero se envía como una única sentencia; `false`: se procesa línea a línea |
| `removeCRs` | `false` | Si es `true`, sustituye `"\r\n"` por `"\n"` en cada sentencia antes de ejecutarla |
| `escapeProcessing` | `true` | Se pasa a `statement.setEscapeProcessing(...)` |
| `logWriter` | `new PrintWriter(System.out)` | Destino de comandos y resultados; `null` desactiva la salida |
| `errorLogWriter` | `new PrintWriter(System.err)` | Destino de errores; `null` desactiva la salida |
| `delimiter` | `";"` (`DEFAULT_DELIMITER`) | Delimitador de sentencia |
| `fullLineDelimiter` | `false` | `true`: el delimitador debe ocupar la línea entera |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

### Ciclo de runScript

1. `setAutoCommit()`: ajusta el autocommit; cualquier `Throwable` se envuelve en `RuntimeSqlException("Could not set AutoCommit to <valor>. Cause: <t>")`.
2. `executeFullScript(reader)` o `executeLineByLine(reader)` según `sendFullScript`.
3. En `finally`, `rollbackConnection()`: si la conexión no está en autocommit hace `rollback()`, ignorando cualquier error. Como el commit se hace antes dentro del paso 2, este rollback solo deshace lo que hubiera quedado pendiente (por ejemplo tras un fallo).

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

El `commitConnection()` (solo si la conexión no está en autocommit; un fallo se envuelve en `RuntimeSqlException("Could not commit transaction. Cause: <t>")`) se ejecuta **una vez al final** del script, no por sentencia. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

`ScriptRunner` no cierra la conexión; `closeConnection()` existe pero está `@Deprecated` desde 3.5.4 (cierra ignorando excepciones). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

### Modo script completo

Lee todas las líneas, las une con `System.lineSeparator()`, imprime el script, lo ejecuta como una sola sentencia y hace commit. Cualquier excepción se registra y se relanza como `RuntimeSqlException("Error executing: <script>.  Cause: <e>", e)`. En este modo no se interpretan comentarios ni delimitadores. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

### Modo línea a línea

`handleLine(command, line)` clasifica cada línea (ya recortada con `trim()`) por este orden: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

1. **Comentario**: empieza por `//` o por `--`. Se imprime y no se añade al comando. Además, si casa con `DELIMITER_PATTERN`, el delimitador pasa a ser el grupo 5 de la expresión.
2. **Fin de comando** (`commandReadyToExecute`): con `fullLineDelimiter = false`, la línea **contiene** el delimitador; con `fullLineDelimiter = true`, la línea recortada es **igual** al delimitador. Se añade al comando la línea original hasta `line.lastIndexOf(delimiter)` (lo que haya después del delimitador se descarta), se imprime, se ejecuta y se vacía el búfer.
3. **Línea no vacía**: se acumula en el comando seguida de un separador de línea.
4. Las líneas vacías se ignoran.

La expresión del delimitador es `^\s*((--)|(//))?\s*(//)?\s*@DELIMITER\s+([^\s]+)`, sin distinguir mayúsculas. En la práctica solo se evalúa sobre líneas de comentario, así que el cambio de delimitador se escribe como `-- @DELIMITER $$` o `// @DELIMITER $$`. El nuevo delimitador se guarda en el campo de la instancia y persiste para ejecuciones posteriores del mismo `ScriptRunner`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

Casos límite: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

- Un comentario solo se reconoce si la línea **empieza** por `//` o `--`; un comentario al final de una línea de SQL se envía tal cual, y si contiene el delimitador (modo no `fullLineDelimiter`) cuenta como fin de comando.
- Con `fullLineDelimiter = false` basta que el delimitador aparezca en cualquier punto de la línea; se corta por su **última** aparición.
- Al terminar el fichero, tras el commit, `checkForMissingLineTerminator` lanza `RuntimeSqlException("Line missing end-of-line terminator (<delimitador>) => <comando>")` si queda texto no vacío en el búfer. Esa excepción, como cualquier otra del bucle, se captura y se relanza envuelta en `RuntimeSqlException("Error executing: <comando>.  Cause: <e>", e)`.

### Ejecución de cada sentencia

`executeStatement` crea un `Statement` nuevo por comando (try-with-resources), aplica `escapeProcessing` y, si procede, `removeCRs`, y llama a `statement.execute(sql)`. Después recorre todos los resultados con el bucle `while (!(!hasResults && statement.getUpdateCount() == -1))`: en cada vuelta comprueba avisos (`checkWarnings`), imprime el `ResultSet` si lo hay y avanza con `getMoreResults()`. El código incluye un comentario pidiendo no "mejorar" esa condición porque es importante que se llame a `getUpdateCount()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

Tratamiento de errores en la ejecución: un `SQLWarning` se relanza **siempre** (con independencia de `stopOnError`); cualquier otra `SQLException` se relanza solo si `stopOnError` es `true`. Según el comentario del código, `throwWarning` existe porque en Oracle `CREATE PROCEDURE`/`FUNCTION` devuelven un aviso en vez de una excepción cuando hay error de compilación. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

`printResults` escribe las etiquetas de columna (`getColumnLabel`) y luego cada fila con `getString`, todo separado por tabuladores; una `SQLException` al imprimir solo genera `Error printing results: <mensaje>` en el log de errores. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java`

## SqlRunner

Ejecutor mínimo sobre una `Connection`, con su **propio** `TypeHandlerRegistry` recién creado (no usa el de ninguna `Configuration`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlRunner.java`

| Método | Comportamiento |
|---|---|
| `selectOne(sql, args...)` | Llama a `selectAll`; si el número de filas no es exactamente 1 lanza `SQLException("Statement returned <n> results where exactly one (1) was expected.")` |
| `selectAll(sql, args...)` | `PreparedStatement` + `executeQuery`; devuelve `List<Map<String, Object>>` |
| `insert(sql, args...)` | Ejecuta y devuelve la clave generada como `int`, o `NO_GENERATED_KEY` |
| `update(sql, args...)` | Devuelve `executeUpdate()` |
| `delete(sql, args...)` | Delega en `update` |
| `run(sql)` | `Statement.execute(sql)` sin parámetros ("Good for DDL") |
| `closeConnection()` | `@Deprecated` desde 3.5.4; cierra ignorando `SQLException` |
| `setUseGeneratedKeySupport(boolean)` | Por defecto `false` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlRunner.java`

**Claves generadas.** `NO_GENERATED_KEY` vale `Integer.MIN_VALUE + 1001`. `insert` solo intenta leer claves si `useGeneratedKeySupport` es `true` (entonces prepara con `Statement.RETURN_GENERATED_KEYS`). Devuelve una clave únicamente si `getGeneratedKeys()` tiene exactamente una fila, su primer valor no es `null` y `Integer.parseInt(valor.toString())` no falla; en cualquier otro caso (incluida una clave no numérica, cuya `NumberFormatException` se ignora) devuelve `NO_GENERATED_KEY`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlRunner.java`

**Parámetros** (`setParameters`), por posición: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlRunner.java`

- Un argumento `null` lanza `SQLException("SqlRunner requires an instance of Null to represent typed null values for JDBC compatibility")`.
- Un argumento de tipo `Null` se enlaza con su propio `TypeHandler`, valor `null` y su `JdbcType`.
- Cualquier otro valor se enlaza con el `TypeHandler` registrado para `args[i].getClass()` y `jdbcType` `null`; si no hay handler: `SQLException("SqlRunner could not find a TypeHandler instance for <clase>")`.

**Resultados** (`getResults`): para cada columna toma `getColumnLabel` y busca un `TypeHandler` para la clase indicada por `getColumnClassName` (cargada con `Resources.classForName`); si no hay handler o falla cualquier paso usa `ObjectTypeHandler.INSTANCE`. Cada fila es un `HashMap` cuya clave es la etiqueta de columna **en mayúsculas** (`toUpperCase(Locale.ENGLISH)`) y cuyo valor se lee por nombre de columna. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlRunner.java`

## Null: nulos tipados

Cada constante empareja un `TypeHandler` con un `JdbcType` (accesibles con `getTypeHandler()` y `getJdbcType()`): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/Null.java`

| Constante | TypeHandler | JdbcType |
|---|---|---|
| `BOOLEAN` | `BooleanTypeHandler` | `BOOLEAN` |
| `BYTE` | `ByteTypeHandler` | `TINYINT` |
| `SHORT` | `ShortTypeHandler` | `SMALLINT` |
| `INTEGER` | `IntegerTypeHandler` | `INTEGER` |
| `LONG` | `LongTypeHandler` | `BIGINT` |
| `FLOAT` | `FloatTypeHandler` | `FLOAT` |
| `DOUBLE` | `DoubleTypeHandler` | `DOUBLE` |
| `BIGDECIMAL` | `BigDecimalTypeHandler` | `DECIMAL` |
| `STRING` | `StringTypeHandler` | `VARCHAR` |
| `CLOB` | `ClobTypeHandler` | `CLOB` |
| `LONGVARCHAR` | `ClobTypeHandler` | `LONGVARCHAR` |
| `BYTEARRAY` | `ByteArrayTypeHandler` | `LONGVARBINARY` |
| `BLOB` | `BlobTypeHandler` | `BLOB` |
| `LONGVARBINARY` | `BlobTypeHandler` | `LONGVARBINARY` |
| `OBJECT` | `ObjectTypeHandler.INSTANCE` | `OTHER` |
| `OTHER` | `ObjectTypeHandler.INSTANCE` | `OTHER` |
| `TIMESTAMP` | `DateTypeHandler` | `TIMESTAMP` |
| `DATE` | `DateOnlyTypeHandler` | `DATE` |
| `TIME` | `TimeOnlyTypeHandler` | `TIME` |
| `SQLTIMESTAMP` | `SqlTimestampTypeHandler` | `TIMESTAMP` |
| `SQLDATE` | `SqlDateTypeHandler` | `DATE` |
| `SQLTIME` | `SqlTimeTypeHandler` | `TIME` |

Los handlers se describen en [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)).

## RuntimeSqlException

Extiende `RuntimeException` (`serialVersionUID = 5224696788505678598L`) con los cuatro constructores habituales (vacío, mensaje, mensaje + causa, causa). Dentro del paquete solo la lanza `ScriptRunner`; `SqlRunner` declara y propaga `SQLException` comprobadas. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/RuntimeSqlException.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/ScriptRunner.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlRunner.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión de conjunto; este paquete queda fuera del flujo principal de ejecución
- [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) — los SQL providers, principal consumidor de la clase `SQL`
- [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) — `TypeHandlerRegistry` y los handlers que usan `SqlRunner` y `Null`
- [[io-recursos-y-vfs|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)) — `Resources.classForName`, usado por `SqlRunner`, y `Resources.getResourceAsReader` para obtener el `Reader` de un script
- [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) — la alternativa declarativa para componer SQL condicional
- [[mybatis-mapa-de-paquetes-y-clases|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)) — ubicación del paquete `jdbc` en el conjunto

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: `src/main/java/org/apache/ibatis/jdbc/` (AbstractSQL, SQL, ScriptRunner, SqlRunner, Null, RuntimeSqlException, SelectBuilder, SqlBuilder)
