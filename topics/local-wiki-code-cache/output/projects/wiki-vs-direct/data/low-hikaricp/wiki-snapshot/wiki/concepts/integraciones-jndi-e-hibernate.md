---
title: "Integraciones JNDI e Hibernate"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, jndi, hibernate, integracion]
aliases: [HikariJNDIFactory, HikariConnectionProvider, HikariConfigurationUtil, hibernate.hikari, ObjectFactory]
summary: "Dos puntos de entrada alternativos para crear un HikariDataSource: HikariJNDIFactory (ObjectFactory para servidores de aplicaciones) y el ConnectionProvider de Hibernate incluido en el paquete hibernate, que traduce propiedades hibernate.hikari.* y está marcado como obsoleto para Hibernate 4.3.6 o posterior."
---

# Integraciones JNDI e Hibernate

> Además de construirlo a mano, un `HikariDataSource` puede nacer de dos adaptadores incluidos en el código: una fábrica JNDI para declarar el pool como recurso de un contenedor, y un `ConnectionProvider` para Hibernate. Ambos terminan generando un `Properties` que se aplica con [[carga-de-propiedades|PropertyElf]] ([PropertyElf](../concepts/carga-de-propiedades.md)).

## `HikariJNDIFactory`

Implementa `javax.naming.spi.ObjectFactory`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariJNDIFactory.java`

`getObjectInstance(obj, name, nameCtx, environment)` (sincronizado):

1. Solo atiende objetos `Reference` cuyo `getClassName()` sea exactamente `"javax.sql.DataSource"`; para cualquier otro devuelve `null`.
2. Recorre los atributos (`RefAddr`) de la referencia y copia a un `Properties` aquellos cuyo tipo empiece por `dataSource.` o sea un nombre de propiedad válido de `HikariConfig` (`PropertyElf.getPropertyNames(HikariConfig.class)`). El resto de atributos se ignora en silencio, a diferencia de la carga normal de propiedades, donde una clave desconocida es un error.
3. `createDataSource(properties, nameCtx)`:
   - Sin `dataSourceJNDI` → `new HikariDataSource(new HikariConfig(properties))`.
   - Con `dataSourceJNDI` → `lookupJndiDataSource()`: exige un contexto no nulo (si no, `RuntimeException("JNDI context does not found for dataSourceJNDI : …")`), busca el datasource en `nameCtx` y, si devuelve `null`, en un `InitialContext` nuevo. Si lo encuentra, crea el `HikariConfig`, le inyecta el datasource con `setDataSource()` y devuelve el `HikariDataSource`; si no, devuelve `null`.

Este segundo camino sirve para poner HikariCP delante de un datasource ya definido en el contenedor.

`HikariConfig` y `PoolBase` también saben resolver JNDI por su cuenta: `dataSourceJNDI` se busca en `initializeDataSource()`, y `metricRegistry`/`healthCheckRegistry` aceptan un `String` que se trata como nombre JNDI. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolBase.java`, `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`

## Paquete `hibernate`

### `HikariConfigurationUtil`

`loadConfiguration(Map props)` construye un `HikariConfig` a partir de las propiedades de Hibernate. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/hibernate/HikariConfigurationUtil.java`

Primero copia seis ajustes estándar de Hibernate, si están presentes:

| `AvailableSettings` | Propiedad de HikariCP |
|---------------------|-----------------------|
| `ISOLATION` | `transactionIsolation` |
| `AUTOCOMMIT` | `autoCommit` |
| `DRIVER` | `driverClassName` |
| `URL` | `jdbcUrl` |
| `USER` | `username` |
| `PASS` | `password` |

Después copia toda clave que empiece por `hibernate.hikari.` (`CONFIG_PREFIX`), quitándole el prefijo; estas pueden sobrescribir las anteriores. Como `hibernate.hikari.dataSource.x` se queda en `dataSource.x`, las propiedades del driver funcionan igual que en un fichero normal (`CONFIG_PREFIX_DATASOURCE = "hibernate.hikari.dataSource."` está declarada pero no se usa en la lógica). Los valores se convierten con un *cast* a `String`.

### `HikariConnectionProvider`

Implementa `ConnectionProvider`, `Configurable` y `Stoppable` de Hibernate. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/hibernate/HikariConnectionProvider.java`

| Método | Comportamiento |
|--------|----------------|
| Constructor | Si `Version.getVersionString().substring(0, 5).compareTo("4.3.6") >= 1`, registra un aviso: la clase está obsoleta para Hibernate 4.3.6 y posteriores, y se debe usar `org.hibernate.hikaricp.internal.HikariCPConnectionProvider` |
| `configure(Map)` | `loadConfiguration(props)` y `new HikariDataSource(hcfg)`; cualquier excepción se envuelve en `HibernateException` |
| `getConnection()` | `hds.getConnection()`, o `null` si no está configurado |
| `closeConnection(conn)` | `conn.close()` (devuelve la conexión al pool) |
| `supportsAggressiveRelease()` | `false` |
| `isUnwrappableAs` / `unwrap` | Acepta `ConnectionProvider`, `HikariConnectionProvider` y, en `unwrap`, `DataSource` (devuelve el `HikariDataSource`); otro tipo → `UnknownUnwrapTypeException` |
| `stop()` | `hds.close()` |

La comprobación de versión compara cadenas, no números de versión.

Hibernate es una dependencia opcional del módulo (`requires static org.hibernate.orm.core`). `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/module-info.java`

## See Also

- [[carga-de-propiedades|Carga de propiedades (PropertyElf)]] ([Carga de propiedades (PropertyElf)](../concepts/carga-de-propiedades.md)) — cómo se aplican las propiedades resultantes
- [[origen-de-datos-y-credenciales|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) — `dataSourceJNDI` y datasource inyectado
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — lo que ocurre al construir el `HikariDataSource`
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — propiedades admitidas
- [[hikaricp-mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/hikaricp-mapa-de-paquetes-y-clases.md)) — ubicación de las clases
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
