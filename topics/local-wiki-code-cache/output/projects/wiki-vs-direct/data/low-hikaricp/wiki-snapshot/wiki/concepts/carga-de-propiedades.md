---
title: "Carga de propiedades (PropertyElf)"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, configuracion, properties, reflection]
aliases: [PropertyElf, setTargetFromProperties, hikaricp.configurationFile, dataSource properties, fichero de propiedades]
summary: "Cómo se convierte un Properties o un fichero .properties en llamadas a setters: búsqueda del setter por nombre, conversión de tipos (incluidas duraciones como 30s o 5m para los long), el prefijo dataSource. y las tres vías de entrada a HikariConfig."
---

# Carga de propiedades (PropertyElf)

> `PropertyElf` aplica un `java.util.Properties` sobre un objeto invocando sus *setters* por reflexión. Se usa en dos sitios: para poblar un `HikariConfig` y para poblar el `DataSource` del driver con `dataSourceProperties`. Una propiedad desconocida es un error, no se ignora. Implementación en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/PropertyElf.java`.

## Vías de entrada a `HikariConfig`

En `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`:

| Vía | Comportamiento |
|-----|----------------|
| `new HikariConfig()` | Aplica los valores por defecto y, si existe la propiedad de sistema `hikaricp.configurationFile`, carga ese fichero |
| `new HikariConfig(Properties)` | Lo anterior y después `PropertyElf.setTargetFromProperties(this, properties)` |
| `new HikariConfig(String propertyFileName)` | Lo anterior y después carga el fichero indicado |

`loadProperties()` busca el fichero, por este orden: como ruta del sistema de ficheros (`File.isFile()`), como recurso con `getClass().getResourceAsStream()` y como recurso del *classloader*. Si no lo encuentra lanza `IllegalArgumentException("Cannot find property file: …")`; un error de lectura se convierte en `RuntimeException("Failed to read property file")`.

## `setTargetFromProperties(target, properties)`

No hace nada si alguno de los argumentos es `null`. Para cada entrada:

- Si el destino es un `HikariConfig` y la clave empieza por `dataSource.`, se llama a `addDataSourceProperty(clave sin prefijo, valor)`: la propiedad se guarda para el driver, no se interpreta.
- En otro caso, `setProperty(target, clave, valor, métodos)`.

### Búsqueda del *setter*

1. `"set" + Clave` con la primera letra en mayúscula (usando `Locale.ENGLISH`, para evitar el problema del locale turco con la `i`), con exactamente un parámetro.
2. Si no existe, `"set" + CLAVE` toda en mayúsculas (permite claves como `url` → `setURL`).
3. Si tampoco existe: error en el log y `RuntimeException("Property <clave> does not exist on target <clase>")`.

### Conversión según el tipo del parámetro

| Tipo del parámetro | Conversión |
|--------------------|------------|
| `int` | `Integer.parseInt` |
| `long` | Duración si casa con `^\d+(ms\|s\|m\|h\|d)$` (convertida a milisegundos); si no, `Long.parseLong` |
| `short` | `Short.parseShort` |
| `boolean` / `Boolean` | `Boolean.parseBoolean` |
| `char[]` | `value.toCharArray()` |
| `int[]` | Lista separada por comas; cadena vacía → array vacío |
| `String[]` | Lista separada por comas con `\` como carácter de escape; un escape sin terminar lanza `IllegalArgumentException` |
| `String` | El valor tal cual |
| Cualquier otro | Intenta `Class.forName(valor).getDeclaredConstructor().newInstance()` y pasa la instancia; si la clase no existe o no se puede instanciar, pasa el valor original |

Cualquier excepción al invocar se registra y se relanza envuelta en `RuntimeException`.

Las duraciones valen para **todas** las propiedades `long` de `HikariConfig`: `connectionTimeout=30s`, `idleTimeout=10m`, `maxLifetime=30m`, `keepaliveTime=2m`, `validationTimeout=5s`, `leakDetectionThreshold=2s`, `initializationFailTimeout=1ms`. No se admiten decimales ni signo; un valor negativo como `-1` cae en `Long.parseLong`.

La última fila es la que permite configurar por nombre de clase propiedades de tipo objeto (por ejemplo `metricsTrackerFactory` o `threadFactory`), y la que deja pasar una cadena a `setMetricRegistry(Object)` y `setHealthCheckRegistry(Object)`, que la interpretan como nombre JNDI.

## Introspección

- `getPropertyNames(Class)`: nombres de propiedad para los que existe *getter* (`getX` o `isX`, sin parámetros) **y** `setX` con el tipo de retorno del *getter*. Lo usan `HikariJNDIFactory` para filtrar atributos y `HikariConfig.logConfiguration()`.
- `getProperty(nombre, target)`: invoca `getX` y, si falla, `isX`; devuelve `null` si no hay ninguno.
- `copyProperties(Properties)`: copia convirtiendo claves y valores a `String`.

`hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/HikariJNDIFactory.java`

## Volcado de la configuración en el log

`validate()` llama a `logConfiguration()` cuando el nivel *debug* está activo. Lista todas las propiedades en orden alfabético, con el nombre rellenado con puntos hasta 32 caracteres, y enmascara los secretos: `password` dentro de `dataSourceProperties` y cualquier propiedad cuyo nombre contenga `password` se muestran como `<masked>`; `jdbcUrl` pasa por `maskPasswordInJdbcUrl`. Otros valores especiales: `initializationFailTimeout == Long.MAX_VALUE` → `infinite`; `transactionIsolation` nulo → `default`; `threadFactory` nulo → `internal`; cadenas entre comillas; `null` → `none`. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`, `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/UtilityElf.java`

## See Also

- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — la lista de propiedades disponibles
- [[origen-de-datos-y-credenciales|Origen de datos y credenciales]] ([Origen de datos y credenciales](../concepts/origen-de-datos-y-credenciales.md)) — uso de `dataSourceProperties`
- [[integraciones-jndi-e-hibernate|Integraciones JNDI e Hibernate]] ([Integraciones JNDI e Hibernate](../concepts/integraciones-jndi-e-hibernate.md)) — otros productores de `Properties`
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — cuándo se valida la configuración
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
