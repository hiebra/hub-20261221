---
title: "Generación de proxies con Javassist"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, javassist, bytecode-generation, build, proxy]
aliases: [JavassistProxyFactory, ProxyFactory, HikariProxyConnection, generación de bytecode]
summary: "JavassistProxyFactory es un programa de build que genera las clases HikariProxy* (una por interfaz JDBC) con métodos delegados envueltos en try/catch, y reescribe los cuerpos de ProxyFactory para que las instancien. En ejecución no se usa reflexión ni proxies dinámicos."
---

# Generación de proxies con Javassist

> Los proxies JDBC de HikariCP no son `java.lang.reflect.Proxy` ni se generan en ejecución. `JavassistProxyFactory` tiene un `main()` pensado para ejecutarse durante el build: genera seis clases finales `HikariProxy*` en `target/classes` y reescribe el bytecode de `ProxyFactory` para que sus métodos estáticos hagan `new HikariProxyXxx(...)`. Todo en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/JavassistProxyFactory.java`.

## Qué se genera

| Interfaz JDBC | Superclase abstracta | Clase generada | Plantilla |
|---------------|----------------------|----------------|-----------|
| `Connection` | `ProxyConnection` | `HikariProxyConnection` | sin *cast* |
| `Statement` | `ProxyStatement` | `HikariProxyStatement` | sin *cast* |
| `ResultSet` | `ProxyResultSet` | `HikariProxyResultSet` | sin *cast* |
| `DatabaseMetaData` | `ProxyDatabaseMetaData` | `HikariProxyDatabaseMetaData` | sin *cast* |
| `PreparedStatement` | `ProxyPreparedStatement` | `HikariProxyPreparedStatement` | con *cast* |
| `CallableStatement` | `ProxyCallableStatement` | `HikariProxyCallableStatement` | con *cast* |

El nombre sale de `superClassName.replaceAll("(.+)\\.(\\w+)", "$1.Hikari$2")`, así que las clases quedan en el paquete `com.zaxxer.hikari.pool`. Se generan `public final` y con versión de *class file* `JAVA_8`.

Plantillas de cuerpo:

```java
// sin cast
{ try { return delegate.method($$); } catch (SQLException e) { throw checkException(e); } }
// con cast (el campo delegate es de tipo Statement)
{ try { return ((cast) delegate).method($$); } catch (SQLException e) { throw checkException(e); } }
```

## Reglas de `generateProxyClass()`

Para cada interfaz de la jerarquía (`getAllInterfaces()`, que incluye superinterfaces como `Wrapper` y `AutoCloseable`) y cada método declarado:

1. **Se omite** si la superclase abstracta ya lo implementa como `final` (por ejemplo `ProxyConnection.close()`, `unwrap()`, `isWrapperFor()`).
2. **Se omite** si ya se añadió desde otra interfaz (misma firma).
3. Si la superclase tiene una implementación **concreta no final** y el método no es `default` en la interfaz, el cuerpo llama a `super.method(...)` en vez de al delegado. Así los métodos interceptados (p. ej. `setAutoCommit`, `createStatement`, `execute`) también quedan envueltos en el `try/catch` con `checkException`.
4. Si el método **no declara** `SQLException`, se genera un delegado simple sin `try/catch`: `{ return ((cast) delegate).method($$); }`.
5. Si el tipo de retorno es `void`, se elimina el `return`.

`isDefaultMethod()` lo determina por reflexión comprobando si el `toString()` del método contiene `"default "`.

## Reescritura de `ProxyFactory`

`modifyProxyFactory()` sustituye el cuerpo de cada método de `com.zaxxer.hikari.pool.ProxyFactory` por `{return new com.zaxxer.hikari.pool.HikariProxyXxx($$);}`:

| Método | Instancia |
|--------|-----------|
| `getProxyConnection` | `HikariProxyConnection` |
| `getProxyStatement` | `HikariProxyStatement` |
| `getProxyPreparedStatement` | `HikariProxyPreparedStatement` |
| `getProxyCallableStatement` | `HikariProxyCallableStatement` |
| `getProxyResultSet` | `HikariProxyResultSet` |
| `getProxyDatabaseMetaData` | `HikariProxyDatabaseMetaData` |

En el código fuente esos métodos lanzan `IllegalStateException("You need to run the CLI build and you need target/classes in your classpath to run.")`: ese es el error que aparece si se ejecuta HikariCP desde un IDE sin haber pasado por el paso de generación. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyFactory.java`

## Ejecución

- Directorio de salida: `target/classes`, relativo al directorio actual; si se pasa un argumento, se usa como directorio padre (`<arg>/target/classes`).
- El `ClassPool` importa `java.sql` y usa el *classloader* de `JavassistProxyFactory`.
- Javassist es una dependencia opcional del módulo (`requires static org.javassist`), coherente con que solo hace falta en el build. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/module-info.java`

## See Also

- [[proxies-jdbc|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) — las superclases abstractas y su lógica
- [[evaluacion-de-excepciones-sql|Evaluación de excepciones SQL]] ([Evaluación de excepciones SQL](../concepts/evaluacion-de-excepciones-sql.md)) — el `checkException()` que invoca cada método generado
- [[hikaricp-mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/hikaricp-mapa-de-paquetes-y-clases.md)) — ubicación de las clases
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
