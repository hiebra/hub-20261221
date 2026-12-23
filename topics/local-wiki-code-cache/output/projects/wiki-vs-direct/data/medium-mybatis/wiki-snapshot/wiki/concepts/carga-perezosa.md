---
title: "Carga perezosa (lazy loading)"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, lazy-loading, proxy, javassist, cglib, serializacion]
aliases: [lazy loading, ResultLoaderMap, ResultLoader, LoadPair, ProxyFactory, JavassistProxyFactory, CglibProxyFactory, AbstractSerialStateHolder, AbstractEnhancedDeserializationProxy, aggressiveLazyLoading, lazyLoadTriggerMethods]
confidence: medium-high
volatility: warm
summary: "Cómo MyBatis difiere las consultas anidadas: ResultLoaderMap y ResultLoader guardan la consulta pendiente, un proxy (Javassist por defecto, CGLIB obsoleto) intercepta getters, setters y métodos disparadores, y AbstractSerialStateHolder permite serializar objetos con propiedades sin cargar y recargarlas tras deserializar mediante configurationFactory."
---

# Carga perezosa (lazy loading)

> La carga perezosa permite que una propiedad mapeada con una consulta anidada (`select`) no se ejecute al mapear la fila, sino la primera vez que se accede a ella. MyBatis lo consigue sustituyendo el objeto resultado por un proxy de subclase que lleva asociado un `ResultLoaderMap` con las consultas pendientes. El paquete `executor.loader` contiene el almacén de cargas, el ejecutor de la consulta diferida, las dos fábricas de proxies y el mecanismo para que todo sobreviva a la serialización Java.

## Piezas del subsistema

| Clase | Papel |
|---|---|
| `ResultLoaderMap` | Almacén, por objeto resultado, de las propiedades aún no cargadas (`LoadPair`) |
| `ResultLoaderMap.LoadPair` | Una propiedad pendiente: sabe cargarse y es `Serializable` |
| `ResultLoader` | Ejecuta la consulta anidada y adapta la lista al tipo destino |
| `ProxyFactory` | Interfaz de creación de proxies: `createProxy(target, lazyLoader, configuration, objectFactory, constructorArgTypes, constructorArgs)` y `setProperties(Properties)` (por defecto no hace nada) |
| `javassist.JavassistProxyFactory` | Implementación por defecto |
| `cglib.CglibProxyFactory` | Implementación obsoleta (`@Deprecated`, "Since 3.5.10, use Javassist instead") |
| `AbstractSerialStateHolder` | Forma serializada de un proxy con propiedades pendientes |
| `AbstractEnhancedDeserializationProxy` | Lógica del proxy que se crea al deserializar |
| `WriteReplaceInterface` | Interfaz con `writeReplace()` que se añade al proxy |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoader.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ProxyFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/cglib/CglibProxyFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/AbstractSerialStateHolder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/AbstractEnhancedDeserializationProxy.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/WriteReplaceInterface.java`

En la raíz del paquete existen además `org.apache.ibatis.executor.loader.CglibProxyFactory` y `org.apache.ibatis.executor.loader.JavassistProxyFactory`: clases `@Deprecated` vacías que solo extienden a las de los subpaquetes `cglib` y `javassist`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/CglibProxyFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/JavassistProxyFactory.java`

## Configuración

| Setting | Valor por defecto | Efecto |
|---|---|---|
| `lazyLoadingEnabled` | `false` | Valor inicial del flag `lazy` de cada `ResultMapping` |
| `aggressiveLazyLoading` | `false` | Si es `true`, cualquier método del proxy carga todas las propiedades pendientes |
| `lazyLoadTriggerMethods` | `equals`, `clone`, `hashCode`, `toString` | Métodos que cargan todas las propiedades pendientes |
| `proxyFactory` | `new JavassistProxyFactory()` (la del subpaquete `javassist`) | Fábrica de proxies |
| `configurationFactory` | `null` | Clase con método estático `getConfiguration()` usada para recargar tras deserializar |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

`Configuration.setProxyFactory(null)` no deja el campo a `null`: instala un `JavassistProxyFactory` nuevo. `XMLConfigBuilder` llama siempre a `setProxyFactory(createInstance(props.getProperty("proxyFactory")))`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`

El flag por mapping se decide así:

- `ResultMapping.Builder` inicializa `lazy = configuration.isLazyLoadingEnabled()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/ResultMapping.java`
- En XML, el atributo `fetchType` lo sobrescribe: `lazy` es `true` si `fetchType` (por defecto `"lazy"` cuando `lazyLoadingEnabled` es `true`, `"eager"` si no) vale exactamente `"lazy"`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java`
- En anotaciones, `isLazy(Result)` parte de `lazyLoadingEnabled` y lo sustituye por `fetchType == FetchType.LAZY` cuando `@One` o `@Many` tienen `select` no vacío y un `fetchType` distinto de `FetchType.DEFAULT`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

## Cuándo se crea un proxy y cuándo se registra una carga

Ambas cosas ocurren en `DefaultResultSetHandler`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java`

1. Por cada fila se crea un `ResultLoaderMap` nuevo.
2. Tras instanciar el objeto, si **algún** mapping de propiedad del result map tiene `nestedQueryId` y `isLazy()`, el objeto se reemplaza por `configuration.getProxyFactory().createProxy(...)`. Basta un mapping perezoso; el proxy se crea aunque luego no llegue a registrarse ninguna carga.
3. Al evaluar cada mapping con consulta anidada (`getNestedQueryMappingValue`):

| Situación | Acción |
|---|---|
| El parámetro de la consulta anidada es `null` | No se registra nada; la propiedad queda `null` |
| `executor.isCached(nestedQuery, key)` | `executor.deferLoad(...)`: la asignación se delega en el executor y no se registra carga perezosa, aunque el mapping sea `lazy` |
| No cacheada y `propertyMapping.isLazy()` | `lazyLoader.addLoader(property, metaResultObject, resultLoader)` |
| No cacheada y no perezosa | `resultLoader.loadResult()` inmediato |

4. Una fila con cargas pendientes (`lazyLoader.size() > 0`) cuenta como fila con valores, aunque todas sus columnas sean nulas.

Las consultas anidadas en argumentos de constructor nunca son perezosas: siempre se ejecuta `loadResult()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java` Véase [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)).

## `ResultLoaderMap`

Internamente es un `HashMap<String, LoadPair>` cuya clave es el **primer segmento** de la propiedad (partida por `.`) en mayúsculas con `Locale.ENGLISH`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java`

| Método | Comportamiento |
|---|---|
| `addLoader(property, metaResultObject, resultLoader)` | Inserta (o sobrescribe) el `LoadPair` bajo la clave del primer segmento. Lanza `ExecutorException` si la propiedad es anidada (su primer segmento en mayúsculas no es igual, ignorando mayúsculas, a la propiedad completa) y la clave ya existe |
| `hasLoader(property)` | `containsKey(property.toUpperCase(Locale.ENGLISH))` |
| `load(property)` | **Extrae** el `LoadPair` de la clave; si existe llama a `pair.load()` y devuelve `true`; si no, `false` |
| `remove(property)` | Elimina la carga pendiente sin ejecutarla |
| `loadAll()` | Copia las claves a un array y llama a `load` con cada una |
| `getProperties()` | Copia del mapa (`new HashMap<>(loaderMap)`) |
| `getPropertyNames()`, `size()`, `isEmpty()` | Vista directa del mapa |

El mensaje del error de `addLoader` es `"Nested lazy loaded result property '<prop>' for query id '<id> already exists in the result map. The leftmost property of all lazy loaded properties must be unique within a result map."` (en el código falta la comilla de cierre tras el id). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java`

Como `load` extrae el par antes de ejecutarlo, cada propiedad se carga una sola vez y, si la consulta falla, la carga no queda pendiente. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java`

## `ResultLoader`

Guarda `configuration`, `executor`, `mappedStatement`, `parameterObject`, `targetType`, `cacheKey`, `boundSql`, un `ResultExtractor` y el id del hilo que lo creó (`creatorThreadId`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoader.java`

`loadResult()` ejecuta `selectList()` y convierte la lista con `resultExtractor.extractObjectFromList(list, targetType)`. `selectList()`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoader.java`

1. Usa el executor original, salvo que el hilo actual **no** sea el creador o que `executor.isClosed()`; en esos casos crea uno nuevo con `newExecutor()`.
2. Llama a `localExecutor.query(mappedStatement, parameterObject, RowBounds.DEFAULT, Executor.NO_RESULT_HANDLER, cacheKey, boundSql)`.
3. En `finally`, si el executor es uno nuevo, lo cierra con `close(false)`.

`newExecutor()` necesita el `Environment` de la configuración: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoader.java`

- sin `Environment`: `ExecutorException("ResultLoader could not load lazily.  Environment was not configured.")`;
- sin `DataSource`: `ExecutorException("ResultLoader could not load lazily.  DataSource was not configured.")`;
- en otro caso: `transactionFactory.newTransaction(ds, null, false)` y `configuration.newExecutor(tx, ExecutorType.SIMPLE)`.

Es decir, una carga perezosa disparada después de cerrar la sesión (o desde otro hilo) abre su propia conexión con una transacción nueva y la cierra al terminar. Véase [[executors|Executors]] ([Executors](../concepts/executors.md)) y [[transacciones|Transacciones]] ([Transacciones](../concepts/transacciones.md)).

`ResultExtractor.extractObjectFromList` adapta la lista al tipo destino en este orden: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/ResultExtractor.java`

| Condición | Resultado |
|---|---|
| `targetType` asignable desde la clase de la lista | La propia lista |
| `objectFactory.isCollection(targetType)` | Colección nueva de ese tipo con `addAll(list)` |
| `targetType.isArray()` | Array del tipo componente (los primitivos se copian elemento a elemento) |
| Lista con más de un elemento | `ExecutorException("Statement returned more than one row, where no more than one was expected.")` |
| Lista con un elemento | Ese elemento |
| Lista vacía | `null` |

## Los proxies

### Creación

Las dos fábricas tienen la misma estructura. El constructor comprueba que la librería está en el classpath y, si no, lanza `IllegalStateException`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/cglib/CglibProxyFactory.java`

| Fábrica | Clase comprobada | Mensaje |
|---|---|---|
| Javassist | `javassist.util.proxy.ProxyFactory` | `"Cannot enable lazy loading because Javassist is not available. Add Javassist to your classpath."` |
| CGLIB | `net.sf.cglib.proxy.Enhancer` | `"Cannot enable lazy loading because CGLIB is not available. Add CGLIB to your classpath."` |

`createProxy` construye el callback `EnhancedResultObjectProxyImpl` (que captura `aggressiveLazyLoading` y `lazyLoadTriggerMethods` de la configuración en ese momento), llama a `createStaticProxy` y copia los campos del objeto original al proxy con `PropertyCopier.copyBeanProperties(type, target, enhanced)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java` `PropertyCopier` copia campo a campo subiendo por la jerarquía de clases e ignora cualquier excepción por campo. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/property/PropertyCopier.java`

`createStaticProxy` crea una **subclase** del tipo resultado: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/cglib/CglibProxyFactory.java`

- Si el tipo declara ya un método `writeReplace` (`getDeclaredMethod`), solo se emite un log de depuración (`"writeReplace method was found on bean <tipo>, make sure it returns this"`); si no lo declara, el proxy implementa además `WriteReplaceInterface`.
- Javassist instancia siempre con `enhancer.create(typesArray, valuesArray)` usando los tipos y valores de los argumentos de constructor con que se creó el objeto original; un fallo se envuelve en `ExecutorException("Error creating lazy proxy.  Cause: " + e)`.
- CGLIB usa `enhancer.create()` si no hay argumentos de constructor y `enhancer.create(typesArray, valuesArray)` si los hay, sin envolver excepciones, y escribe en cada creación el aviso `"CglibProxyFactory is deprecated. Use another proxy factory implementation."`.

### Intercepción de métodos

El callback (`invoke` en Javassist, `intercept` en CGLIB) hace lo mismo en ambas implementaciones, bajo un `ReentrantLock` propio del proxy: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/cglib/CglibProxyFactory.java`

| Orden | Condición | Acción |
|---|---|---|
| 1 | El método se llama `writeReplace` | Serialización (ver más abajo); no se invoca el método original |
| 2 | Hay cargas pendientes, el método no es `finalize`, y (`aggressive` o el nombre está en `lazyLoadTriggerMethods`) | `lazyLoader.loadAll()` |
| 3 | Hay cargas pendientes, no es `finalize` y es un setter | `lazyLoader.remove(propiedad)`: asignar una propiedad descarta su carga pendiente |
| 4 | Hay cargas pendientes, no es `finalize` y es un getter | Si `lazyLoader.hasLoader(propiedad)`, `lazyLoader.load(propiedad)` |
| 5 | Siempre (salvo caso 1) | Se invoca el método real (`methodProxy.invoke(enhanced, args)` / `methodProxy.invokeSuper(enhanced, args)`) |

Detalles:

- Getter y setter se reconocen por nombre: getter si empieza por `get` con más de 3 caracteres o por `is` con más de 2; setter si empieza por `set` con más de 3. La propiedad se obtiene con `PropertyNamer.methodToProperty`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/property/PropertyNamer.java`
- La comparación con `lazyLoadTriggerMethods` es por nombre de método exacto, sin mirar la firma. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java`
- `finalize` nunca dispara cargas. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java`
- Cualquier `Throwable` se relanza desenvuelto con `ExceptionUtil.unwrapThrowable`, y en `finally` se libera el lock y se hace `ErrorContext.instance().reset()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java`
- Como la clave del `ResultLoaderMap` es el primer segmento, una propiedad perezosa anidada (`a.b`) se carga al llamar al getter de `a`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java`

Con `aggressiveLazyLoading = true`, la primera llamada a cualquier método del proxy (salvo `finalize` y `writeReplace`) carga todo; con `false`, cada propiedad se carga al invocar su getter, y los métodos disparadores cargan todas. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java`

## `LoadPair`: la carga en sí

Un `LoadPair` guarda el nombre de la propiedad y, como campos `transient`, el `MetaObject` del resultado, el `ResultLoader`, el logger y un objeto centinela `serializationCheck`. Para sobrevivir a la serialización guarda también, **solo si** el objeto original es `Serializable` **y** el parámetro de la consulta es `Serializable`: el id del statement (`mappedStatement`), el parámetro (`mappedParameter`) y la clase `configurationFactory` de la configuración. Si el objeto es serializable pero el parámetro no, se emite un log de depuración indicando que la propiedad no podrá cargarse tras deserializar. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java`

`load()` (sin argumentos) exige que `metaResultObject` y `resultLoader` no sean `null` (`IllegalArgumentException("metaResultObject is null")` / `"resultLoader is null"`) y delega en `load(null)`. `load(userObject)`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java`

1. Si falta el `MetaObject` o el `ResultLoader` (el par viene de una deserialización):
   - si `mappedParameter` es `null`: `ExecutorException("Property [<prop>] cannot be loaded because required parameter of mapped statement [<id>] is not serializable.")`;
   - obtiene la `Configuration` vía `configurationFactory` (ver abajo) y de ella el `MappedStatement`; si es `null`: `ExecutorException("Cannot lazy load property [<prop>] of deserialized object [<clase>] because configuration does not contain statement [<id>]")`;
   - crea `metaResultObject = config.newMetaObject(userObject)` y un `ResultLoader` con un `ClosedExecutor`, el tipo del setter de la propiedad como destino, y `cacheKey` y `boundSql` a `null`.
2. Si `serializationCheck == null` (el campo `transient` no se restaura al deserializar), reemplaza el `ResultLoader` por otro igual pero con un `ClosedExecutor` nuevo; el comentario explica que probablemente se está en otro hilo y los executors no son thread-safe.
3. `metaResultObject.setValue(property, resultLoader.loadResult())`.

`ClosedExecutor` es un `BaseExecutor` interno cuyo `isClosed()` devuelve siempre `true` y cuyas operaciones `do*` lanzan `UnsupportedOperationException("Not supported.")`; su única función es forzar a `ResultLoader` a crear un executor nuevo. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java`

### `configurationFactory`

`LoadPair.getConfiguration()` invoca por reflexión el método `getConfiguration` (constante `FACTORY_METHOD`) declarado en la clase `configurationFactory`. Si el método no es accesible lo hace accesible temporalmente dentro de `AccessController.doPrivileged`. Errores, todos `ExecutorException`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java`

| Condición | Mensaje |
|---|---|
| `configurationFactory == null` | `"Cannot get Configuration as configuration factory was not set."` |
| El método no es `static` | `"Cannot get Configuration as factory method [<clase>]#[getConfiguration] is not static."` |
| No existe el método | `"Cannot get Configuration as factory class [<clase>] is missing factory method of name [getConfiguration]."` |
| El método lanza una excepción | `"Cannot get Configuration as factory method [<clase>]#[getConfiguration] threw an exception."` |
| No devuelve un `Configuration` | `"Cannot get Configuration as factory method [<clase>]#[getConfiguration] didn't return [class ...Configuration] but [<clase o null>]."` |

## Serialización

### Escritura

Cuando se serializa un proxy, Java llama a su `writeReplace`, que el callback intercepta: crea un objeto "original" del tipo real (`objectFactory.create(type)` o con los argumentos de constructor), copia en él los campos del proxy y: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java`

- si **no** quedan cargas pendientes devuelve el objeto original (se serializa el bean normal, sin rastro del proxy);
- si quedan, devuelve un `JavassistSerialStateHolder` / `CglibSerialStateHolder` con el original, `lazyLoader.getProperties()`, el `ObjectFactory` y los argumentos de constructor.

`AbstractSerialStateHolder` es `Externalizable`. `writeExternal` escribe en un `ObjectOutputStream` auxiliar guardado en un `ThreadLocal` estático: en la primera llamada del hilo ("first round") lo crea sobre un `ByteArrayOutputStream` propio; las llamadas anidadas (holders dentro del grafo del bean) reutilizan el stream de la primera. En él escribe, por orden, `userBean`, `unloadedProperties`, `objectFactory`, `constructorArgTypes` y `constructorArgs`; después escribe en el stream real `out` el `byte[]` de su propio `ByteArrayOutputStream`, y si era la primera ronda elimina el `ThreadLocal`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/AbstractSerialStateHolder.java`

### Lectura

`readExternal` lee un objeto: si es un array lo guarda como `userBeanBytes`, si no como `userBean`; y si el stream es un `ObjectInputStream` conserva su `ObjectInputFilter`. `readResolve`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/AbstractSerialStateHolder.java`

1. Si ya hay `userBean` y `userBeanBytes` está vacío ("second run"), devuelve `userBean`.
2. Llama a `SerialFilterChecker.check()`, que la primera vez, si no hay filtro de serialización JEP-290 global, escribe un aviso recomendando definirlo. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/SerialFilterChecker.java`
3. Abre un `ObjectInputStream` sobre `userBeanBytes`; si se capturó un filtro del stream exterior distinto del que ya tenga el interior, se lo aplica. Lee los cinco objetos en el mismo orden.
4. `IOException` → `StreamCorruptedException`; `ClassNotFoundException` → `InvalidClassException` (ambas con la causa original).
5. Devuelve `createDeserializationProxy(userBean, unloadedProperties, objectFactory, constructorArgTypes, constructorArgs)`, que cada subclase implementa creando una fábrica nueva (`new JavassistProxyFactory()` / `new CglibProxyFactory()`).

El Javadoc de la clase advierte de que un filtro de tipo lista blanca debe aceptar, además del holder y `byte[]`, las clases leídas del stream anidado: el bean y las que referencia, `java.util.HashMap`, `java.util.Map$Entry[]`, `ResultLoaderMap.LoadPair`, la implementación de `ObjectFactory`, `java.lang.Class[]`, `java.lang.Object[]` y los tipos de argumentos de constructor y parámetros mapeados. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/AbstractSerialStateHolder.java`

Los dos holders concretos declaran el mismo `serialVersionUID` que la clase base, `8940388717901644661L`; `LoadPair` usa `20130412`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistSerialStateHolder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/cglib/CglibSerialStateHolder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java`

### El proxy de deserialización

El objeto devuelto tras deserializar es otro proxy, cuyo callback hereda de `AbstractEnhancedDeserializationProxy`. Su `invoke` difiere del proxy "vivo": `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/AbstractEnhancedDeserializationProxy.java`

| Aspecto | Proxy vivo | Proxy de deserialización |
|---|---|---|
| `writeReplace` | Devuelve el bean si no quedan cargas | Devuelve **siempre** un holder nuevo, queden o no propiedades pendientes |
| Disparo | Getters, o todo con `aggressive` / métodos disparadores | Cualquier método con nombre de propiedad (`PropertyNamer.isProperty`: getter **o setter**) que no sea `finalize` |
| `aggressiveLazyLoading`, `lazyLoadTriggerMethods` | Se respetan | No se consultan |
| Setter | Descarta la carga pendiente | Carga la propiedad antes de invocar el setter |
| Carga | `lazyLoader.load(prop)` con el executor original si sigue abierto | `loadPair.load(enhanced)`, que reconstruye todo desde `configurationFactory` |

La propiedad se busca en `unloadedProperties` por su nombre en mayúsculas. Si la clave existe se extrae; durante la carga se activa el flag `reloadingProperty` para que las llamadas reentrantes a getters/setters no disparen más cargas, y al acabar se hace `ErrorContext.instance().reset()`. Si la clave existe pero su valor es `null`: `ExecutorException("An attempt has been made to read a not loaded lazy property '<prop>' of a disconnected object")`. Las subclases invocan después el método real sobre el proxy, salvo que el resultado sea un `AbstractSerialStateHolder`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/AbstractEnhancedDeserializationProxy.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java`

## Cosas a tener en cuenta

- El proxy es una subclase: el tipo resultado debe poder extenderse y, con Javassist, instanciarse con los mismos argumentos de constructor que el original. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java`
- Tras deserializar, la carga solo funciona si se configuró `configurationFactory` y el parámetro de la consulta era `Serializable`; en caso contrario falla al acceder a la propiedad, no al deserializar. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java`
- `ResultLoader.wasNull()` devuelve `resultObject == null`, y el campo `loaded` se declara pero `loadResult()` no lo modifica. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoader.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — contexto general
- [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) — dónde se crean los proxies y se registran las cargas
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — `deferLoad`, `isCached` y el executor que usa `ResultLoader`
- [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) — por qué una consulta anidada ya cacheada no se carga perezosamente
- [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) — `PropertyNamer`, `PropertyCopier`, `ObjectFactory`
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — `lazyLoadingEnabled`, `aggressiveLazyLoading`, `lazyLoadTriggerMethods`, `proxyFactory`, `configurationFactory`

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/executor/loader/ResultLoaderMap.java, ResultLoader.java, ProxyFactory.java, WriteReplaceInterface.java, AbstractSerialStateHolder.java, AbstractEnhancedDeserializationProxy.java, CglibProxyFactory.java, JavassistProxyFactory.java (mismo paquete); src/main/java/org/apache/ibatis/executor/loader/javassist/JavassistProxyFactory.java, JavassistSerialStateHolder.java; src/main/java/org/apache/ibatis/executor/loader/cglib/CglibProxyFactory.java, CglibSerialStateHolder.java; src/main/java/org/apache/ibatis/executor/ResultExtractor.java; src/main/java/org/apache/ibatis/executor/resultset/DefaultResultSetHandler.java; src/main/java/org/apache/ibatis/io/SerialFilterChecker.java; src/main/java/org/apache/ibatis/reflection/property/PropertyNamer.java; src/main/java/org/apache/ibatis/reflection/property/PropertyCopier.java; src/main/java/org/apache/ibatis/mapping/ResultMapping.java; src/main/java/org/apache/ibatis/builder/xml/XMLMapperBuilder.java; src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java; src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java; src/main/java/org/apache/ibatis/session/Configuration.java
