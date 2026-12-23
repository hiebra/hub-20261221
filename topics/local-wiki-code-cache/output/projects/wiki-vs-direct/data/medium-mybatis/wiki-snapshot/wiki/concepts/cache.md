---
title: "Caché de primer y segundo nivel"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
  - raw/repos/2026-12-22-mybatis-0002-860c800740dd.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, cache, cache-key, decoradores, segundo-nivel]
aliases: [Cache, CacheKey, PerpetualCache, TransactionalCache, TransactionalCacheManager, CacheBuilder, LruCache, FifoCache, BlockingCache, caché local, second level cache]
confidence: medium-high
volatility: warm
summary: "MyBatis tiene una caché local por executor (primer nivel, un PerpetualCache gobernado por LocalCacheScope) y una caché por namespace (segundo nivel) construida por CacheBuilder como cadena de decoradores sobre PerpetualCache. CachingExecutor accede al segundo nivel a través de un búfer transaccional (TransactionalCache) que solo vuelca al commit."
---

# Caché de primer y segundo nivel

> El paquete `org.apache.ibatis.cache` define la SPI `Cache`, la clave compuesta `CacheKey`, la implementación base `PerpetualCache` y una serie de decoradores (expulsión, limpieza periódica, serialización, logging, sincronización, bloqueo y búfer transaccional). Sobre esas piezas se montan dos niveles: la caché local de `BaseExecutor`, que vive lo que vive el executor, y la caché de namespace que `CacheBuilder` ensambla y que `CachingExecutor` consulta con semántica transaccional. Saber qué decoradores se aplican, en qué orden y con qué valores por defecto explica casi todos los comportamientos de caché observables.

## La interfaz Cache

`Cache` es la SPI para proveedores de caché. Se crea una instancia por namespace y la implementación debe tener un constructor que reciba el id (un `String`); MyBatis pasa el namespace como id. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/Cache.java`

| Método | Notas del contrato |
|---|---|
| `getId()` | Identificador de la caché |
| `putObject(key, value)` | La clave suele ser una `CacheKey`; el valor, el resultado de un select |
| `getObject(key)` | Devuelve el objeto almacenado |
| `removeObject(key)` | Según el Javadoc, desde 3.3.0 solo se llama durante un rollback para valores que faltaban en la caché, para que una caché bloqueante libere el lock; el valor devuelto no se usa |
| `clear()` | Vacía la instancia |
| `getSize()` | Opcional; el núcleo no lo llama |
| `getReadWriteLock()` | Método `default` que devuelve `null`; desde 3.2.6 el núcleo no lo llama |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/Cache.java`

`CacheException` extiende `PersistenceException` y es la excepción de todo el subsistema. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/CacheException.java`

## CacheKey

`CacheKey` es una clave compuesta, `Cloneable` y `Serializable`, que se va alimentando con `update(Object)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/CacheKey.java`

| Constante / campo | Valor |
|---|---|
| `DEFAULT_MULTIPLIER` | `37` |
| `DEFAULT_HASHCODE` | `17` |
| `hashcode` inicial | `DEFAULT_HASHCODE` |
| `multiplier` | `DEFAULT_MULTIPLIER` (campo `final`) |
| `count` inicial | `0` |
| `checksum` inicial | `0` (campo `long` sin inicializar explícitamente) |
| `updateList` | `ArrayList` vacío |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/CacheKey.java`

`update(object)` hace, en este orden:

```java
int baseHashCode = object == null ? 1 : ArrayUtil.hashCode(object);
count++;
checksum += baseHashCode;
baseHashCode *= count;
hashcode = multiplier * hashcode + baseHashCode;
updateList.add(object);
```

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/CacheKey.java`

- `updateAll(Object[])` llama a `update` por cada elemento; el constructor `CacheKey(Object[])` lo usa.
- `equals`: misma referencia → `true`; si el otro no es `CacheKey` → `false`; después compara `hashcode`, `checksum` y `count`, y solo si coinciden recorre `updateList` comparando elemento a elemento con `ArrayUtil.equals`.
- `hashCode()` devuelve el campo `hashcode`.
- `toString()` une con `:` el `hashcode`, el `checksum` y cada elemento de `updateList` (vía `ArrayUtil.toString`).
- `clone()` copia `updateList` en un `ArrayList` nuevo.
- `getUpdateCount()` devuelve `updateList.size()` (no el campo `count`).

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/CacheKey.java`

`CacheKey.NULL_CACHE_KEY` es una instancia de subclase anónima cuyo `update` y `updateAll` lanzan `CacheException("Not allowed to update a null cache key instance.")`. Se usa como centinela comparado por identidad (`combinedKey != CacheKey.NULL_CACHE_KEY`) en `DefaultResultSetHandler`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/CacheKey.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

`NullCacheKey` existe como clase aparte, `final` y `@Deprecated` ("Since 3.5.3, This class never used and will be removed future version"); sus `update`/`updateAll` lanzan `CacheException("Not allowed to update a NullCacheKey instance.")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/NullCacheKey.java`

Qué se mete en la clave (id del statement, offset, limit, SQL, valores de parámetros no `OUT`, id del entorno) lo decide `BaseExecutor.createCacheKey`; ver [[executors|Executors]] ([Executors](../concepts/executors.md)). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

## PerpetualCache

Implementación base: un `HashMap<Object, Object>` sin límite, sin expiración y sin sincronización. `putObject`, `getObject`, `removeObject`, `clear` y `getSize` delegan directamente en el mapa. `equals` y `hashCode` se basan solo en el id, y ambos lanzan `CacheException("Cache instances require an ID.")` si `getId()` es `null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/impl/PerpetualCache.java`

## Decoradores

Todos implementan `Cache`, reciben el `delegate` en el constructor y devuelven `delegate.getId()` como id.

| Decorador | Qué añade | Valor por defecto | Propiedad configurable |
|---|---|---|---|
| `LruCache` | Expulsión del menos recientemente usado | tamaño `512` | `setSize(int)` |
| `FifoCache` | Expulsión en orden de inserción | tamaño `1024` | `setSize(int)` |
| `SoftCache` | Valores envueltos en `SoftReference` | `256` enlaces duros | `setSize(int)` (número de enlaces duros) |
| `WeakCache` | Valores envueltos en `WeakReference` | `256` enlaces duros | `setSize(int)` (número de enlaces duros) |
| `ScheduledCache` | Vaciado periódico | `clearInterval = TimeUnit.HOURS.toMillis(1)` (una hora, en ms) | `setClearInterval(long)` |
| `SerializedCache` | Guarda copias serializadas (`byte[]`) | — | — |
| `LoggingCache` | Contadores `requests`/`hits` y log de ratio de aciertos | — | — |
| `SynchronizedCache` | Exclusión mutua con un `ReentrantLock` | — | — |
| `BlockingCache` | Bloquea por clave en fallo de caché | `timeout = 0` (espera indefinida) | `setTimeout(long)` en milisegundos |
| `TransactionalCache` | Búfer transaccional del segundo nivel | `clearOnCommit = false` | — |

`mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/cache/decorators/LruCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/FifoCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SoftCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/WeakCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/ScheduledCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SerializedCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/LoggingCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SynchronizedCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/BlockingCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/TransactionalCache.java`

### LruCache

El constructor llama a `setSize(512)`: sin configuración explícita, la caché LRU conserva como máximo 512 claves (hasta el commit `71f98d09d59f` eran 1024; `FifoCache` sigue en `1024`). Una caché declarada con `@CacheNamespace` sin `size` no usa este valor, porque el atributo `size` de la anotación vale `1024` por defecto y se pasa explícitamente; solo `<cache/>` sin `size` (o `@CacheNamespace(size = 0)`, que se convierte en `null`) cae en el `512`. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/cache/decorators/LruCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/CacheNamespace.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

`setSize(size)` crea un `LinkedHashMap<Object, Object>(size, .75F, true)` (orden de acceso) cuyo `removeEldestEntry` devuelve `true` cuando `size() > size`, anotando la clave en `eldestKey`. `putObject` escribe primero en el delegate y luego llama a `cycleKeyList`, que hace `keyMap.put(key, key)` y, si quedó un `eldestKey`, lo elimina del delegate. `getObject` hace `keyMap.get(key)` solo para "tocar" la clave antes de leer del delegate. Llamar a `setSize` sustituye el mapa de claves por uno nuevo y vacío. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/cache/decorators/LruCache.java`

### FifoCache

Mantiene un `Deque` (`LinkedList`) de claves. `putObject` llama primero a `cycleKeyList` (añade la clave al final y, si `keyList.size() > size`, quita la primera y la elimina del delegate) y después escribe en el delegate. No comprueba si la clave ya estaba en la cola: volver a insertar una clave existente añade otra entrada. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/FifoCache.java`

### SoftCache y WeakCache

Ambas tienen la misma estructura. `putObject` purga primero las entradas recolectadas y guarda en el delegate un `SoftEntry`/`WeakEntry` (referencia al valor registrada en una `ReferenceQueue`, con la clave como campo). `getObject` lee la referencia: si su contenido es `null` elimina la clave del delegate; si no, añade el valor al principio de `hardLinksToAvoidGarbageCollection` (bajo un `ReentrantLock`) y, si la cola supera `numberOfHardLinks`, quita el último. `removeGarbageCollectedItems` vacía la `ReferenceQueue` eliminando del delegate cada clave; se llama desde `getSize`, `putObject`, `removeObject` y `clear`. `clear` vacía además los enlaces duros. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SoftCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/WeakCache.java`

### ScheduledCache

`lastClear` se inicializa con `System.currentTimeMillis()` en el constructor. `clearWhenStale()` vacía la caché si `System.currentTimeMillis() - lastClear > clearInterval` (comparación estricta) y devuelve `true` en ese caso. Se invoca en `getSize`, `putObject`, `removeObject` y `getObject`; este último devuelve `null` directamente si se acaba de vaciar. `clear()` actualiza `lastClear` y vacía el delegate. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/ScheduledCache.java`

### SerializedCache

`putObject` lanza `CacheException("SharedCache failed to make a copy of a non-serializable object: " + object)` si el objeto no es `null` y no implementa `Serializable`; en otro caso guarda el `byte[]` resultante de serializarlo. `getObject` devuelve `null` si el delegate no tiene nada y, si no, deserializa. La deserialización llama antes a `SerialFilterChecker.check()` y usa `CustomObjectInputStream`, cuyo `resolveClass` carga las clases con `Resources.classForName`. Los errores se envuelven en `CacheException` con los mensajes `"Error serializing object.  Cause: "` y `"Error deserializing object.  Cause: "`. Cada lectura devuelve, por tanto, una copia nueva del objeto. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SerializedCache.java`

### LoggingCache

Crea su log con `LogFactory.getLog(getId())`, es decir, el nombre del logger es el id de la caché (el namespace). `getObject` incrementa `requests`, incrementa `hits` si el valor no es `null` y, con debug activo, escribe `"Cache Hit Ratio [" + getId() + "]: " + getHitRatio()`, donde el ratio es `(double) hits / (double) requests`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/LoggingCache.java`

### SynchronizedCache

Envuelve `getSize`, `putObject`, `getObject`, `removeObject` y `clear` en `lock.lock()` / `unlock()` de un único `ReentrantLock` por instancia. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SynchronizedCache.java`

### BlockingCache

Guarda un `ConcurrentHashMap<Object, CountDownLatch>` de locks por clave.

- `getObject(key)`: adquiere el lock de la clave, lee del delegate y **solo libera el lock si el valor no es `null`**. En un fallo de caché el lock queda tomado hasta que alguien haga `putObject` o `removeObject` con esa clave.
- `putObject(key, value)`: escribe en el delegate y libera el lock en `finally`.
- `removeObject(key)`: no elimina nada del delegate; solo libera el lock y devuelve `null`.
- `clear()`: delega, sin tocar los locks.
- `acquireLock`: intenta `locks.putIfAbsent(key, newLatch)` en bucle; si ya hay un latch espera sobre él, con `latch.await(timeout, TimeUnit.MILLISECONDS)` si `timeout > 0` o con `latch.await()` indefinido si no. Si la espera con timeout vence lanza `CacheException("Couldn't get a lock in " + timeout + " for the key " + key + " at the cache " + delegate.getId())`; si el hilo es interrumpido, `CacheException("Got interrupted while trying to acquire lock for key " + key, e)`.
- `releaseLock`: quita el latch del mapa y hace `countDown()`; si no había latch lanza `IllegalStateException("Detected an attempt at releasing unacquired lock. This should never happen.")`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/BlockingCache.java`

### equals y hashCode en los decoradores

`LoggingCache`, `ScheduledCache`, `SerializedCache` y `SynchronizedCache` delegan `equals` y `hashCode` en el delegate (y acaban, con la cadena estándar, en la comparación por id de `PerpetualCache`). `LruCache`, `FifoCache`, `SoftCache`, `WeakCache`, `BlockingCache` y `TransactionalCache` no los redefinen. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/LoggingCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/ScheduledCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SerializedCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SynchronizedCache.java` `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/cache/decorators/LruCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/FifoCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SoftCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/WeakCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/BlockingCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/TransactionalCache.java`

## Cómo monta CacheBuilder la cadena

`CacheBuilder(id)` acumula `implementation`, una lista de `decorators` (`addDecorator` ignora `null`), `size`, `clearInterval`, `readWrite`, `blocking` y `properties`. `build()` hace:

1. `setDefaultImplementations()`: si `implementation == null`, usa `PerpetualCache` y, si además la lista de decoradores está vacía, añade `LruCache`.
2. Instancia la caché base con el constructor `(String id)`.
3. `setCacheProperties(cache)` sobre la base.
4. **Si la clase de la caché base es exactamente `PerpetualCache`**: por cada decorador de la lista, lo instancia con el constructor `(Cache)` y le aplica `setCacheProperties`; después aplica `setStandardDecorators`.
5. **Si no** (implementación propia): no aplica ningún decorador de la lista ni los estándar; únicamente la envuelve en `LoggingCache` si su clase no es asignable a `LoggingCache`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

`setStandardDecorators(cache)` aplica, en este orden (de dentro hacia fuera):

| Paso | Condición | Acción |
|---|---|---|
| 1 | `size != null` y la caché actual tiene setter `size` | `metaCache.setValue("size", size)` sobre la caché más externa en ese momento (el último decorador de la lista) |
| 2 | `clearInterval != null` | envuelve en `ScheduledCache` y llama a `setClearInterval(clearInterval)` |
| 3 | `readWrite` | envuelve en `SerializedCache` |
| 4 | siempre | envuelve en `LoggingCache` |
| 5 | siempre | envuelve en `SynchronizedCache` |
| 6 | `blocking` | envuelve en `BlockingCache` |

Cualquier excepción en este método se envuelve en `CacheException("Error building standard cache decorators.  Cause: " + e, e)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

Con todas las opciones activas la cadena resultante es `BlockingCache → SynchronizedCache → LoggingCache → SerializedCache → ScheduledCache → LruCache (o el decorador de expulsión elegido) → PerpetualCache`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

`setCacheProperties(cache)` recorre `properties` (si no es `null`) y, para cada nombre con setter en la caché, convierte el valor `String` según el tipo del setter: `String`, `int`/`Integer`, `long`/`Long`, `short`/`Short`, `byte`/`Byte`, `float`/`Float`, `boolean`/`Boolean`, `double`/`Double`. Otro tipo lanza `CacheException("Unsupported property type for cache: '" + name + "' of type " + type)`; las propiedades sin setter se ignoran en silencio. Después, haya o no propiedades, si la caché implementa `InitializingObject` llama a `initialize()` y envuelve cualquier fallo en `CacheException("Failed cache initialization for '" + cache.getId() + "' on '" + cache.getClass().getName() + "'", e)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

Las propiedades solo se aplican a la caché base y a los decoradores de la lista; los decoradores estándar del paso `setStandardDecorators` no pasan por `setCacheProperties` (por ejemplo, el `timeout` de `BlockingCache` no se asigna por esta vía). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

Errores de construcción:

| Situación | Excepción (`CacheException`) |
|---|---|
| La implementación base no tiene constructor `(String)` | `"Invalid base cache implementation (" + cacheClass + ").  Base cache implementations must have a constructor that takes a String id as a parameter.  Cause: " + e` |
| Falla la instanciación de la base | `"Could not instantiate cache implementation (" + cacheClass + "). Cause: " + e` |
| El decorador no tiene constructor `(Cache)` | `"Invalid cache decorator (" + cacheClass + ").  Cache decorators must have a constructor that takes a Cache instance as a parameter.  Cause: " + e` |
| Falla la instanciación del decorador | `"Could not instantiate cache decorator (" + cacheClass + "). Cause: " + e` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

### De dónde vienen los argumentos

`MapperBuilderAssistant.useNewCache(typeClass, evictionClass, flushInterval, size, readWrite, blocking, props)` construye `new CacheBuilder(currentNamespace)` con `implementation(valueOrDefault(typeClass, PerpetualCache.class))`, `addDecorator(valueOrDefault(evictionClass, LruCache.class))`, `clearInterval(flushInterval)`, `size(size)`, `readWrite`, `blocking` y `properties(props)`; registra la caché en la configuración y la deja como `currentCache` del namespace. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java`

Desde XML, `XMLMapperBuilder.cacheElement` lee el elemento `<cache>` con estos valores por defecto:

| Atributo | Por defecto | Destino |
|---|---|---|
| `type` | `"PERPETUAL"` | implementación (alias resuelto) |
| `eviction` | `"LRU"` | decorador de expulsión (alias resuelto) |
| `flushInterval` | sin valor (`null`) | `clearInterval` |
| `size` | sin valor (`null`) | `size` |
| `readOnly` | `false` | `readWrite = !readOnly`, es decir `true` por defecto |
| `blocking` | `false` | `blocking` |
| hijos `<property>` | — | `properties` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`

Los alias registrados en `Configuration` son `PERPETUAL` → `PerpetualCache`, `FIFO` → `FifoCache`, `LRU` → `LruCache`, `SOFT` → `SoftCache` y `WEAK` → `WeakCache`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

Por tanto, un `<cache/>` sin atributos produce `SynchronizedCache → LoggingCache → SerializedCache → LruCache(512) → PerpetualCache`: sin `ScheduledCache` (no hay `flushInterval`) y con serialización activa. El `512` no lo fija el parseo: como `size` llega `null`, `CacheBuilder` no llama a `setSize` y queda el tamaño que pone el constructor de `LruCache`. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/cache/decorators/LruCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`

Más detalle del parseo en [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)).

## Primer nivel: la caché local de BaseExecutor

Cada `BaseExecutor` crea en su constructor dos `PerpetualCache` sin decorar: `localCache` (id `"LocalCache"`) y `localOutputParameterCache` (id `"LocalOutputParameterCache"`). Viven lo que el executor, es decir, lo que la sesión. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

- **Lectura**: en `query`, solo si `resultHandler == null`.
- **Escritura**: `queryFromDatabase` pone `EXECUTION_PLACEHOLDER` antes de `doQuery`, lo quita en `finally` y guarda la lista si no hubo excepción. Para `StatementType.CALLABLE` guarda además el objeto parámetro en `localOutputParameterCache`.
- **Vaciado** (`clearLocalCache()` vacía ambas cachés y no hace nada si el executor está cerrado): en todo `update`; en `query` cuando `queryStack == 0 && ms.isFlushCacheRequired()`; al terminar la query exterior si `localCacheScope == STATEMENT`; en `commit`; en `rollback`.
- **Cierre**: `close` pone ambos campos a `null`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

`LocalCacheScope` tiene dos valores, `SESSION` y `STATEMENT`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/LocalCacheScope.java`

El valor inicial en `Configuration` es `LocalCacheScope.SESSION`, y `XMLConfigBuilder` lee el setting `localCacheScope` con `"SESSION"` como valor por defecto. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

Con `STATEMENT` la caché local no desaparece durante la ejecución: sigue sirviendo para las queries anidadas y las cargas diferidas de un mismo statement, y se vacía cuando `queryStack` vuelve a `0`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java`

La caché local no es opcional ni depende de `cacheEnabled`: ese flag solo decide si `Configuration.newExecutor` envuelve el executor en `CachingExecutor`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

`DefaultSqlSession` también expone el vaciado llamando a `executor.clearLocalCache()`. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java`

## Segundo nivel: CachingExecutor y el búfer transaccional

`CachingExecutor` tiene su propio `TransactionalCacheManager` (`tcm`). La caché de un statement es `ms.getCache()`, que es la del namespace (`currentCache`) asignada al construir el `MappedStatement`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/MapperBuilderAssistant.java`

Flujo de `query`:

1. Si `ms.getCache() == null`, delega directamente.
2. `flushCacheIfRequired(ms)`: si `ms.isFlushCacheRequired()`, `tcm.clear(cache)`.
3. Si `ms.isUseCache() && resultHandler == null`: `ensureNoOutParams` (lanza `ExecutorException` para statements `CALLABLE` con parámetros que no sean `IN`), `tcm.getObject(cache, key)`; si devuelve `null`, ejecuta `delegate.query(...)` y hace `tcm.putObject(cache, key, list)`.
4. Si no, delega directamente (sin leer ni escribir el segundo nivel).

`update` y `queryCursor` llaman a `flushCacheIfRequired(ms)` y delegan. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java`

Valores por defecto de los flags en statements XML: `flushCache` vale `!isSelect` y `useCache` vale `isSelect`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java`

### TransactionalCacheManager

Mantiene un `HashMap<Cache, TransactionalCache>` y crea el `TransactionalCache` de cada caché bajo demanda con `computeIfAbsent(cache, TransactionalCache::new)`. `clear`, `getObject` y `putObject` actúan sobre el envoltorio de la caché indicada; `commit()` y `rollback()` recorren todos los envoltorios. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/TransactionalCacheManager.java`

### TransactionalCache

Estado: `delegate`, `clearOnCommit` (inicialmente `false`), `entriesToAddOnCommit` (`HashMap`) y `entriesMissedInCache` (`HashSet`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/TransactionalCache.java`

| Operación | Efecto |
|---|---|
| `getObject(key)` | Lee **siempre** del delegate. Si el valor es `null`, anota la clave en `entriesMissedInCache`. Si `clearOnCommit` es `true` devuelve `null`; si no, el valor leído |
| `putObject(key, value)` | Solo guarda en `entriesToAddOnCommit`; no toca el delegate |
| `removeObject(key)` | Devuelve `null` sin hacer nada |
| `clear()` | `clearOnCommit = true` y vacía `entriesToAddOnCommit`; no toca el delegate |
| `commit()` | Si `clearOnCommit`, `delegate.clear()`; después `flushPendingEntries()` y `reset()` |
| `rollback()` | `unlockMissedEntries()` y `reset()` |
| `reset()` | `clearOnCommit = false`; vacía `entriesToAddOnCommit` y `entriesMissedInCache` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/TransactionalCache.java`

- `flushPendingEntries()` hace `delegate.putObject` de cada entrada pendiente y, además, `delegate.putObject(key, null)` para cada clave de `entriesMissedInCache` que no esté entre las pendientes. Ese `put` de `null` existe para que una `BlockingCache` libere el lock tomado en el fallo de lectura.
- `unlockMissedEntries()` llama a `delegate.removeObject(key)` por cada clave fallada; si lanza, se registra un `log.warn("Unexpected exception while notifying a rollback to the cache adapter. Consider upgrading your cache adapter to the latest version. Cause: " + e)` y se continúa.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/TransactionalCache.java`

Consecuencias: lo que una sesión lee de base de datos no es visible para otras sesiones hasta que hace commit; tras un `flushCache` dentro de la transacción, esa sesión deja de ver el segundo nivel (`getObject` devuelve `null`) hasta el commit, que es cuando se vacía de verdad la caché compartida. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/TransactionalCache.java`

### Cuándo se hace commit o rollback del búfer

| Llamada en `CachingExecutor` | Efecto sobre `tcm` |
|---|---|
| `commit(required)` | `tcm.commit()` tras `delegate.commit(required)`, sea cual sea `required` |
| `rollback(required)` | `tcm.rollback()` en `finally`, **solo si `required`** |
| `close(forceRollback)` | `tcm.rollback()` si `forceRollback`; `tcm.commit()` en caso contrario; después `delegate.close(forceRollback)` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java`

## Casos límite y rarezas

- `close(false)` en `CachingExecutor` vuelca el búfer al segundo nivel (`tcm.commit()`) aunque no se haya llamado a `commit`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java`
- `TransactionalCache.getObject` consulta el delegate incluso con `clearOnCommit` activo (y anota el fallo), aunque luego devuelva `null`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/TransactionalCache.java`
- Con una implementación de `Cache` propia, `CacheBuilder` ignora `eviction`, `size`, `flushInterval`, `readOnly` y `blocking`: solo aplica las propiedades y añade `LoggingCache`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`
- `size` se asigna al decorador más externo en ese momento; si ese decorador no tiene setter `size`, el valor se descarta sin error. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/CacheBuilder.java`
- En `SerializedCache` el mensaje de error dice "SharedCache", no "SerializedCache". `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SerializedCache.java`
- El mensaje de timeout de `BlockingCache` no indica la unidad (`"Couldn't get a lock in " + timeout + ...`), aunque la espera se hace en milisegundos. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/BlockingCache.java`
- `CacheKey.NULL_CACHE_KEY` y la clase `NullCacheKey` coexisten con mensajes de excepción distintos; la segunda está obsoleta. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/CacheKey.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/NullCacheKey.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — dónde encajan los dos niveles de caché en el flujo de una query
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — `BaseExecutor` (caché local, `createCacheKey`) y `CachingExecutor`
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — `MappedStatement.getCache()`, `isUseCache()`, `isFlushCacheRequired()` y `CacheBuilder`
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — parseo de `<cache>` y `<cache-ref>`
- [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)) — uso de la caché local para cargas diferidas
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — `cacheEnabled` y `localCacheScope`
- [[io-recursos-y-vfs|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)) — artículo relacionado que remite a este
- [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) — artículo relacionado que remite a este
- [[mybatis-historial-de-cambios|Historial de cambios de MyBatis]] ([Historial de cambios de MyBatis](../references/mybatis-historial-de-cambios.md)) — registro del cambio del tamaño por defecto de `LruCache` (1024 → 512)

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/cache/Cache.java, CacheException.java, CacheKey.java, NullCacheKey.java, TransactionalCacheManager.java; cache/impl/PerpetualCache.java; cache/decorators/BlockingCache.java, FifoCache.java, LoggingCache.java, LruCache.java, ScheduledCache.java, SerializedCache.java, SoftCache.java, SynchronizedCache.java, TransactionalCache.java, WeakCache.java; mapping/CacheBuilder.java; executor/BaseExecutor.java y executor/CachingExecutor.java; session/LocalCacheScope.java; consultados parcialmente: session/Configuration.java, session/defaults/DefaultSqlSession.java, builder/MapperBuilderAssistant.java, builder/xml/XMLMapperBuilder.java, builder/xml/XMLStatementBuilder.java, builder/xml/XMLConfigBuilder.java, executor/resultset/DefaultResultSetHandler.java
- [Collection: mybatis @ 860c800740dd (delta)](../../raw/repos/2026-12-22-mybatis-0002-860c800740dd.md) — manifiesto delta `71f98d09d59f..860c800740dd`; ficheros citados: cache/decorators/LruCache.java, session/defaults/DefaultSqlSession.java
