---
title: "Cursores"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
  - raw/repos/2026-12-22-mybatis-0002-860c800740dd.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, cursor, streaming, iterator, rowbounds]
aliases: [Cursor, DefaultCursor, selectCursor, queryCursor, handleCursorResultSets, CursorStatus]
confidence: medium-high
volatility: warm
summary: "La interfaz Cursor y su implementación DefaultCursor: un iterador de un solo uso que mapea los objetos de uno en uno reutilizando DefaultResultSetHandler, con cuatro estados (CREATED, OPEN, CLOSED, CONSUMED), RowBounds aplicados en memoria y cierre automático al agotarse o al cerrar la sesión."
---

# Cursores

> Un `Cursor<T>` ofrece los mismos resultados que una lista pero los obtiene de forma perezosa mediante un `Iterator`, de modo que consultas de millones de filas no tienen que caber en memoria. La implementación, `DefaultCursor`, no contiene lógica de mapeo propia: conserva abierto el `ResultSet` y pide al `DefaultResultSetHandler` que mapee un objeto cada vez. Entender sus estados y quién cierra qué es importante porque el cursor mantiene ocupados el statement y la conexión mientras está abierto.

## La interfaz `Cursor`

`Cursor<T>` extiende `AutoCloseable` e `Iterable<T>` y añade cuatro métodos. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/Cursor.java`

| Método | Contrato según el Javadoc |
|---|---|
| `isOpen()` | `true` si el cursor ha empezado a traer elementos de la base de datos |
| `isConsumed()` | `true` si el cursor se ha consumido por completo y ha devuelto todos los elementos |
| `getCurrentIndex()` | Índice del elemento actual; el primero tiene índice 0; `-1` si aún no se ha recuperado el primero |
| `close()` | Cierra el cursor (sin `throws`) |

El Javadoc de la interfaz advierte: si se usan colecciones en los result maps, las consultas con cursor deben estar ordenadas (`resultOrdered="true"`) por las columnas id del result map. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/Cursor.java`

## Cómo se crea un cursor

La cadena de llamadas desde la API hasta el `DefaultCursor` es:

| Capa | Qué hace |
|---|---|
| `MapperMethod` | Un método de mapper devuelve cursor cuando su tipo de retorno es exactamente `Cursor` (`Cursor.class.equals(returnType)`). En un `SELECT` se comprueba después de "void con `ResultHandler`", "devuelve muchos" y "devuelve mapa". `executeForCursor` llama a `sqlSession.selectCursor(nombre, param, rowBounds)` si el método tiene un argumento `RowBounds`, y a `selectCursor(nombre, param)` si no |
| `DefaultSqlSession.selectCursor` | Las sobrecargas sin `RowBounds` usan `RowBounds.DEFAULT`. Obtiene el `MappedStatement`, marca la sesión como `dirty` si `ms.isDirtySelect()`, llama a `executor.queryCursor(ms, wrapCollection(parameter), rowBounds)`, **registra el cursor** en `cursorList` y lo devuelve. Los errores se envuelven con el mensaje `"Error querying database.  Cause: " + e` |
| `CachingExecutor.queryCursor` | `flushCacheIfRequired(ms)` y delega; el resultado no se guarda en la caché de segundo nivel |
| `BaseExecutor.queryCursor` | Calcula el `BoundSql` y llama a `doQueryCursor`; no usa la caché local |
| `doQueryCursor` | Crea el `StatementHandler` (con `resultHandler` `null`), prepara y parametriza el statement y llama a `handler.queryCursor(stmt)` |
| `StatementHandler.queryCursor` | Ejecuta el statement y llama a `resultSetHandler.handleCursorResultSets(stmt)` |
| `DefaultResultSetHandler.handleCursorResultSets` | Crea el `DefaultCursor` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java` `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

`doQueryCursor` varía según el executor: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

| Executor | Particularidad |
|---|---|
| `SimpleExecutor` | Tras obtener el cursor llama a `stmt.closeOnCompletion()`; no cierra el statement (a diferencia de `doQuery`, que lo cierra en `finally`) |
| `ReuseExecutor` | No llama a `closeOnCompletion()` |
| `BatchExecutor` | Llama primero a `flushStatements()`, y después de obtener el cursor a `stmt.closeOnCompletion()` |

Los tres `StatementHandler` ejecutan con `execute()` y delegan en `handleCursorResultSets`; `CallableStatementHandler.queryCursor` llama además a `resultSetHandler.handleOutputParameters(cs)` justo después de crear el cursor, antes de que se haya leído ninguna fila. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/SimpleStatementHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/PreparedStatementHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/CallableStatementHandler.java` Véase [[executors|Executors]] ([Executors](../concepts/executors.md)) y [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)).

### `handleCursorResultSets`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

1. Fija en `ErrorContext` la actividad `"handling cursor results"` y el id del statement.
2. Obtiene el primer result set (`getFirstResultSet`), que puede ser `null` si el statement no devuelve ninguno.
3. `validateResultMapsCount`: con result set y menos de 1 result map lanza `ExecutorException("A query was run and no Result Maps were found for the Mapped Statement '<id>'. ...")`.
4. Si el número de result maps no es exactamente 1: `ExecutorException("Cursor results cannot be mapped to multiple resultMaps")`.
5. Devuelve `new DefaultCursor<>(this, resultMap, rsw, rowBounds)`.

En este punto no se ha leído ninguna fila ni se ha cerrado el `ResultSet`. El cursor recibe el propio `DefaultResultSetHandler` (y con él su estado interno), el `ResultSetWrapper` y los `RowBounds` de la llamada. El `rsw` se pasa tal cual, sin comprobar si es `null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

## `DefaultCursor`

El Javadoc de la clase indica que la implementación no es thread-safe. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

### Estado interno

| Campo | Valor inicial | Significado |
|---|---|---|
| `status` | `CursorStatus.CREATED` | Estado del cursor |
| `iteratorRetrieved` | `false` | Ya se pidió el iterador |
| `indexWithRowBound` | `-1` | Índice del último objeto leído de la base de datos, contando los saltados por el offset |
| `cursorIterator.iteratorIndex` | `-1` | Índice de los objetos devueltos por `next()`, visible para el usuario |
| `cursorIterator.object` | `null` | Objeto precargado por `hasNext()` |
| `objectWrapperResultHandler` | `fetched = false`, `result = null` | `ResultHandler` interno que captura un único objeto |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

### Estados

El enum privado `CursorStatus` tiene cuatro valores. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

| Estado | Descripción (comentarios del código) | `isOpen()` | `isConsumed()` |
|---|---|---|---|
| `CREATED` | Recién creado; no ha empezado a consumirse el `ResultSet` | `false` | `false` |
| `OPEN` | En uso; ya se ha empezado a consumir el `ResultSet` | `true` | `false` |
| `CLOSED` | Cerrado sin haberse consumido del todo | `false` | `false` |
| `CONSUMED` | Consumido por completo; un cursor consumido siempre está cerrado | `false` | `true` |

Transiciones: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

- `CREATED → OPEN`: en la primera lectura real (`fetchNextObjectFromDatabase` pone `status = OPEN` en cada llamada mientras no esté cerrado). Pedir el iterador no cambia el estado; lo cambia la primera llamada a `hasNext()` o `next()`.
- `OPEN → CONSUMED`: cuando una lectura no obtiene objeto, o cuando el número de objetos leídos alcanza `offset + limit`. Se llama a `close()` (que deja `CLOSED`) y acto seguido se asigna `CONSUMED`.
- `CREATED`/`OPEN → CLOSED`: con `close()` explícito.
- `CLOSED` y `CONSUMED` son terminales: `close()` retorna sin hacer nada si el cursor ya está en cualquiera de los dos.

`isOpen()` es `true` únicamente en `OPEN`: un cursor recién creado y sin iterar no está "abierto" aunque su `ResultSet` sí lo esté. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

### `iterator()`

Devuelve siempre la misma instancia interna de `CursorIterator`, y solo una vez: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

| Condición (en este orden) | Resultado |
|---|---|
| Ya se había pedido un iterador | `IllegalStateException("Cannot open more than one iterator on a Cursor")` |
| El cursor está `CLOSED` o `CONSUMED` | `IllegalStateException("A Cursor is already closed.")` |
| En otro caso | Marca `iteratorRetrieved = true` y devuelve el iterador |

Por tanto un cursor solo puede recorrerse una vez (un segundo `for-each` falla).

### `CursorIterator`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

- `hasNext()`: si no hay objeto precargado (`!fetched`), llama a `fetchNextUsingRowBound()` y guarda el resultado en `object`; devuelve `fetched`. Llamadas repetidas no avanzan.
- `next()`: toma el objeto precargado; si no lo había, lo lee ahora. Si hay objeto (`fetched`), pone `fetched = false`, limpia `object`, incrementa `iteratorIndex` y lo devuelve; si no, lanza `NoSuchElementException`.
- `remove()`: `UnsupportedOperationException("Cannot remove element from Cursor")`.

El indicador de "hay elemento" es el flag `fetched`, no que el objeto sea distinto de `null`, así que un resultado mapeado a `null` se devuelve como elemento. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

### Lectura de un objeto

`fetchNextObjectFromDatabase()`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

1. Si el cursor está `CLOSED` o `CONSUMED`, devuelve `null` sin tocar nada.
2. Pone `fetched = false` y `status = OPEN`.
3. Si el `ResultSet` no está cerrado, llama a `resultSetHandler.handleRowValues(rsw, resultMap, objectWrapperResultHandler, RowBounds.DEFAULT, null)`.
4. Una `SQLException` se relanza como `RuntimeException(e)`.
5. Si se obtuvo objeto, incrementa `indexWithRowBound`.
6. Si **no** se obtuvo objeto, o `indexWithRowBound + 1 == rowBounds.getOffset() + rowBounds.getLimit()`, llama a `close()` y pone `status = CONSUMED`.
7. Limpia `objectWrapperResultHandler.result` y devuelve el objeto.

El truco está en `ObjectWrapperResultHandler.handleResult`: guarda `context.getResultObject()`, llama a `context.stop()` y pone `fetched = true`. Como `handleRowValues` deja de procesar filas cuando el contexto está detenido, cada llamada mapea exactamente un objeto y retorna, dejando el `ResultSet` posicionado para la siguiente. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

Al alcanzar el límite, el cursor queda `CONSUMED` y el `ResultSet` cerrado **antes** de que el usuario reciba el último objeto: `hasNext()` devuelve `true` (el flag `fetched` sigue activo), `next()` lo entrega, y la siguiente llamada a `hasNext()` devuelve `false` porque la lectura sobre un cursor cerrado no produce nada. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

### `RowBounds`: offset y límite en memoria

`handleRowValues` se invoca siempre con `RowBounds.DEFAULT`, así que el `DefaultResultSetHandler` no salta filas ni limita. Es el cursor quien aplica los `RowBounds` reales: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

- **Offset**: `fetchNextUsingRowBound()` lee un objeto y sigue leyendo mientras haya objeto y `indexWithRowBound < rowBounds.getOffset()`. Los primeros `offset` objetos se mapean por completo y se descartan. El offset cuenta **objetos mapeados**, no filas.
- **Límite**: el cursor se da por consumido cuando el número de objetos leídos (`indexWithRowBound + 1`, incluidos los descartados) es igual a `offset + limit`.

`RowBounds.DEFAULT` tiene offset `0` (`NO_ROW_OFFSET`) y límite `Integer.MAX_VALUE` (`NO_ROW_LIMIT`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/RowBounds.java`

`getCurrentIndex()` devuelve `rowBounds.getOffset() + cursorIterator.iteratorIndex`. Como `iteratorIndex` empieza en `-1`, antes del primer `next()` el valor es `offset - 1`: coincide con el `-1` que documenta la interfaz solo cuando el offset es 0. Tras el primer `next()` vale `offset`, es decir, el índice es absoluto respecto al conjunto de resultados completo. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/Cursor.java`

### `close()`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

1. Si el cursor ya está `CLOSED` o `CONSUMED`, retorna.
2. Obtiene `rsw.getResultSet()` y, si no es `null`, lo cierra; la `SQLException` del cierre se ignora.
3. En `finally` pone `status = CLOSED`.

El cursor solo cierra el `ResultSet`; no cierra el statement ni la conexión. El cierre del statement depende de `stmt.closeOnCompletion()` (que `SimpleExecutor` y `BatchExecutor` activan y `ReuseExecutor` no). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ReuseExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

`close()` y la lectura llaman a `rsw.getResultSet()` sin comprobar que `rsw` no sea `null`; solo se comprueba el `ResultSet` devuelto. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

## Cierre por la sesión

`DefaultSqlSession` guarda cada cursor creado en `cursorList` (lista creada perezosamente en `registerCursor`). `DefaultSqlSession.close()` cierra primero el executor y después llama a `closeCursors()`, que invoca `cursor.close()` en cada uno y vacía la lista. Un cursor, por tanto, no sobrevive a su sesión: debe consumirse antes de cerrarla. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java` Véase [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)).

## Cursores y result maps anidados

Al reutilizar `handleRowValues`, se aplican las reglas de los result maps con anidados, con matices propios del cursor: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

- **`ensureNoRowBounds`** usa los `RowBounds` guardados en el `DefaultResultSetHandler` (los de la llamada original, no el `RowBounds.DEFAULT` que pasa el cursor). Con `safeRowBoundsEnabled = true` y un offset o límite no por defecto, cada lectura lanza `ExecutorException("Mapped Statements with nested result mappings cannot be safely constrained by RowBounds. ...")`.
- **`checkResultHandler`** consulta el `ResultHandler` guardado en el handler, que para cursores es `null` (los executors pasan `null`), así que no lanza aunque el statement no sea `resultOrdered`.
- **Con `resultOrdered = true`**: el objeto padre se entrega cuando aparece la primera fila del padre siguiente; esa fila ya leída se mapea y su objeto queda guardado en `previousRowValue`, de donde lo recoge la siguiente llamada. Al agotarse el `ResultSet` se entrega el último objeto y `previousRowValue` vuelve a `null`.
- **Con `resultOrdered = false`**: el objeto se entrega al handler en cuanto se mapea su **primera** fila, por lo que el cursor lo devuelve antes de que se hayan leído las filas restantes del mismo padre; esas filas se incorporan al objeto en lecturas posteriores, y `nestedResultObjects` no se vacía entre objetos.
- **Colecciones en argumentos de constructor**: se exige `resultOrdered` (`ExecutorException("Cannot reliably construct result if we are not sure the results are ordered ...")`).

Véase [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)).

## Resumen de excepciones

| Situación | Excepción | Origen |
|---|---|---|
| Statement con un número de result maps distinto de 1 | `ExecutorException("Cursor results cannot be mapped to multiple resultMaps")` | `DefaultResultSetHandler.handleCursorResultSets` |
| Segundo `iterator()` | `IllegalStateException("Cannot open more than one iterator on a Cursor")` | `DefaultCursor.iterator` |
| `iterator()` sobre cursor cerrado o consumido | `IllegalStateException("A Cursor is already closed.")` | `DefaultCursor.iterator` |
| `next()` sin más elementos | `NoSuchElementException` | `CursorIterator.next` |
| `remove()` | `UnsupportedOperationException("Cannot remove element from Cursor")` | `CursorIterator.remove` |
| `SQLException` durante la lectura | `RuntimeException` con la `SQLException` como causa | `DefaultCursor.fetchNextObjectFromDatabase` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — contexto general del flujo de una consulta
- [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) — `handleRowValues`, `resultOrdered` y el estado que el cursor reutiliza
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — `queryCursor` / `doQueryCursor` en cada tipo de executor
- [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) — `selectCursor` y cierre de cursores al cerrar la sesión
- [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) — métodos de mapper que devuelven `Cursor`
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — `queryCursor` en los StatementHandlers

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/cursor/Cursor.java; src/main/java/org/apache/ibatis/cursor/defaults/DefaultCursor.java; src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java; src/main/java/org/apache/ibatis/executor/BaseExecutor.java, SimpleExecutor.java, ReuseExecutor.java, BatchExecutor.java, CachingExecutor.java (mismo paquete); src/main/java/org/apache/ibatis/executor/statement/SimpleStatementHandler.java, PreparedStatementHandler.java, CallableStatementHandler.java; src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java; src/main/java/org/apache/ibatis/session/RowBounds.java; src/main/java/org/apache/ibatis/binding/MapperMethod.java
- [Collection: mybatis @ 860c800740dd (delta)](../../raw/repos/2026-12-22-mybatis-0002-860c800740dd.md) — manifiesto delta `71f98d09d59f..860c800740dd`; ficheros citados: src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java (afirmaciones revisadas, sin cambios de contenido)
