---
title: "Evaluación de excepciones SQL"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, sqlexception, sqlstate, eviction, jdbc]
aliases: [checkException, SQLExceptionOverride, conexión rota, broken connection, exceptionOverrideClassName]
summary: "Cómo decide ProxyConnection.checkException() si una SQLException significa que la conexión está rota: SQLState de clase 08, una lista fija de estados y códigos de error, y el punto de extensión SQLExceptionOverride con sus tres veredictos."
---

# Evaluación de excepciones SQL

> Toda `SQLException` que lanza un método delegado de un proxy pasa por `ProxyConnection.checkException()`. El método recorre la cadena de excepciones buscando señales de que la conexión física ya no sirve; si las encuentra, expulsa la conexión del pool inmediatamente y sustituye el delegado por la conexión cerrada centinela. La excepción original se devuelve siempre sin modificar para que el proxy la relance.

## Dónde se invoca

Los métodos generados por Javassist tienen la forma `try { return delegate.method(args); } catch (SQLException e) { throw checkException(e); }`. `ProxyStatement`, `ProxyResultSet` y `ProxyDatabaseMetaData` tienen un `checkException()` propio que reenvía al de su `ProxyConnection`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/JavassistProxyFactory.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyStatement.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyResultSet.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyDatabaseMetaData.java`

## Algoritmo

En `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyConnection.java`:

```
nse = sqle
para depth = 0; delegate no es CLOSED_CONNECTION y nse != null y depth < 10; depth++:
    veredicto = exceptionOverride != null ? exceptionOverride.adjudicate(nse) : CONTINUE_EVICT
    si veredicto == DO_NOT_EVICT: salir
    si SQLState empieza por "08"
       o SQLState ∈ ERROR_STATES
       o errorCode ∈ ERROR_CODES
       o veredicto == MUST_EVICT:
        evict = true; salir
    nse = nse.getNextException()
```

Se examinan como máximo **10** excepciones encadenadas (`getNextException()`), y nada si la conexión ya estaba cerrada.

### Estados y códigos que implican expulsión

| `SQLState` | Significado según el comentario del código |
|------------|--------------------------------------------|
| `08xxx` (cualquiera que empiece por `08`) | Clase de errores de conexión |
| `0A000` | *Feature unsupported* |
| `57P01` | *Admin shutdown* |
| `57P02` | *Crash shutdown* |
| `57P03` | *Cannot connect now* |
| `01002` | Error de desconexión SQL92 |
| `JZ0C0`, `JZ0C1` | Errores de desconexión de Sybase |

Códigos de error (`getErrorCode()`): `500150`, `2399` y `1105`. El código no documenta a qué base de datos corresponde cada uno.

### Qué ocurre al expulsar

1. Aviso: `<pool> - Connection <c> marked as broken because of SQLSTATE(<s>), ErrorCode(<e>)`, con la excepción que disparó la decisión.
2. `leakTask.cancel()`.
3. `poolEntry.evict("(connection is broken)")` → `HikariPool.closeConnection()`: la entrada sale del bag y la conexión física se cierra en segundo plano. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolEntry.java`
4. `delegate = ClosedConnection.CLOSED_CONNECTION`: cualquier uso posterior del proxy lanza `SQLException("Connection is closed")`, y un `close()` posterior ya no recicla nada.

## `SQLExceptionOverride`

Interfaz pública con un método por defecto y un enum de veredictos. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/SQLExceptionOverride.java`

| Veredicto | Efecto en `checkException()` |
|-----------|------------------------------|
| `CONTINUE_EVICT` (valor por defecto de `adjudicate`) | Se aplican las reglas internas |
| `DO_NOT_EVICT` | Se detiene el análisis; la conexión **no** se expulsa, aunque el `SQLState` sea `08xxx` |
| `MUST_EVICT` | Se expulsa sin mirar estado ni código |

`adjudicate()` se llama una vez por cada excepción de la cadena que se examina.

Se configura con `HikariConfig.setExceptionOverride(instancia)` o `setExceptionOverrideClassName(nombre)`; este último instancia la clase con su constructor sin argumentos y lanza `RuntimeException("Failed to instantiate class …")` si falla. `PoolBase` copia la instancia a su campo `exceptionOverride` al construirse. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`

## See Also

- [[proxies-jdbc|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) — los proxies y `ClosedConnection`
- [[generacion-de-proxies-javassist|Generación de proxies con Javassist]] ([Generación de proxies con Javassist](../concepts/generacion-de-proxies-javassist.md)) — el `try/catch` generado
- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — `closeConnection()` y los demás motivos de cierre
- [[deteccion-de-fugas|Detección de fugas]] ([Detección de fugas](../concepts/deteccion-de-fugas.md)) — la tarea que se cancela al expulsar
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — `exceptionOverride` y `exceptionOverrideClassName`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
