---
title: "Recursos, classloaders y VFS"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, io, classloader, vfs, recursos]
aliases: [Resources, ClassLoaderWrapper, ResolverUtil, VFS, DefaultVFS, JBoss6VFS, ExternalResources, SerialFilterChecker, paquete io]
confidence: medium-high
volatility: warm
summary: "El paquete org.apache.ibatis.io localiza recursos y clases: Resources y ClassLoaderWrapper prueban cinco classloaders en orden fijo; VFS (con JBoss6VFS y DefaultVFS) lista el contenido de paquetes en directorios y JARs; ResolverUtil usa VFS para escanear clases que cumplen un criterio. Incluye además SerialFilterChecker (aviso JEP-290) y el obsoleto ExternalResources."
---

# Recursos, classloaders y VFS

> `org.apache.ibatis.io` es la capa con la que MyBatis accede al classpath: abrir un fichero de configuración o un mapper XML, cargar una clase por nombre y enumerar las clases de un paquete para registrar alias, type handlers o mappers. Todo el acceso pasa por una lista ordenada de classloaders y, para el escaneo de paquetes, por una abstracción de sistema de ficheros virtual (`VFS`) que se adapta al servidor de aplicaciones.

## Contenido del paquete

| Clase | Papel | Cita |
|---|---|---|
| `Resources` | Fachada estática para obtener recursos (URL, stream, reader, properties, file) y cargar clases | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/Resources.java` |
| `ClassLoaderWrapper` | Trata varios classloaders como uno, probándolos en orden | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ClassLoaderWrapper.java` |
| `VFS` | Clase abstracta + singleton: lista recursivamente los recursos bajo una ruta | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/VFS.java` |
| `DefaultVFS` | Implementación genérica (JARs, directorios, contenedores de servlets) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/DefaultVFS.java` |
| `JBoss6VFS` | Implementación sobre la API VFS de JBoss 6, accedida por reflexión | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/JBoss6VFS.java` |
| `ResolverUtil<T>` | Escanea paquetes y acumula las clases que pasan un `Test` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ResolverUtil.java` |
| `SerialFilterChecker` | Avisa una vez si no hay filtro de deserialización JEP-290 | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/SerialFilterChecker.java` |
| `ExternalResources` | `@Deprecated`: copia de ficheros y lectura de una propiedad de plantilla | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ExternalResources.java` |

## ClassLoaderWrapper: orden de classloaders

`getClassLoaders(classLoader)` construye siempre un array de cinco posiciones, en este orden: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ClassLoaderWrapper.java`

| # | Classloader | Origen |
|---|---|---|
| 1 | el pasado como argumento | parámetro `loader` de los métodos de `Resources` (o `null`) |
| 2 | `defaultClassLoader` | campo, fijado con `Resources.setDefaultClassLoader(...)`; `null` por defecto |
| 3 | `Thread.currentThread().getContextClassLoader()` | hilo actual |
| 4 | `getClass().getClassLoader()` | el que cargó `ClassLoaderWrapper` (es decir, MyBatis) |
| 5 | `systemClassLoader` | `ClassLoader.getSystemClassLoader()`, capturado en el constructor |

Las entradas `null` se saltan. Si `ClassLoader.getSystemClassLoader()` lanza `SecurityException` en el constructor, se ignora y la quinta posición queda `null` (el comentario cita Google App Engine). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ClassLoaderWrapper.java`

Comportamiento de las tres búsquedas (se devuelve el primer acierto): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ClassLoaderWrapper.java`

| Operación | Por cada classloader | Si ninguno lo encuentra |
|---|---|---|
| `getResourceAsStream(resource, ...)` | `cl.getResourceAsStream(resource)`; si es `null`, reintenta con `"/" + resource` | devuelve `null` |
| `getResourceAsURL(resource, ...)` | `cl.getResource(resource)`; si es `null`, reintenta con `"/" + resource` | devuelve `null` |
| `classForName(name, ...)` | `Class.forName(name, true, cl)` (con inicialización); `ClassNotFoundException` se ignora y se pasa al siguiente | lanza `ClassNotFoundException("Cannot find class: " + name)` |

El reintento con barra inicial se hace **dentro del mismo classloader** antes de pasar al siguiente. Los campos `defaultClassLoader` y `systemClassLoader` y el constructor son *package-private*; fuera del paquete la clase se usa a través de `Resources`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ClassLoaderWrapper.java`

## Resources

Clase de utilidades con constructor privado y dos piezas de estado estático: un único `ClassLoaderWrapper` y un `Charset` (inicialmente `null`, que significa "usar el charset por defecto del sistema"). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/Resources.java`

| Método | Comportamiento |
|---|---|
| `getDefaultClassLoader()` / `setDefaultClassLoader(cl)` | Leen/escriben `classLoaderWrapper.defaultClassLoader` (puede ser `null`) |
| `getResourceURL([loader,] resource)` | URL del recurso; si no existe: `IOException("Could not find resource " + resource)` |
| `getResourceAsStream([loader,] resource)` | `InputStream`; si no existe: `IOException("Could not find resource " + resource)` |
| `getResourceAsProperties([loader,] resource)` | Carga un `Properties` con `props.load(in)` y cierra el stream |
| `getResourceAsReader([loader,] resource)` | `InputStreamReader` sobre el stream; usa `charset` si no es `null` |
| `getResourceAsFile([loader,] resource)` | `Path.of(getResourceURL(...).toURI()).toFile()`; declara `IOException` y `URISyntaxException` |
| `getUrlAsStream(urlString)` | `URI.create(urlString).toURL().openConnection().getInputStream()` |
| `getUrlAsReader(urlString)` | `InputStreamReader` sobre lo anterior, con `charset` si no es `null` |
| `getUrlAsProperties(urlString)` | `Properties` cargado desde la URL |
| `classForName(className)` | Delega en `classLoaderWrapper.classForName` (orden de la tabla anterior, sin classloader explícito) |
| `getCharset()` / `setCharset(charset)` | Charset global para los métodos `...AsReader` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/Resources.java`

Notas: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/Resources.java`

- Las variantes sin `loader` pasan `null` como primer classloader, por lo que la búsqueda empieza en `defaultClassLoader`.
- A diferencia de `ClassLoaderWrapper`, que devuelve `null`, `Resources` convierte "no encontrado" en `IOException`.
- El charset es estático y global al proceso: afecta a todos los `getResourceAsReader`/`getUrlAsReader` posteriores. Los métodos `...AsProperties` y `...AsStream` no lo usan.
- `getUrlAs*` no pasa por los classloaders: abre directamente la URL indicada.

`Resources` es lo que usan `XMLConfigBuilder` y `XMLMapperEntityResolver` para abrir recursos del classpath (`getResourceAsStream`, `getResourceAsProperties`) y URLs (`getUrlAsStream`, `getUrlAsProperties`), y `MapperAnnotationBuilder` para buscar el XML asociado a una interfaz `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLMapperEntityResolver.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`; ver [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) y [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)).

## VFS: sistema de ficheros virtual

`VFS` ofrece una API mínima para listar recursos dentro de un servidor de aplicaciones. Sus subclases implementan dos métodos abstractos: `isValid()` (¿sirve esta implementación en el entorno actual?) y `list(URL url, String forPath)` (lista recursiva de rutas de recurso bajo una URL). El método público `list(String path)` obtiene todas las URLs de `path` con `Thread.currentThread().getContextClassLoader().getResources(path)` y concatena el resultado de `list(url, path)` para cada una. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/VFS.java`

### Selección de la implementación

La instancia es un singleton de inicialización perezosa (clase interna `VFSHolder`, cuyo campo estático `INSTANCE` se calcula con `createVFS()` la primera vez que se llama a `VFS.getInstance()`): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/VFS.java`

1. Lista de candidatas: primero las de usuario (`USER_IMPLEMENTATIONS`, en el orden en que se añadieron con `VFS.addImplClass(clazz)`; un `null` se ignora), después las integradas `IMPLEMENTATIONS = { JBoss6VFS.class, DefaultVFS.class }`, en ese orden.
2. Se instancia cada candidata con su constructor sin argumentos hasta dar con una cuyo `isValid()` sea `true`. Si una no es válida se registra en debug `VFS implementation <clase> is not valid in this environment.` y se pasa a la siguiente.
3. Si la instanciación falla (`InstantiationException`, `IllegalAccessException`, `NoSuchMethodException`, `InvocationTargetException`) se registra `Failed to instantiate <clase>` como error y `createVFS()` **devuelve `null`** inmediatamente, sin probar las candidatas restantes.
4. Al elegir, registra en debug `Using VFS adapter <clase>`.

Consecuencias: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/VFS.java`

- `VFS.getInstance()` puede devolver `null` (el Javadoc lo dice expresamente), y ese `null` queda fijado para toda la vida de la clase.
- Como `DefaultVFS.isValid()` devuelve siempre `true` y es la última de la lista, el bucle siempre termina en ella si las anteriores no son válidas.
- `addImplClass` solo tiene efecto si se llama **antes** de la primera llamada a `getInstance()`: la lista de usuario se copia una sola vez, al inicializarse `VFSHolder`.

`Configuration` llama a `VFS.addImplClass(this.vfsImpl)` cuando se le fija una implementación de VFS (ajuste `vfsImpl`; ver [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md))). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

### Utilidades protegidas para subclases

| Método | Comportamiento |
|---|---|
| `getClass(className)` | Carga con el classloader de contexto del hilo; si no existe devuelve `null` (debug `Class not found: ...`) |
| `getMethod(clazz, methodName, parameterTypes...)` | `clazz.getMethod(...)`; devuelve `null` si `clazz` es `null`, o si hay `SecurityException`/`NoSuchMethodException` (ambas registradas como error) |
| `invoke(method, object, parameters...)` | Invocación reflexiva: `IllegalArgumentException`/`IllegalAccessException` → `RuntimeException`; `InvocationTargetException` cuya causa es `IOException` → relanza esa `IOException`; cualquier otra causa → `RuntimeException` |
| `getResources(path)` | `Collections.list(contextClassLoader.getResources(path))` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/VFS.java`

`VFS` usa siempre el classloader de contexto del hilo, no la lista de cinco de `ClassLoaderWrapper`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/VFS.java`

## DefaultVFS

`isValid()` devuelve siempre `true`. `list(url, path)` sigue este algoritmo: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/DefaultVFS.java`

1. **¿La URL está dentro de un JAR?** `findJarForResource(url)`. Si devuelve una URL de JAR, se abre y se listan sus entradas con `listResources(new JarInputStream(is), path)`; fin.
2. Si no, se obtienen los **hijos inmediatos** por una de tres vías:
   - **La propia URL es un JAR** (`isJar(url)`; el comentario indica que algunas versiones de JBoss VFS devuelven un stream JAR aunque el recurso no lo sea): se recorren sus entradas y se añade cada `entry.getName()`. Antes se valida cada entrada: se resuelve el nombre contra `Path.of(path)` y, si la ruta canónica resultante no empieza por la ruta canónica de ese directorio, se lanza `IOException("Bad zip entry: " + entry.getName())` (protección contra entradas con `..`).
   - **Listado "tipo texto"**: algunos contenedores de servlets permiten leer un directorio como un fichero de texto con un hijo por línea. Se lee línea a línea y, por cada una, se comprueba `getResources(path + "/" + line)`; si alguna línea no existe como recurso, se descartan todas y se deja de leer (se asume que no era un directorio). Una `IllegalArgumentException` o `FileSystemException` durante la lectura también vacía la lista.
   - **`FileNotFoundException` al abrir**: si el protocolo de la URL no es `file`, se relanza; si lo es, y `url.getFile()` es un directorio, los hijos son `file.list()`.
3. Para cada hijo: se añade `path + "/" + child` al resultado y se llama recursivamente a `list(childUrl, resourcePath)` con `childUrl` = URL externa del padre (asegurando `/` final) + nombre del hijo.
4. En `finally` se cierra el stream abierto, ignorando cualquier excepción.

Métodos auxiliares (todos `protected`): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/DefaultVFS.java`

| Método | Comportamiento |
|---|---|
| `isJar(url)` | Lee los primeros 4 bytes y los compara con `JAR_MAGIC = { 'P', 'K', 3, 4 }`; cualquier excepción al leer significa "no es JAR" |
| `findJarForResource(url)` | (a) Mientras la parte *file* de la URL sea a su vez una URL válida, la desenvuelve (`URI.create(url.getFile()).toURL()`); el bucle acaba con la primera `IllegalArgumentException`/`MalformedURLException`. (b) Busca la **última** aparición de `.jar` y corta ahí (`index + 4`); si no hay, devuelve `null`. (c) Si esa URL pasa `isJar`, la devuelve. (d) "WebLogic fix": toma la parte *file* como ruta de fichero local; si no existe prueba con el nombre codificado con `URLEncoder.encode(..., UTF_8)`; si el fichero existe y pasa `isJar`, devuelve su URL. (e) En otro caso `null`; una `MalformedURLException` se registra como aviso `Invalid JAR URL: ...` |
| `listResources(jar, path)` | Normaliza `path` para que empiece y termine por `/`; recorre las entradas que no son directorio, antepone `/` al nombre si falta y, si el nombre empieza por `path`, lo añade **sin** la barra inicial |
| `getPackagePath(packageName)` | `null` si el paquete es `null`; si no, `packageName.replace('.', '/')` |

## JBoss6VFS

Adapta la API `org.jboss.vfs` sin depender de ella en compilación. Un bloque `static` llama a `initialize()`, que bajo un `ReentrantLock` y solo si `valid == null`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/JBoss6VFS.java`

1. Pone `valid = Boolean.TRUE` ("assume valid").
2. Busca las clases `org.jboss.vfs.VFS` y `org.jboss.vfs.VirtualFile`.
3. Busca los métodos `VFS.getChild(URL)`, `VirtualFile.getChildrenRecursively()` y `VirtualFile.getPathNameRelativeTo(VirtualFile)`.
4. Verifica los tipos de retorno: `getChild` → `VirtualFile`, `getChildrenRecursively` → `List`, `getPathNameRelativeTo` → `String`.

Cada búsqueda pasa por `checkNotNull`: si el resultado es `null`, `setInvalid()` cambia `valid` a `FALSE` (y registra en debug `JBoss 6 VFS API is not available in this environment.` la primera vez). `checkReturnType` hace lo mismo si el tipo de retorno no es asignable al esperado; con método `null` no hace nada. La inicialización no se interrumpe en el primer fallo: sigue ejecutando el resto de comprobaciones. `isValid()` devuelve ese flag estático. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/JBoss6VFS.java`

Fuera de JBoss, cuando la clase `org.jboss.vfs.VFS` no existe, las búsquedas de métodos reciben `clazz == null` y `VFS.getMethod` devuelve `null` sin registrar nada; los errores `Method not found ...` solo aparecen si la clase existe pero le falta el método. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/VFS.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/JBoss6VFS.java`

`list(url, path)`: obtiene el directorio con `VFS.getChild(url)`; si es `null` devuelve `List.of()`. Si no, asegura que `path` termine en `/` y, por cada hijo de `getChildrenRecursively()`, añade `path + hijo.getPathNameRelativeTo(directorio)`. La recursión la hace JBoss, no esta clase. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/JBoss6VFS.java`

Dos clases internas estáticas, `JBoss6VFS.VirtualFile` y `JBoss6VFS.VFS`, imitan un subconjunto mínimo de las homónimas de JBoss y guardan los `Class`/`Method` reflexivos en campos estáticos. La clase interna `VFS` oculta el nombre de la clase base `org.apache.ibatis.io.VFS` dentro de `JBoss6VFS`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/JBoss6VFS.java`

Detalle curioso: el mensaje de error de `checkReturnType` se construye con `method.getClass().getName()`, que es el nombre de la clase `java.lang.reflect.Method` y no el de la clase que declara el método. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/JBoss6VFS.java`

## ResolverUtil: escaneo de paquetes

`ResolverUtil<T>` localiza clases de un paquete **y de todos sus subpaquetes** que cumplen una condición, y las acumula en un `HashSet` accesible con `getClasses()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ResolverUtil.java`

| Elemento | Descripción |
|---|---|
| `ResolverUtil.Test` | Interfaz con `boolean matches(Class<?> type)` |
| `ResolverUtil.IsA(parentType)` | `type != null && parent.isAssignableFrom(type)`; acepta también al propio tipo padre |
| `ResolverUtil.AnnotatedWith(annotation)` | `type != null && type.isAnnotationPresent(annotation)` |
| `find(test, packageName)` | Escaneo genérico de un paquete |
| `findImplementations(parent, packageNames...)` | `find(new IsA(parent), pkg)` por cada paquete; si `packageNames` es `null` no hace nada |
| `findAnnotated(annotation, packageNames...)` | `find(new AnnotatedWith(annotation), pkg)` por cada paquete; si `packageNames` es `null` no hace nada |
| `getClassLoader()` / `setClassLoader(cl)` | Classloader para cargar las candidatas; si no se fija, el de contexto del hilo |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ResolverUtil.java`

Algoritmo de `find`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ResolverUtil.java`

1. Convierte el paquete en ruta (`getPackagePath`: `.` → `/`; `null` se queda en `null`).
2. `VFS.getInstance().list(path)` devuelve todas las rutas de recurso bajo el paquete.
3. Para cada ruta que termina en `.class`, `addIfMatching(test, child)`: el nombre de clase es la ruta hasta el **primer** `.` con `/` sustituido por `.`; se carga con `getClassLoader().loadClass(...)` (sin inicializar la clase) y, si `test.matches(type)`, se añade al conjunto.

Tratamiento de errores: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ResolverUtil.java`

- Una `IOException` al listar se registra como error `Could not read package: <paquete>` y `find` devuelve normalmente (sin resultados de ese paquete).
- Cualquier `Throwable` al cargar o comprobar una clase (incluidos `NoClassDefFoundError` y similares) se registra como aviso `Could not examine class '<ruta>' due to a <excepción> with message: <mensaje>` y se continúa con la siguiente.
- No hay comprobación de `null` sobre `VFS.getInstance()`: si la creación del VFS falló, `find` lanza `NullPointerException`.
- Los resultados son acumulativos entre llamadas a `find` sobre la misma instancia.

Usos dentro de MyBatis (todos con `new ResolverUtil.IsA(...)`): registro de mappers por paquete, de alias de tipos y de type handlers. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeAliasRegistry.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/type/TypeHandlerRegistry.java`

## SerialFilterChecker

Clase final con constructor privado y un único método `check()`. En su inicialización estática determina si hay un filtro de deserialización JEP-290 configurado: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/SerialFilterChecker.java`

1. Intenta, por reflexión, `java.io.ObjectInputFilter$Config.getSerialFilter()`.
2. Si eso lanza `ReflectiveOperationException` (el comentario dice "Java 1.8"), usa `System.getProperty("jdk.serialFilter", Security.getProperty("jdk.serialFilter"))`.
3. `SERIAL_FILTER_MISSING = (serialFilter == null)`.

`check()` escribe un aviso **solo la primera vez** que se invoca y solo si falta el filtro: `As you are using functionality that deserializes object streams, it is recommended to define the JEP-290 serial filter.` seguido de un enlace a la documentación de Oracle. El flag `firstInvocation` es un `static boolean` sin sincronización. Un comentario del código pide expresamente no reportar como vulnerabilidad la ausencia de un filtro de lista negra integrado. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/SerialFilterChecker.java`

Lo invocan los dos puntos de MyBatis que deserializan objetos: `SerializedCache` (ver [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md))) y `AbstractSerialStateHolder` (ver [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md))). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/SerializedCache.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/AbstractSerialStateHolder.java`

## ExternalResources (obsoleto)

Clase `@Deprecated` con constructor privado y dos métodos estáticos; ningún otro fichero de `src/main` la referencia. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/io/ExternalResources.java`

- `copyExternalResource(sourceFile, destFile)`: crea el destino si no existe (`createNewFile()`) y copia con `source.transferTo(destination)`.
- `getConfiguredTemplate(templatePath, templateProperty)`: carga un `Properties` desde `templatePath` y devuelve la propiedad pedida. El valor inicial del resultado es `""`: si falla la carga con una excepción distinta de `FileNotFoundException` se registra un error con mensaje vacío y se devuelve `""`; si la carga funciona pero la propiedad no existe se devuelve `null`. El `catch` que relanza es específicamente el de `java.io.FileNotFoundException`; el fichero se abre con `Files.newInputStream(Path.of(templatePath))` y cualquier otra excepción de esa apertura cae en el `catch (Exception)` genérico (log + `""`).

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión de conjunto; `io` es una capa de soporte transversal
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — principal consumidor de `Resources` (atributos `resource`/`url`) y del escaneo por paquete
- [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) — `MapperRegistry` usa `ResolverUtil` para registrar mappers por paquete
- [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) — `TypeAliasRegistry` y `TypeHandlerRegistry` escanean paquetes con `ResolverUtil`
- [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) — usa `Resources` para cargar el XML asociado a una interfaz
- [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) — `SerializedCache` invoca `SerialFilterChecker.check()`
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — ajuste `vfsImpl`
- [[utilidades-jdbc|Utilidades JDBC (SQL, ScriptRunner, SqlRunner)]] ([Utilidades JDBC (SQL, ScriptRunner, SqlRunner)](../concepts/utilidades-jdbc.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: `src/main/java/org/apache/ibatis/io/` (Resources, ClassLoaderWrapper, VFS, DefaultVFS, JBoss6VFS, ResolverUtil, SerialFilterChecker, ExternalResources); referencias de uso en `session/Configuration.java`, `binding/MapperRegistry.java`, `type/TypeAliasRegistry.java`, `type/TypeHandlerRegistry.java`, `cache/decorators/SerializedCache.java`, `executor/loader/AbstractSerialStateHolder.java`
