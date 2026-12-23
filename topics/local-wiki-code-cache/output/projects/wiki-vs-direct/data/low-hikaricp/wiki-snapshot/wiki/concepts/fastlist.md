---
title: "FastList"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, fastlist, estructuras-de-datos, rendimiento]
aliases: [FastList, lista sin comprobación de rango]
summary: "Implementación mínima de List sobre un array, sin comprobación de rangos, con borrado por identidad que busca desde el final. HikariCP la usa para las sentencias abiertas de cada conexión y para la caché por hilo del ConcurrentBag."
---

# FastList

> `FastList<T>` es una lista respaldada por un array que renuncia a casi todo lo que hace segura a `ArrayList`: no comprueba índices, no detecta modificaciones concurrentes y solo implementa las operaciones que el pool necesita. Está pensada para listas pequeñas, de vida corta y accedidas por un único hilo (o bajo sincronización externa). Implementación en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/FastList.java`.

## Características

- Declara `implements List<T>, RandomAccess, Serializable`.
- Capacidad inicial **32** con `FastList(Class<?> clazz)`, o la indicada con `FastList(Class<?> clazz, int capacity)`. El array se crea con `Array.newInstance(clazz, capacidad)`, por eso el constructor necesita la clase del elemento.
- Al llenarse, **duplica** la capacidad (`oldCapacity << 1`).

## Operaciones implementadas

| Método | Comportamiento |
|--------|----------------|
| `add(T)` | Añade al final; crece si hace falta; devuelve `true` |
| `get(int)` | Acceso directo al array, **sin comprobación de rango** |
| `removeLast()` | Quita y devuelve el último elemento (no comprueba que la lista no esté vacía) |
| `remove(Object)` | Busca **desde el final** comparando por identidad (`==`), compacta y devuelve `true`; `false` si no está |
| `remove(int)` | Devuelve `null` si `size == 0`; si no, compacta y devuelve el elemento |
| `set(int, T)` | Sustituye y devuelve el anterior |
| `clear()` | Pone a `null` las posiciones ocupadas y `size = 0` |
| `size()`, `isEmpty()` | — |
| `iterator()` | Iterador simple sin `remove()`; `next()` lanza `NoSuchElementException("No more elements in FastList")` al agotarse |

## Operaciones no soportadas

Lanzan `UnsupportedOperationException`: `contains`, `toArray` (ambas variantes), `containsAll`, `addAll` (ambas), `removeAll`, `retainAll`, `add(int, T)`, `indexOf`, `lastIndexOf`, `listIterator` (ambas), `subList`, `clone`, `forEach`, `spliterator`, `removeIf`, `replaceAll` y `sort`.

Como `forEach` no está soportado, la lista se puede recorrer con un bucle *for-each* del lenguaje (que usa `iterator()`), pero no con `lista.forEach(...)`.

## Usos en HikariCP

| Uso | Capacidad | Por qué encaja |
|-----|-----------|----------------|
| `PoolEntry.openStatements` (`FastList<Statement>`) | 16 | `remove(Object)` es más eficiente cuando el elemento es el último (según su Javadoc), que es el caso al cerrar la sentencia abierta más recientemente. Los accesos van sincronizados en `ProxyConnection`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolEntry.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyConnection.java` |
| Lista por hilo del `ConcurrentBag` | 16 | Solo la toca su hilo; `borrow()` la recorre desde el final con `remove(int)`. Se usa cuando no hacen falta referencias débiles; en ese otro caso se usa un `ArrayList`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/ConcurrentBag.java` |

## See Also

- [[concurrentbag|ConcurrentBag]] ([ConcurrentBag](../concepts/concurrentbag.md)) — almacenamiento por hilo
- [[proxies-jdbc|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) — seguimiento de sentencias abiertas
- [[clocksource|ClockSource]] ([ClockSource](../concepts/clocksource.md)) — la otra utilidad de bajo nivel
- [[hikaricp-mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/hikaricp-mapa-de-paquetes-y-clases.md)) — paquete `util`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
