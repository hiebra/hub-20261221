---
title: "Plugins e interceptores"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, plugins, interceptor, dynamic-proxy, interceptor-chain]
aliases: [Interceptor, InterceptorChain, Plugin, Invocation, Intercepts, Signature, PluginException, org.apache.ibatis.plugin]
confidence: medium-high
volatility: warm
summary: "Los plugins de MyBatis son proxies JDK que envuelven cuatro tipos de objeto (Executor, ParameterHandler, ResultSetHandler, StatementHandler) en los métodos new* de Configuration. Un Interceptor declara con @Intercepts/@Signature qué métodos intercepta; InterceptorChain los aplica en orden de registro, de modo que el último registrado queda más externo. Documenta las reglas exactas de Plugin.wrap, Invocation y las excepciones."
---

# Plugins e interceptores

> El paquete `org.apache.ibatis.plugin` ("Base package for handing plugins") es el único mecanismo de extensión transversal de MyBatis: permite interceptar llamadas a métodos de cuatro interfaces internas mediante proxies dinámicos JDK. Son pocas clases, pero conviene conocer sus reglas exactas: qué objetos se envuelven y dónde, en qué orden se anidan los interceptores, qué se comprueba al envolver y qué solo al invocar.

## Piezas del paquete

| Clase | Papel | Cita |
|---|---|---|
| `Interceptor` | Interfaz que implementa el plugin | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Interceptor.java` |
| `@Intercepts` | Anotación de tipo (`ElementType.TYPE`, retención `RUNTIME`) con un array `Signature[] value()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Intercepts.java` |
| `@Signature` | Describe un método: `Class<?> type()`, `String method()`, `Class<?>[] args()`. `@Target({})`: solo puede usarse anidada en otra anotación | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Signature.java` |
| `Plugin` | `InvocationHandler` del proxy; constructor privado, se crea con el estático `Plugin.wrap` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Plugin.java` |
| `Invocation` | Llamada interceptada: `target`, `method`, `args` y `proceed()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Invocation.java` |
| `InterceptorChain` | Lista ordenada de interceptores de una `Configuration` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/InterceptorChain.java` |
| `PluginException` | Extiende `PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/PluginException.java` |

## La interfaz `Interceptor`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Interceptor.java`

| Método | Por defecto | Uso |
|---|---|---|
| `Object intercept(Invocation invocation) throws Throwable` | abstracto | Lógica del plugin; normalmente llama a `invocation.proceed()` |
| `Object plugin(Object target)` | `return Plugin.wrap(target, this)` | Decide cómo envolver cada objeto candidato |
| `void setProperties(Properties properties)` | no hace nada ("NOP") | Recibe las propiedades de configuración |

Ejemplo del javadoc de `@Intercepts`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Intercepts.java`

```java
@Intercepts({ @Signature(type = Executor.class, method = "update", args = { MappedStatement.class, Object.class }) })
public class ExamplePlugin implements Interceptor {
  @Override
  public Object intercept(Invocation invocation) throws Throwable {
    Object returnObject = invocation.proceed();
    return returnObject;
  }
}
```

## Registro de interceptores

- `Configuration` tiene un campo final `interceptorChain = new InterceptorChain()`. `addInterceptor(interceptor)` delega en `interceptorChain.addInterceptor`; `getInterceptors()` en `interceptorChain.getInterceptors()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`
- `InterceptorChain` guarda los interceptores en un `ArrayList`; `addInterceptor` añade al final, sin comprobar duplicados ni validar nada. `getInterceptors()` devuelve una copia inmutable (`List.copyOf`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/InterceptorChain.java`
- Desde XML, `XMLConfigBuilder.pluginsElement` recorre los hijos del nodo `plugins`. Para cada uno: lee el atributo `interceptor`, obtiene las propiedades de sus hijos (`getChildrenAsProperties()`), resuelve la clase con `resolveClass(interceptor)` (admite alias), la instancia con el constructor sin argumentos (`getDeclaredConstructor().newInstance()`), llama a `setProperties(properties)` y finalmente a `configuration.addInterceptor(...)`. `setProperties` se llama siempre, haya o no propiedades declaradas. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java`
- En el parseo de la configuración, `pluginsElement` se ejecuta después de `typeAliasesElement` y antes de `objectFactoryElement`, `settingsElement` y `environmentsElement`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLConfigBuilder.java` (ver [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md))).

En el registro no se valida la anotación `@Intercepts`: el error por su ausencia aparece la primera vez que se intenta envolver un objeto (ver más abajo).

## Qué objetos se envuelven y dónde

Hay exactamente cuatro llamadas a `interceptorChain.pluginAll(...)`, todas en métodos fábrica de `Configuration`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

| Método de `Configuration` | Objeto que se crea y se envuelve | Se convierte a |
|---|---|---|
| `newExecutor(transaction, executorType)` | `BatchExecutor` / `ReuseExecutor` / `SimpleExecutor`, envuelto en `CachingExecutor` si `cacheEnabled` | `Executor` |
| `newStatementHandler(executor, ms, parameterObject, rowBounds, resultHandler, boundSql)` | `new RoutingStatementHandler(...)` | `StatementHandler` |
| `newParameterHandler(ms, parameterObject, boundSql)` | `ms.getLang().createParameterHandler(ms, parameterObject, boundSql)` | `ParameterHandler` |
| `newResultSetHandler(executor, ms, rowBounds, parameterHandler, resultHandler, boundSql)` | `new DefaultResultSetHandler(...)` | `ResultSetHandler` |

Estas cuatro interfaces coinciden con la lista `targetClasses` que valida `Invocation`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Invocation.java`

### Orden y frecuencia de creación

- **Executor**: una vez por sesión, en `DefaultSqlSessionFactory` al abrirla. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSessionFactory.java` También llaman a `configuration.newExecutor(..., ExecutorType.SIMPLE)` `SelectKeyGenerator` y `ResultLoader`, así que esos executors auxiliares pasan igualmente por la cadena. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/SelectKeyGenerator.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/loader/ResultLoader.java`
- **Executor con caché**: el plugin envuelve al `CachingExecutor`, no al executor base; queda `proxy(s) → CachingExecutor → Simple/Reuse/BatchExecutor`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`
- **StatementHandler**: lo piden los executors (`SimpleExecutor`, `ReuseExecutor`, `BatchExecutor`) con `configuration.newStatementHandler(...)` por cada ejecución. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java`
- **ParameterHandler y ResultSetHandler**: se crean dentro del constructor de `BaseStatementHandler`, en este orden: primero `configuration.newParameterHandler(...)`, después `configuration.newResultSetHandler(...)` (que recibe el `ParameterHandler` ya envuelto). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java`
- Como `RoutingStatementHandler` construye su delegado (`SimpleStatementHandler`, `PreparedStatementHandler` o `CallableStatementHandler`) en su propio constructor, el orden de envoltura dentro de una ejecución es: `ParameterHandler` → `ResultSetHandler` → `StatementHandler`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/RoutingStatementHandler.java`
- El plugin de `StatementHandler` envuelve al `RoutingStatementHandler`, no al handler concreto que hay dentro. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

Un detalle sobre la referencia al executor: los executors pasan a `newStatementHandler` su campo `wrapper` (o `this` en `doUpdate`). `wrapper` empieza siendo el propio executor y solo lo cambia `setExecutorWrapper`, que en el código de producción únicamente invoca el constructor de `CachingExecutor` (`delegate.setExecutorWrapper(this)`). `newExecutor` no llama a `setExecutorWrapper` con el proxy del plugin, por lo que el executor que reciben los handlers es el `CachingExecutor` o el executor base, nunca el proxy. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BaseExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/CachingExecutor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/SimpleExecutor.java`

### Métodos interceptables

Son los declarados en las cuatro interfaces:

| Interfaz | Métodos | Cita |
|---|---|---|
| `Executor` | `update`, `query` (2 sobrecargas: 4 y 6 argumentos), `queryCursor`, `flushStatements`, `commit`, `rollback`, `createCacheKey`, `isCached`, `clearLocalCache`, `deferLoad`, `getTransaction`, `close`, `isClosed`, `setExecutorWrapper` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/Executor.java` |
| `StatementHandler` | `prepare(Connection, Integer)`, `parameterize`, `batch`, `update`, `query`, `queryCursor`, `getBoundSql`, `getParameterHandler` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/StatementHandler.java` |
| `ParameterHandler` | `getParameterObject`, `setParameters(PreparedStatement)` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/parameter/ParameterHandler.java` |
| `ResultSetHandler` | `handleResultSets`, `handleCursorResultSets`, `handleOutputParameters` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/resultset/ResultSetHandler.java` |

## Orden de la cadena

`InterceptorChain.pluginAll(target)`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/InterceptorChain.java`

```java
for (Interceptor interceptor : interceptors) {
  target = interceptor.plugin(target);
}
return target;
```

- Los interceptores se aplican en **orden de registro**, y cada uno envuelve el resultado del anterior. El primero registrado queda más cerca del objeto real; el **último registrado es el proxy más externo** y, por tanto, el primero en ejecutar su `intercept` cuando llega una llamada.
- Con interceptores A, B, C registrados en ese orden (y los tres interceptando el mismo método), la llamada recorre C → B → A → objeto real, y el retorno vuelve en sentido inverso.
- `pluginAll` llama a `plugin(target)` de **todos** los interceptores para **cada** objeto candidato, sea del tipo que sea. Es `Plugin.wrap` quien decide si de verdad se crea un proxy.

## `Plugin.wrap`: cuándo se crea el proxy

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Plugin.java`

1. `getSignatureMap(interceptor)` construye un `Map<Class<?>, Set<Method>>` a partir de la anotación.
2. `getAllInterfaces(target.getClass(), signatureMap)` reúne las interfaces del objetivo que aparecen como clave en ese mapa.
3. Si hay al menos una, devuelve `Proxy.newProxyInstance(type.getClassLoader(), interfaces, new Plugin(target, interceptor, signatureMap))`. Si no hay ninguna, **devuelve el `target` sin tocar**.

### `getSignatureMap`

- Lee `interceptor.getClass().getAnnotation(Intercepts.class)`. Si es `null`: `PluginException("No @Intercepts annotation was found in interceptor " + interceptor.getClass().getName())`.
- Por cada `@Signature`, resuelve `sig.type().getMethod(sig.method(), sig.args())` y lo añade al conjunto de ese tipo. Si no existe: `PluginException("Could not find method on " + sig.type() + " named " + sig.method() + ". Cause: " + e, e)`.
- Los tipos de `args` deben coincidir exactamente con la firma, porque se usa `Class.getMethod`.
- El mapa **no se cachea**: se recalcula por reflexión en cada llamada a `wrap`, es decir, por cada interceptor y por cada objeto candidato (incluidos los handlers que se crean en cada ejecución de statement).
- Aquí no se comprueba que `sig.type()` sea una de las cuatro interfaces admitidas; esa validación está en el constructor de `Invocation`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Plugin.java`

### `getAllInterfaces`

Recorre la clase del objetivo y sus superclases (`type = type.getSuperclass()` hasta `null`) y, en cada nivel, mira solo `type.getInterfaces()`, es decir, las interfaces declaradas directamente por esa clase. Se queda con las que son clave del mapa de firmas. No se recorren las superinterfaces de esas interfaces. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Plugin.java`

Consecuencias:

- El proxy implementa **únicamente** las interfaces interceptadas, no la clase concreta: el resultado de envolver un `CachingExecutor` es un `Executor`, pero no se puede convertir a `CachingExecutor`.
- Al encadenar plugins, el objetivo del segundo es el proxy del primero; su clase es la clase proxy, que declara directamente las interfaces con las que se creó, así que el encadenamiento sobre la misma interfaz funciona.

## `Plugin.invoke`: despacho de la llamada

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Plugin.java`

1. Busca `signatureMap.get(method.getDeclaringClass())`.
2. Si existe el conjunto y contiene el `method`, devuelve `interceptor.intercept(new Invocation(target, method, args))`.
3. Si no, llama directamente a `method.invoke(target, args)`: los métodos no declarados en `@Signature` pasan sin coste de interceptor.
4. Solo se capturan `Exception` (no `Throwable`), que se relanzan tras `ExceptionUtil.unwrapThrowable`; así, quien llama recibe la excepción original y no una `InvocationTargetException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ExceptionUtil.java`

## `Invocation`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Invocation.java`

- Campo estático `targetClasses = Arrays.asList(Executor.class, ParameterHandler.class, ResultSetHandler.class, StatementHandler.class)`.
- El constructor comprueba `targetClasses.contains(method.getDeclaringClass())`; si no, lanza `IllegalArgumentException("Method '" + method + "' is not supported as a plugin target.")`.
- `getTarget()`, `getMethod()`, `getArgs()` exponen los datos. `getArgs()` devuelve el mismo array que se usará en `proceed()`, por lo que un interceptor puede modificar los argumentos sustituyendo elementos de ese array antes de continuar.
- `proceed()` ejecuta `method.invoke(target, args)` y declara `InvocationTargetException` e `IllegalAccessException`. El `target` es el objeto que envolvió este plugin: el objeto real o el proxy del interceptor registrado antes.

La validación de tipo ocurre **al invocar**, no al envolver. Un `@Signature` con un `type` ajeno a las cuatro interfaces no produce error en `getSignatureMap`; normalmente nunca llega a usarse porque los objetos que pasan por `pluginAll` no implementan esa interfaz, pero si alguno la implementara, el proxy la incluiría y la `IllegalArgumentException` saltaría en la primera llamada interceptada. Como se lanza dentro del `try` de `Plugin.invoke`, se propaga tal cual (no es un envoltorio que `unwrapThrowable` desenrolle).

## Resumen de excepciones

| Situación | Excepción | Momento | Cita |
|---|---|---|---|
| El interceptor no tiene `@Intercepts` | `PluginException`: `No @Intercepts annotation was found in interceptor <clase>` | En `Plugin.wrap` (primera vez que se crea un objeto candidato), no al registrar | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Plugin.java` |
| `@Signature` con método o argumentos inexistentes | `PluginException`: `Could not find method on <type> named <method>. Cause: <e>` | En `Plugin.wrap` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Plugin.java` |
| Método declarado en un tipo que no es uno de los cuatro | `IllegalArgumentException`: `Method '<method>' is not supported as a plugin target.` | Al construir `Invocation`, en la llamada | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Invocation.java` |
| Excepción lanzada por el objetivo o por `intercept` | La original, desenrollada | En la llamada | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Plugin.java` |

Dado que `Interceptor.plugin` es un método `default`, un interceptor puede sobrescribirlo y no usar `Plugin.wrap`; en ese caso ninguna de las comprobaciones anteriores se aplica y lo que devuelva se convierte directamente al tipo esperado en `Configuration` (`(Executor)`, `(StatementHandler)`, etc.). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/plugin/Interceptor.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — los cuatro objetos interceptables dentro del flujo de ejecución
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — `Executor`, `CachingExecutor` y quién pide los `StatementHandler`
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — `RoutingStatementHandler`, `BaseStatementHandler`, `ParameterHandler`
- [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) — `DefaultResultSetHandler`, el cuarto punto de intercepción
- [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) — `newExecutor` al abrir cada sesión
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — el elemento `plugins`
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — `cacheEnabled` y demás settings

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/plugin/Interceptor.java, plugin/InterceptorChain.java, plugin/Intercepts.java, plugin/Signature.java, plugin/Invocation.java, plugin/Plugin.java, plugin/PluginException.java, session/Configuration.java, session/defaults/DefaultSqlSessionFactory.java, builder/xml/XMLConfigBuilder.java, executor/Executor.java, executor/BaseExecutor.java, executor/CachingExecutor.java, executor/SimpleExecutor.java, executor/statement/StatementHandler.java, executor/statement/BaseStatementHandler.java, executor/statement/RoutingStatementHandler.java, executor/parameter/ParameterHandler.java, executor/resultset/ResultSetHandler.java, executor/keygen/SelectKeyGenerator.java, executor/loader/ResultLoader.java, reflection/ExceptionUtil.java
