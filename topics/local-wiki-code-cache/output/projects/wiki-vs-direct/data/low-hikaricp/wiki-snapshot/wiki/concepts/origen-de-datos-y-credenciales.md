---
title: "Origen de datos y credenciales"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, datasource, jdbc-driver, credenciales, jndi]
aliases: [DriverDataSource, initializeDataSource, HikariCredentialsProvider, Credentials, jdbcUrl, dataSourceClassName, driverClassName]
summary: "De dónde obtiene PoolBase las conexiones físicas: un DataSource inyectado, uno instanciado por nombre de clase, un DriverDataSource construido sobre jdbcUrl o una búsqueda JNDI; y cómo se resuelven usuario y contraseña en cada conexión nueva, incluido el proveedor de credenciales."
---

# Origen de datos y credenciales

> El pool siempre trabaja contra un `javax.sql.DataSource`. Si la configuración no trae uno, `PoolBase.initializeDataSource()` lo fabrica: instanciando `dataSourceClassName`, envolviendo un `Driver` en un `DriverDataSource` a partir de `jdbcUrl`, o buscándolo por JNDI. Las credenciales se resuelven **en cada conexión nueva**, lo que permite rotarlas sin reiniciar el pool.

## `initializeDataSource()`

Orden de precedencia, en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`:

| Prioridad | Condición | Resultado |
|-----------|-----------|-----------|
| 1 | `config.getDataSource() != null` | Se usa tal cual |
| 2 | `dataSourceClassName != null` | `createInstance(dsClassName, DataSource.class)` y `PropertyElf.setTargetFromProperties(ds, dataSourceProperties)` |
| 3 | `jdbcUrl != null` | `new DriverDataSource(jdbcUrl, driverClassName, dataSourceProperties, username, password)` |
| 4 | `dataSourceJNDI != null` | `new InitialContext().lookup(dataSourceJNDI)`; un `NamingException` se convierte en `PoolInitializationException` |

Si se obtiene un datasource, se le aplica el *login timeout* y se crea el ejecutor de *network timeout* (ver [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md))). `getUnwrappedDataSource()` lo expone, y `HikariDataSource` delega en él `getLogWriter`, `setLogWriter`, `setLoginTimeout`, `getLoginTimeout`, `unwrap` e `isWrapperFor`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariDataSource.java`

Las combinaciones incoherentes se rechazan antes, en `HikariConfig.validate()` (ver [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md))).

`createInstance()` intenta cargar la clase con el *context classloader* del hilo y, si no la encuentra, con el de `UtilityElf`; cualquier fallo se envuelve en `RuntimeException("Failed to load class …")`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/UtilityElf.java`

## `DriverDataSource`

Adaptador `Driver` → `DataSource`, en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/DriverDataSource.java`.

**Construcción**

1. Copia `dataSourceProperties` a `driverProperties`.
2. Añade `user` y `password` con los valores de la configuración **solo si esas claves no existen ya** en las propiedades (`getProperty(USER, username)`): lo definido en `dataSource.user`/`dataSource.password` tiene prioridad.
3. Si hay `driverClassName`:
   - busca entre los drivers registrados en `DriverManager` uno cuya clase tenga exactamente ese nombre;
   - si no lo encuentra, registra un aviso e intenta instanciarlo directamente, cargando la clase con el *context classloader* y después con el de `DriverDataSource`; si la instanciación falla, registra un aviso y continúa.
4. Si sigue sin driver: `DriverManager.getDriver(jdbcUrl)`. Si lo tiene pero `!driver.acceptsURL(jdbcUrl)`: `RuntimeException("Driver … claims to not accept jdbcUrl, …")`. Una `SQLException` se convierte en `RuntimeException("Failed to get driver instance for jdbcUrl=…")`.

Los mensajes usan la URL con la contraseña enmascarada (`maskPasswordInJdbcUrl`, patrón `([?&;][^&#;=]*[pP]assword=)[^&#;]*` → `$1<masked>`). `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/UtilityElf.java`

**Conexiones**

- `getConnection()` → `driver.connect(jdbcUrl, driverProperties)`.
- `getConnection(username, password)` → clona las propiedades y sobrescribe `user` (y también la clave `username`, **si ya existía**) y `password` con los argumentos no nulos.
- `setLoginTimeout`/`getLoginTimeout` delegan en `DriverManager` (son globales a la JVM); `getLogWriter`, `setLogWriter` y `unwrap` lanzan `SQLFeatureNotSupportedException`; `isWrapperFor` devuelve `false`.

## Resolución de credenciales

`PoolBase.getCredentials()` se llama en cada `newConnection()` (y una vez en `initializeDataSource()`):

1. Si hay `credentialsProvider` → `credentialsProvider.getCredentials()`.
2. Si no → `config.getCredentials()` (el `AtomicReference<Credentials>` de la configuración).
3. Si la propiedad de sistema `com.zaxxer.hikari.legacy.supportUserPassDataSourceOverride` es `true`, se sustituye por `Credentials.of(config.getUsername(), config.getPassword())`. La diferencia práctica es que así se pasa por los *getters* `getUsername()`/`getPassword()`, que una subclase puede sobrescribir (interpretación; el código no documenta el motivo).

Después, `newConnection()` llama a `dataSource.getConnection()` si el usuario es `null` y a `dataSource.getConnection(username, password)` en caso contrario.

### Tipos

- `Credentials` — par inmutable `username`/`password` con fábrica `Credentials.of(u, p)` y constructor anotado con `@ConstructorParameters`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/Credentials.java`
- `HikariCredentialsProvider` — interfaz con un único método `Credentials getCredentials()`. Como se consulta en cada conexión nueva, sirve para contraseñas rotativas o tokens de corta duración. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariCredentialsProvider.java`

En `HikariConfig`, `setUsername()` y `setPassword()` actualizan el par de forma atómica con `updateAndGet`, y `setCredentials()` lo reemplaza entero; ninguno comprueba el sellado, así que funcionan en caliente. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`

### Anomalía en `setCredentialsProviderClassName`

`HikariConfig.setCredentialsProviderClassName(nombre)` instancia el proveedor correctamente, pero a continuación asigna el nombre al campo `exceptionOverrideClassName` en lugar de a `credentialsProviderClassName`. En este commit, por tanto, `getCredentialsProviderClassName()` sigue devolviendo `null` y `getExceptionOverrideClassName()` devuelve el nombre del proveedor de credenciales. El proveedor en sí queda bien configurado. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`

## See Also

- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — reglas de combinación de `dataSource`, `dataSourceClassName`, `jdbcUrl`, `driverClassName`
- [[carga-de-propiedades|Carga de propiedades (PropertyElf)]] ([Carga de propiedades (PropertyElf)](../concepts/carga-de-propiedades.md)) — cómo llegan las propiedades `dataSource.*`
- [[validacion-de-conexiones|Validación y preparación de conexiones]] ([Validación y preparación de conexiones](../concepts/validacion-de-conexiones.md)) — *login timeout* y *network timeout*
- [[creacion-y-llenado-del-pool|Creación de conexiones y llenado del pool]] ([Creación de conexiones y llenado del pool](../concepts/creacion-y-llenado-del-pool.md)) — `newConnection()`
- [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) — cambio de usuario y contraseña en ejecución
- [[integraciones-jndi-e-hibernate|Integraciones JNDI e Hibernate]] ([Integraciones JNDI e Hibernate](../concepts/integraciones-jndi-e-hibernate.md)) — otras formas de construir el datasource
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — cuándo se ejecuta la inicialización
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
