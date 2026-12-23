# Wiki Articles

> Artículos compilados a partir del código de HikariCP (baseline `a5026701f07b`, actualizado hasta `1aeefcfa390f`).

Last updated: 2026-12-22

## Topics

See [topics/_index.md](topics/_index.md)

| File | Summary | Tags | Updated |
|------|---------|------|---------|
| [Arquitectura de HikariCP](topics/hikaricp-arquitectura.md) | Visión general del pool de conexiones HikariCP: las capas (HikariDataSource, HikariPool/PoolBase, ConcurrentBag, proxies JDBC), los hilos que mantiene y el recorrido completo de una conexión desde getConnection() hasta close(). | hikaricp, arquitectura, connection-pool, jdbc | 2026-12-22 |

## Concepts

See [concepts/_index.md](concepts/_index.md)

| File | Summary | Tags | Updated |
|------|---------|------|---------|
| [Adquisición de conexiones](concepts/adquisicion-de-conexiones.md) | Qué ocurre dentro de HikariPool.getConnection(): bloqueo de suspensión, préstamo del ConcurrentBag, descarte de entradas expulsadas o muertas, ventana de 500 ms sin validación y la SQLTransientConnectionException al agotar connectionTimeout. | hikaricp, getconnection, connection-timeout, connection-pool | 2026-12-22 |
| [Apagado del pool](concepts/apagado-del-pool.md) | Secuencia de HikariPool.shutdown(): cambio de estado, cancelación del HouseKeeper, expulsión suave, parada de los ejecutores y aborto de las conexiones en uso con Connection.abort() durante un máximo de 10 segundos. | hikaricp, shutdown, apagado, connection-pool | 2026-12-22 |
| [Arranque del pool y fail-fast](concepts/arranque-y-fail-fast.md) | Las dos formas de arrancar un HikariDataSource (inmediata con HikariConfig o perezosa en el primer getConnection), la secuencia del constructor de HikariPool, la comprobación fail-fast gobernada por initializationFailTimeout y el sellado de la configuración. | hikaricp, arranque, fail-fast, inicializacion, sealed-config | 2026-12-22 |
| [Carga de propiedades (PropertyElf)](concepts/carga-de-propiedades.md) | Cómo se convierte un Properties o un fichero .properties en llamadas a setters: búsqueda del setter por nombre, conversión de tipos (incluidas duraciones como 30s o 5m para los long), el prefijo dataSource. y las tres vías de entrada a HikariConfig. | hikaricp, configuracion, properties, reflection | 2026-12-22 |
| [ClockSource](concepts/clocksource.md) | Abstracción de tiempo interna de HikariCP: métodos estáticos (currentTime, elapsedMillis, plusMillis…) sobre una implementación elegida al cargar la clase: System.currentTimeMillis() en Mac OS X y System.nanoTime() en el resto. Las marcas de tiempo son opacas y solo comparables entre sí. | hikaricp, clocksource, tiempo, nanotime | 2026-12-22 |
| [ConcurrentBag](concepts/concurrentbag.md) | Contenedor concurrente sin bloqueos donde HikariPool guarda sus PoolEntry. Combina una lista por hilo, una lista compartida copy-on-write y una SynchronousQueue de traspaso directo; el estado de cada entrada se cambia con compare-and-set. | hikaricp, concurrentbag, concurrencia, lock-free | 2026-12-22 |
| [Creación de conexiones y llenado del pool](concepts/creacion-y-llenado-del-pool.md) | Cómo crece el pool: fillPool() y addBagItem() encolan PoolEntryCreator en un ejecutor de un solo hilo; cada creador reintenta con backoff exponencial de 10 ms a 5 s, y cada conexión nueva recibe sus tareas de maxLifetime (con varianza aleatoria) y keepalive. | hikaricp, connection-pool, pool-sizing, backoff | 2026-12-22 |
| [Detección de fugas](concepts/deteccion-de-fugas.md) | Con leakDetectionThreshold > 0, cada préstamo programa un ProxyLeakTask que, si la conexión no se devuelve a tiempo, registra un aviso con la traza de pila del punto donde se pidió. Es solo diagnóstico: no cierra ni recupera la conexión. | hikaricp, leak-detection, connection-leak, diagnostico | 2026-12-22 |
| [Evaluación de excepciones SQL](concepts/evaluacion-de-excepciones-sql.md) | Cómo decide ProxyConnection.checkException() si una SQLException significa que la conexión está rota: SQLState de clase 08, una lista fija de estados y códigos de error, y el punto de extensión SQLExceptionOverride con sus tres veredictos. | hikaricp, sqlexception, sqlstate, eviction, jdbc | 2026-12-22 |
| [FastList](concepts/fastlist.md) | Implementación mínima de List sobre un array, sin comprobación de rangos, con borrado por identidad que busca desde el final. HikariCP la usa para las sentencias abiertas de cada conexión y para la caché por hilo del ConcurrentBag. | hikaricp, fastlist, estructuras-de-datos, rendimiento | 2026-12-22 |
| [Generación de proxies con Javassist](concepts/generacion-de-proxies-javassist.md) | JavassistProxyFactory es un programa de build que genera las clases HikariProxy* (una por interfaz JDBC) con métodos delegados envueltos en try/catch, y reescribe los cuerpos de ProxyFactory para que las instancien. En ejecución no se usa reflexión ni proxies dinámicos. | hikaricp, javassist, bytecode-generation, build, proxy | 2026-12-22 |
| [HouseKeeper y retirada de conexiones](concepts/housekeeper-y-retirada-de-conexiones.md) | Cómo decrece el pool: la tarea periódica HouseKeeper (cada 20 s) retira conexiones ociosas y detecta saltos de reloj; MaxLifetimeTask y KeepaliveTask actúan por conexión; todas se apoyan en la expulsión suave (marcar y cerrar cuando la conexión esté libre). | hikaricp, housekeeper, idle-timeout, max-lifetime, keepalive, eviction | 2026-12-22 |
| [Integraciones JNDI e Hibernate](concepts/integraciones-jndi-e-hibernate.md) | Dos puntos de entrada alternativos para crear un HikariDataSource: HikariJNDIFactory (ObjectFactory para servidores de aplicaciones) y el ConnectionProvider de Hibernate incluido en el paquete hibernate, que traduce propiedades hibernate.hikari.* y está marcado como obsoleto para Hibernate 4.3.6 o posterior. | hikaricp, jndi, hibernate, integracion | 2026-12-22 |
| [JMX y cambios en caliente](concepts/jmx-y-cambios-en-caliente.md) | Los dos MXBeans de HikariCP: HikariConfigMXBean (once valores modificables con el pool en marcha) y HikariPoolMXBean (contadores y operaciones). Explica los ObjectName, cuándo surte efecto cada cambio y qué setters no pasan por la validación. | hikaricp, jmx, mbeans, runtime-configuration | 2026-12-22 |
| [Métricas y health checks](concepts/metricas-y-health-checks.md) | El SPI de métricas (MetricsTrackerFactory → IMetricsTracker + PoolStats), cuándo se registra cada evento, y los nombres exactos de las métricas en las cuatro implementaciones incluidas: Dropwizard/Codahale, Dropwizard 5, Micrometer y Prometheus (summary e histogram), más los dos health checks de Dropwizard. | hikaricp, metricas, micrometer, prometheus, dropwizard, health-check | 2026-12-22 |
| [Origen de datos y credenciales](concepts/origen-de-datos-y-credenciales.md) | De dónde obtiene PoolBase las conexiones físicas: un DataSource inyectado, uno instanciado por nombre de clase, un DriverDataSource construido sobre jdbcUrl o una búsqueda JNDI; y cómo se resuelven usuario y contraseña en cada conexión nueva, incluido el proveedor de credenciales. | hikaricp, datasource, jdbc-driver, credenciales, jndi | 2026-12-22 |
| [Proxies JDBC y restauración de estado](concepts/proxies-jdbc.md) | Las clases Proxy* que envuelven Connection, Statement, ResultSet y DatabaseMetaData: seguimiento de estado modificado con dirty bits, seguimiento de sentencias abiertas, estado de commit sucio con rollback automático, y la secuencia exacta de ProxyConnection.close(). | hikaricp, jdbc, proxy, connection-state, statement-tracking | 2026-12-22 |
| [Suspensión del pool](concepts/suspension-del-pool.md) | Con allowPoolSuspension activado, suspendPool() acapara los 10 000 permisos de un semáforo justo y bloquea todas las llamadas nuevas a getConnection() hasta resumePool(). Sin la opción se usa un bloqueo vacío sin coste. | hikaricp, suspend-resume, semaphore, jmx | 2026-12-22 |
| [Validación y preparación de conexiones](concepts/validacion-de-conexiones.md) | Qué hace PoolBase con cada conexión física: la prepara al crearla (readOnly, autoCommit, aislamiento, catalog, schema, connectionInitSql), detecta una vez las capacidades del driver y la valida con Connection.isValid() o connectionTestQuery bajo validationTimeout. | hikaricp, validacion, network-timeout, jdbc, connection-setup | 2026-12-22 |

## References

See [references/_index.md](references/_index.md)

| File | Summary | Tags | Updated |
|------|---------|------|---------|
| [Configuración de HikariCP](references/hikaricp-configuracion.md) | Referencia de todos los parámetros de HikariConfig con su tipo, valor por defecto y validación en el setter; las reglas de validate() y validateNumerics() con sus umbrales exactos; y las propiedades de sistema que ajustan el comportamiento interno. | hikaricp, configuracion, parametros, valores-por-defecto, propiedades-de-sistema | 2026-12-22 |
| [Mapa de paquetes y clases](references/hikaricp-mapa-de-paquetes-y-clases.md) | Índice de las 49 unidades de código de producción de HikariCP (src/main), agrupadas por paquete, con una línea de propósito, la ruta citable y el artículo del wiki que explica cada una. | hikaricp, paquetes, clases, mapa-de-codigo | 2026-12-22 |
| [Historial de cambios del código](references/hikaricp-historial-de-cambios.md) | Registro de los manifiestos delta compilados: rango de commits, ficheros afectados y una línea por cada cambio de comportamiento relevante, con los artículos del wiki que se revisaron. | hikaricp, historial, cambios, delta | 2026-12-22 |

## Theses

See [theses/_index.md](theses/_index.md)
