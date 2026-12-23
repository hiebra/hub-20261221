---
title: "ConcurrentBag"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, concurrentbag, concurrencia, lock-free]
aliases: [bag, IConcurrentBagEntry, IBagStateListener, handoff queue]
summary: "Contenedor concurrente sin bloqueos donde HikariPool guarda sus PoolEntry. Combina una lista por hilo, una lista compartida copy-on-write y una SynchronousQueue de traspaso directo; el estado de cada entrada se cambia con compare-and-set."
---

# ConcurrentBag

> `ConcurrentBag<T extends IConcurrentBagEntry>` es la estructura en la que `HikariPool` guarda todas sus `PoolEntry`. Las entradas prestadas no se sacan de ninguna colección: solo cambian de estado mediante CAS. El préstamo busca primero en una lista local al hilo, después en la lista compartida y, por último, espera en una cola de traspaso directo a que alguien devuelva o añada una entrada. Toda la implementación está en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/ConcurrentBag.java`.

## Estados de una entrada

`IConcurrentBagEntry` define cuatro estados y tres operaciones (`compareAndSet`, `setState`, `getState`):

| Constante | Valor | Significado |
|-----------|-------|-------------|
| `STATE_NOT_IN_USE` | 0 | Disponible |
| `STATE_IN_USE` | 1 | Prestada |
| `STATE_REMOVED` | -1 | Eliminada del bag |
| `STATE_RESERVED` | -2 | Apartada temporalmente (no prestable) para retirarla o comprobarla |

`PoolEntry` implementa la interfaz con un `AtomicIntegerFieldUpdater` sobre su campo volátil `state`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolEntry.java`

## Estructuras internas

- `sharedList`: `CopyOnWriteArrayList<T>` con **todas** las entradas, estén o no prestadas.
- `threadLocalList`: `ThreadLocal<List<Object>>` con las entradas que este hilo devolvió recientemente. Es un `FastList` de capacidad 16, o un `ArrayList` de `WeakReference` cuando se usan referencias débiles.
- `handoffQueue`: `SynchronousQueue<T>` en modo justo (`new SynchronousQueue<>(true)`).
- `waiters`: `AtomicInteger` con el número de hilos esperando.
- `listener`: `IBagStateListener`, con un único método `addBagItem(int waiting)`; lo implementa `HikariPool`.

Las referencias débiles se usan cuando el *classloader* de `ConcurrentBag` no es el *system classloader* (típico en contenedores, para evitar fugas al redesplegar). La propiedad de sistema `com.zaxxer.hikari.useWeakReferences`, si está definida, fuerza el valor; una `SecurityException` al consultarlo da `true`.

## `borrow(timeout, timeUnit)`

1. Recorre la lista local del hilo **desde el final**, quitando cada elemento; devuelve el primero cuyo CAS `NOT_IN_USE → IN_USE` tenga éxito (otros hilos pueden haberlo "robado" a través de la lista compartida).
2. Incrementa `waiters` y recorre `sharedList` intentando el mismo CAS. Si lo consigue y había más de un esperando (`waiting > 1`), llama a `listener.addBagItem(waiting - 1)`, porque puede haberle quitado la entrada a otro hilo.
3. Si no encuentra nada, llama a `listener.addBagItem(waiting)` y hace `handoffQueue.poll()` con el tiempo restante. Devuelve `null` si el `poll` expira; si recibe una entrada pero pierde el CAS, descuenta el tiempo transcurrido y repite **mientras queden más de 10 000 ns**.
4. En el `finally` decrementa `waiters`.

## `requite(bagEntry)` — devolución

1. `setState(STATE_NOT_IN_USE)`.
2. Mientras haya esperando (`waiters > 0`): si la entrada ya no está `NOT_IN_USE` (alguien la tomó de la lista compartida) o `handoffQueue.offer()` tiene éxito, termina. Si no, cede CPU: `parkNanos(10 µs)` si el hilo es virtual, o cada 256 iteraciones (`(i & 0xff) == 0xff`), o cuando `waiting > 1 && i % waiting == 0`; en el resto de iteraciones, `Thread.yield()`.
3. Si no había esperando (o dejaron de esperar), añade la entrada a la lista local del hilo **solo si tiene menos de 16 elementos**.

La detección de hilos virtuales se hace con un `MethodHandle` a `Thread.isVirtual()` resuelto en la carga de la clase; si el método no existe (JDK antiguos) se asume `false`.

## `add`, `remove`, `reserve`, `unreserve`

- `add(bagEntry)`: lanza `IllegalStateException` si el bag está cerrado. Añade a `sharedList` y hace *spin* con `Thread.yield()` mientras haya esperando, la entrada siga `NOT_IN_USE` y `handoffQueue.offer()` falle.
- `remove(bagEntry)`: solo acepta entradas `IN_USE` o `RESERVED` (CAS a `REMOVED`); en otro caso registra un aviso y devuelve `false` (salvo que el bag esté cerrado). Después la quita de `sharedList` y de la lista local del hilo que llama.
- `reserve(bagEntry)`: CAS `NOT_IN_USE → RESERVED`. Es el paso previo obligatorio para retirar una conexión ociosa.
- `unreserve(bagEntry)`: CAS `RESERVED → NOT_IN_USE` y después el mismo bucle de traspaso que `requite` (sin tocar la lista local).
- `close()`: solo pone `closed = true`; a partir de ahí `add()` falla.

## Consultas

- `values(state)`: copia filtrada de `sharedList` **en orden inverso**; `values()`: clon completo.
- `getCount(state)`, `size()` (tamaño de `sharedList`), `getWaitingThreadCount()`.
- `getStateCounts()`: array de 6 posiciones indexado por estado, con `[4]` = tamaño y `[5]` = esperando.

`HikariPool` construye sus contadores sobre estas consultas: activas = `getCount(STATE_IN_USE)`, ociosas = `getCount(STATE_NOT_IN_USE)`, totales = `size()`. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`

## Cómo responde el pool a `addBagItem`

`HikariPool.addBagItem(waiting)` encola un creador de conexiones solo si `waiting` supera el tamaño actual de la cola de `addConnectionExecutor`, de modo que no se acumulan más peticiones de creación que hilos esperando. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`

## See Also

- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — dónde encaja el bag
- [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)) — quién llama a `borrow()`
- [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)) — quién llama a `add()` y atiende `addBagItem`
- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — usos de `reserve()`/`unreserve()`/`remove()`
- [[fastlist|FastList]] ([FastList](../concepts/fastlist.md)) — la lista usada en el almacenamiento por hilo
- [[apagado-del-pool|Apagado del pool]] ([Apagado del pool](../concepts/apagado-del-pool.md)) — cierre del bag al apagar

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
