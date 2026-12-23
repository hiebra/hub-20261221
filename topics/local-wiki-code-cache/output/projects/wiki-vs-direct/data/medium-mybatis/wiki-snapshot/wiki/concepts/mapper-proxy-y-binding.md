---
title: "Binding de mappers (MapperProxy)"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
  - raw/repos/2026-12-22-mybatis-0002-860c800740dd.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, binding, mapper-proxy, mapper-method, dynamic-proxy]
aliases: [MapperRegistry, MapperProxyFactory, MapperProxy, MapperMethod, MapperMethodInvoker, ParamMap, BindingException, org.apache.ibatis.binding]
confidence: medium-high
volatility: warm
summary: "El paquete binding conecta interfaces mapper con mapped statements: MapperRegistry registra cada interfaz con un MapperProxyFactory, que crea proxies JDK (MapperProxy) por SqlSession. MapperMethod resuelve el statement por nombre interfaz.método, decide la operación de SqlSession según el tipo de comando y el tipo de retorno, y convierte los argumentos con ParamNameResolver."
---

# Binding de mappers (MapperProxy)

> El paquete `org.apache.ibatis.binding` ("Binds mapper interfaces with mapped statements") es lo que permite llamar a `session.getMapper(Foo.class).metodo(...)` en lugar de `session.selectList("Foo.metodo", ...)`. Lo forman un registro de interfaces (`MapperRegistry`), una fábrica de proxies JDK por interfaz (`MapperProxyFactory`), el `InvocationHandler` (`MapperProxy`) y el traductor de llamada a operación de `SqlSession` (`MapperMethod`). Aquí se fijan reglas con efecto visible para el usuario: cómo se calcula el id del statement, qué tipos de retorno se admiten y qué nombres de parámetro están disponibles en el SQL.

## Piezas del paquete

| Clase | Papel | Cita |
|---|---|---|
| `MapperRegistry` | Mapa `knownMappers` (`ConcurrentHashMap<Class<?>, MapperProxyFactory<?>>`) ligado a una `Configuration` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java` |
| `MapperProxyFactory<T>` | Guarda la interfaz y un `methodCache` (`ConcurrentHashMap<Method, MapperMethodInvoker>`); crea los proxies | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperProxyFactory.java` |
| `MapperProxy<T>` | `InvocationHandler` y `Serializable`; contiene `sqlSession`, `mapperInterface` y la referencia al `methodCache` de la fábrica | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperProxy.java` |
| `MapperMethodInvoker` | Interfaz con un único método `invoke(Object proxy, Method method, Object[] args, SqlSession sqlSession)` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethodInvoker.java` |
| `MapperMethod` | Par `SqlCommand` + `MethodSignature`; su `execute(sqlSession, args)` hace la llamada real. Contiene también `ParamMap` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java` |
| `BindingException` | Excepción del paquete; extiende `PersistenceException` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/BindingException.java` |

`Configuration` crea su `MapperRegistry` como campo final (`new MapperRegistry(this)`) y delega en él `addMapper`, `addMappers(String)`, `addMappers(String, Class)`, `getMapper` y `hasMapper`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

## Registro de un mapper

`MapperRegistry.addMapper(Class<T> type)` hace lo siguiente: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java`

1. Si `type` **no es una interfaz** (`type.isInterface()` falso), no hace nada: ni registra ni lanza excepción.
2. Si ya está registrado (`hasMapper(type)`), lanza `BindingException("Type " + type + " is already known to the MapperRegistry.")`.
3. Inserta `knownMappers.put(type, new MapperProxyFactory<>(type))` **antes** de parsear. El comentario del código explica el motivo: si el tipo no estuviera ya registrado, el parser del mapper podría intentar el binding automáticamente otra vez.
4. Crea `new MapperAnnotationBuilder(config, type)` y llama a `parse()` (ver [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md))).
5. En un `finally`, si el parseo no terminó (`loadCompleted` sigue en `false`), elimina el tipo de `knownMappers`. La excepción original se propaga.

Registro por paquete: `addMappers(String packageName, Class<?> superType)` usa `ResolverUtil` con el test `ResolverUtil.IsA(superType)` sobre el paquete y llama a `addMapper` por cada clase encontrada; `addMappers(String packageName)` equivale a pasar `Object.class` como supertipo. Como `addMapper` ignora lo que no es interfaz, las clases concretas del paquete se descartan en silencio. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java` (el escaneo se describe en [[io-recursos-y-vfs|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md))).

`getMappers()` devuelve una vista no modificable (`Collections.unmodifiableCollection`) de las claves de `knownMappers`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java`

## Obtención del proxy

`DefaultSqlSession.getMapper(type)` llama a `configuration.getMapper(type, this)`, que delega en `MapperRegistry.getMapper(type, sqlSession)`. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

`MapperRegistry.getMapper`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java`

- Busca la fábrica con `knownMappers.get(type)` — coincidencia exacta de clase; un subtipo o supertipo de un mapper registrado no sirve.
- Si no existe: `BindingException("Type " + type + " is not known to the MapperRegistry.")`.
- Llama a `mapperProxyFactory.newInstance(sqlSession)`; cualquier `Exception` se envuelve en `BindingException("Error getting mapper instance. Cause: " + e, e)`.

`MapperProxyFactory.newInstance(SqlSession)` crea un `MapperProxy` nuevo en **cada llamada** (con la sesión, la interfaz y el `methodCache` compartido de la fábrica) y con él un proxy JDK: `Proxy.newProxyInstance(mapperInterface.getClassLoader(), new Class[] { mapperInterface }, mapperProxy)`. Por tanto: el proxy es por sesión, no se cachea, y lo que sí se comparte entre todas las sesiones es la caché de métodos de la interfaz. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperProxyFactory.java`

## Invocación: `MapperProxy.invoke`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperProxy.java`

1. Si el método está declarado en `Object` (`Object.class.equals(method.getDeclaringClass())`), se ejecuta sobre el propio `MapperProxy` con `method.invoke(this, args)`; `toString`, `hashCode` y `equals` no tocan la base de datos.
2. En otro caso se obtiene el invocador con `cachedInvoker(method)` y se llama a `invoke(proxy, method, args, sqlSession)`.
3. Cualquier `Throwable` se relanza tras pasar por `ExceptionUtil.unwrapThrowable`, que desenrolla en bucle `InvocationTargetException` y `UndeclaredThrowableException`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ExceptionUtil.java`

### Caché de métodos

`cachedInvoker` usa `methodCache.computeIfAbsent(method, ...)`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperProxy.java`

| Método | Invocador creado | Qué hace al invocar |
|---|---|---|
| No `default` (`!m.isDefault()`) | `PlainMethodInvoker(new MapperMethod(mapperInterface, method, sqlSession.getConfiguration()))` | `mapperMethod.execute(sqlSession, args)` |
| `default` | `DefaultMethodInvoker(getMethodHandleJava9(method))` | `methodHandle.bindTo(proxy).invokeWithArguments(args)` |

- La construcción de `MapperMethod` (y por tanto la resolución del statement y sus errores) ocurre en la **primera invocación** de cada método, no al registrar el mapper ni al crear el proxy. Como la caché es de la fábrica, el `MapperMethod` se reutiliza entre sesiones; la sesión se pasa como argumento en cada llamada.
- Si la lambda lanza `NoSuchMethodException`, `IllegalAccessException` o `InvocationTargetException` al preparar un método default, se envuelve en `RuntimeException`. Fuera, `cachedInvoker` captura cualquier `RuntimeException` y relanza su `getCause()` si no es `null`, o la propia excepción si lo es. Esto afecta también a las `BindingException` lanzadas al construir `MapperMethod`: si tuvieran causa, se relanzaría la causa.

### Métodos default

Los métodos `default` de la interfaz no se ligan a ningún statement: se ejecuta su cuerpo Java, enlazado al proxy, de modo que desde él se puede llamar a otros métodos del mapper. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperProxy.java`

- En un bloque `static`, la clase obtiene por reflexión `MethodHandles.privateLookupIn(Class, MethodHandles.Lookup)`. Si no existe, lanza `IllegalStateException("There is no 'privateLookupIn(Class, Lookup)' method in java.lang.invoke.MethodHandles.")`, con lo que la clase no se inicializa.
- `getMethodHandleJava9` invoca `privateLookupIn(declaringClass, MethodHandles.lookup())` y sobre el resultado `findSpecial(declaringClass, method.getName(), MethodType.methodType(returnType, parameterTypes), declaringClass)`.
- Es la única ruta en este código; no hay rama alternativa para otros JDK.

## `SqlCommand`: resolución del statement

El constructor de `MapperMethod.SqlCommand` calcula `name` y `type`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java`

`resolveMappedStatement(mapperInterface, methodName, declaringClass, configuration)`:

1. `statementId = mapperInterface.getName() + "." + methodName`. Solo interviene el **nombre** del método, no su firma: las sobrecargas comparten id.
2. Si `configuration.hasStatement(statementId)`, devuelve ese `MappedStatement`. La versión de un argumento de `hasStatement` llama antes a `buildAllStatements()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`
3. Si no, y la interfaz del mapper es la que declara el método, devuelve `null`.
4. Si no, recorre `mapperInterface.getInterfaces()` y repite recursivamente con cada superinterfaz que cumpla `declaringClass.isAssignableFrom(superInterface)`; devuelve el primero no nulo.

Es decir, primero se busca con el nombre de la interfaz concreta por la que se obtuvo el mapper y después se sube por la jerarquía hacia la interfaz que declara el método.

Resultado:

| Situación | Efecto |
|---|---|
| No hay statement y el método no lleva `@Flush` | `BindingException("Invalid bound statement (not found): " + mapperInterface.getName() + "." + methodName)` |
| No hay statement y el método lleva `@Flush` | `name = null`, `type = SqlCommandType.FLUSH` |
| Hay statement | `name = ms.getId()`, `type = ms.getSqlCommandType()` |
| Hay statement con tipo `UNKNOWN` | `BindingException("Unknown execution method for: " + name)` |

`@Flush` solo se consulta cuando no existe el statement; si existe uno con ese id, gana el statement.

## `MethodSignature`: análisis del método

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java`

| Campo | Cómo se calcula |
|---|---|
| `returnType` | `TypeParameterResolver.resolveReturnType(method, mapperInterface)`; si es `Class` se usa tal cual, si es `ParameterizedType` se toma su tipo raw, en otro caso `method.getReturnType()` |
| `returnsVoid` | `void.class.equals(returnType)` |
| `returnsMany` | `configuration.getObjectFactory().isCollection(returnType) \|\| returnType.isArray()` |
| `returnsCursor` | `Cursor.class.equals(returnType)` (igualdad exacta) |
| `returnsOptional` | `Optional.class.equals(returnType)` (igualdad exacta) |
| `mapKey` | Valor de `@MapKey` solo si `Map.class.isAssignableFrom(method.getReturnType())` y la anotación está presente; si no, `null` |
| `returnsMap` | `mapKey != null` |
| `rowBoundsIndex` | Índice del único parámetro asignable a `RowBounds`, o `null` |
| `resultHandlerIndex` | Índice del único parámetro asignable a `ResultHandler`, o `null` |
| `paramNameResolver` | `new ParamNameResolver(configuration, method, mapperInterface)` |

- Un método que devuelve `Map` **sin** `@MapKey` no es `returnsMap`: cae en la rama de `selectOne` (una fila mapeada a un `Map`).
- `getUniqueParamIndex` lanza `BindingException(method.getName() + " cannot have multiple " + paramType.getSimpleName() + " parameters")` si hay más de un `RowBounds` o más de un `ResultHandler`.
- `extractRowBounds(args)` y `extractResultHandler(args)` devuelven `null` si el método no tiene ese parámetro.

## `MapperMethod.execute`: elección de la operación

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java`

| `command.getType()` | Operación |
|---|---|
| `INSERT` | `rowCountResult(sqlSession.insert(name, param))` |
| `UPDATE` | `rowCountResult(sqlSession.update(name, param))` |
| `DELETE` | `rowCountResult(sqlSession.delete(name, param))` |
| `SELECT` | Según el tipo de retorno (tabla siguiente) |
| `FLUSH` | `sqlSession.flushStatements()` |
| otro | `BindingException("Unknown execution method for: " + command.getName())` |

En todos los casos `param = method.convertArgsToSqlCommandParam(args)`.

Para `SELECT`, las condiciones se evalúan **en este orden** y gana la primera:

| # | Condición | Operación | Resultado |
|---|---|---|---|
| 1 | `returnsVoid() && hasResultHandler()` | `executeWithResultHandler` → `sqlSession.select(...)` | `null` |
| 2 | `returnsMany()` | `executeForMany` → `sqlSession.selectList(...)` | lista, array o colección declarada |
| 3 | `returnsMap()` | `executeForMap` → `sqlSession.selectMap(name, param, mapKey[, rowBounds])` | `Map` |
| 4 | `returnsCursor()` | `executeForCursor` → `sqlSession.selectCursor(...)` | `Cursor` |
| 5 | resto | `sqlSession.selectOne(name, param)` | objeto, u `Optional` |

En las ramas 1-4, si el método tiene un parámetro `RowBounds` se usa la sobrecarga con `rowBounds`; si no, la que no lo lleva. La rama 5 nunca pasa `RowBounds`, aunque el método lo declare.

Detalles por rama:

- **Rama 1 (`ResultHandler`)**: antes de ejecutar obtiene el `MappedStatement` y, si su tipo de statement no es `CALLABLE` y el tipo del primer result map es `void` (`void.class.equals(ms.getResultMaps().get(0).getType())`), lanza `BindingException("method " + name + " needs either a @ResultMap annotation, a @ResultType annotation, or a resultType attribute in XML so a ResultHandler can be used as a parameter.")`. Un método con `ResultHandler` cuyo retorno no sea `void` no entra aquí y sigue por las ramas siguientes.
- **Rama 2 (muchos)**: si el tipo de retorno no es asignable desde la clase de la lista obtenida (`!returnType.isAssignableFrom(result.getClass())`), convierte. Para arrays, `convertToArray` crea `Array.newInstance(componentType, list.size())`; con componente no primitivo usa `list.toArray(array)`, con componente primitivo copia elemento a elemento con `Array.set`. Para otras colecciones, `convertToDeclaredCollection` crea la instancia con `config.getObjectFactory().create(returnType)` y le añade todo con `MetaObject.addAll`.
- **Rama 5 (uno)**: si `returnsOptional()` y además (`result == null` o la clase del resultado no es exactamente el tipo de retorno), envuelve con `Optional.ofNullable(result)`. Si el resultado ya es un `Optional`, se deja como está.

Comprobación final, común a todos los tipos de comando: si `result == null`, el tipo de retorno es primitivo y no es `void`, lanza `BindingException("Mapper method '" + name + "' attempted to return null from a method with a primitive return type (" + returnType + ").")`.

Nota: en un método `@Flush` sin statement, `command.getName()` es `null`; el resultado es la `List<BatchResult>` de `flushStatements()`.

### Conversión del número de filas (`rowCountResult`)

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java`

| Tipo de retorno del método | Valor devuelto |
|---|---|
| `void` | `null` |
| `Integer` / `int` | `rowCount` |
| `Long` / `long` | `(long) rowCount` |
| `Boolean` / `boolean` | `rowCount > 0` |
| cualquier otro | `BindingException("Mapper method '" + name + "' has an unsupported return type: " + returnType)` |

La excepción por tipo no soportado se lanza **después** de ejecutar el insert/update/delete, porque `rowCountResult` recibe ya el resultado de la llamada a la sesión.

## Conversión de argumentos

`MethodSignature.convertArgsToSqlCommandParam(args)` delega en `ParamNameResolver.getNamedParams(args)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java`

Nombres de parámetro (constructor de `ParamNameResolver`): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

- Los parámetros "especiales" —asignables a `RowBounds` o `ResultHandler`— se saltan: no tienen nombre ni forman parte del objeto parámetro.
- Si el parámetro lleva `@Param`, el nombre es su `value()`.
- Si no, y `useActualParamName` está activo (campo de `Configuration`, inicializado a `true`), se usa el nombre real obtenido con `ParamNameUtil.getParamNames(method)`. El javadoc de la clase indica que sin el flag `-parameters` del compilador será `argX`, con X el índice. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`
- Si sigue siendo `null`, el nombre es el ordinal entre los parámetros no especiales ya vistos (`String.valueOf(map.size())`: `"0"`, `"1"`, ...), que puede diferir del índice real si hay parámetros especiales intercalados.

Objeto devuelto por `getNamedParams(args)`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

| Caso | Resultado |
|---|---|
| `args == null` o ningún parámetro no especial | `null` |
| Exactamente 1 parámetro no especial y ningún `@Param` en el método | El propio valor, pasado por `wrapToMapIfCollection(value, useActualParamName ? nombre : null)` |
| Resto (varios parámetros, o alguno con `@Param`) | Un `ParamMap` con cada valor bajo su nombre y además bajo el nombre genérico `param1`, `param2`, ... |

- Los nombres genéricos usan el prefijo `GENERIC_NAME_PREFIX = "param"` y numeran desde 1; los diez primeros están precalculados en `GENERIC_NAME_CACHE`. El nombre genérico **no** se añade si coincide con alguno de los nombres declarados (para no pisar un `@Param("param1")`, por ejemplo).
- `wrapToMapIfCollection`: si el valor es una `Collection`, devuelve un `ParamMap` con la clave `"collection"`, además `"list"` si es `List`, y el nombre real si se pasó; si es un array (y no `null`), un `ParamMap` con `"array"` y el nombre real si se pasó; en cualquier otro caso devuelve el objeto sin envolver.

`ParamMap<V>` es un `HashMap<String, V>` cuyo `get` lanza `BindingException("Parameter '" + key + "' not found. Available parameters are " + keySet())` cuando la clave no existe; es el origen del mensaje habitual al referenciar en el SQL un nombre de parámetro inexistente. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java`

Después, `DefaultSqlSession` vuelve a aplicar `wrapToMapIfCollection(object, null)` al parámetro recibido; sobre un `ParamMap` ya construido no tiene efecto, porque no es colección ni array. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java`

## Resumen de excepciones

| Momento | Excepción y mensaje | Cita |
|---|---|---|
| `addMapper` de un tipo ya registrado | `BindingException`: `Type <type> is already known to the MapperRegistry.` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java` |
| `getMapper` de un tipo no registrado | `BindingException`: `Type <type> is not known to the MapperRegistry.` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java` |
| Fallo al crear el proxy | `BindingException`: `Error getting mapper instance. Cause: <e>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperRegistry.java` |
| Primera invocación, sin statement ni `@Flush` | `BindingException`: `Invalid bound statement (not found): <interfaz>.<método>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java` |
| Statement con `SqlCommandType.UNKNOWN`, o tipo no contemplado en `execute` | `BindingException`: `Unknown execution method for: <id>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java` |
| Más de un `RowBounds` / `ResultHandler` | `BindingException`: `<método> cannot have multiple RowBounds parameters` (o `ResultHandler`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java` |
| `void` + `ResultHandler` sin tipo de resultado (no `CALLABLE`) | `BindingException`: `method <id> needs either a @ResultMap annotation, a @ResultType annotation, or a resultType attribute in XML so a ResultHandler can be used as a parameter.` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java` |
| Retorno no soportado en insert/update/delete | `BindingException`: `Mapper method '<id>' has an unsupported return type: <tipo>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java` |
| Resultado `null` con retorno primitivo | `BindingException`: `Mapper method '<id>' attempted to return null from a method with a primitive return type (<tipo>).` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java` |
| Parámetro inexistente en `ParamMap` | `BindingException`: `Parameter '<key>' not found. Available parameters are <keys>` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java` |
| JDK sin `privateLookupIn` | `IllegalStateException` en el inicializador estático de `MapperProxy` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperProxy.java` |

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — dónde encaja el binding en el flujo completo de una llamada
- [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) — las operaciones `select*`/`insert`/`update`/`delete` a las que `MapperMethod` delega
- [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) — `MapperAnnotationBuilder`, que `addMapper` ejecuta al registrar; `@Param`, `@MapKey`, `@Flush`
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — `MappedStatement` y `SqlCommandType` que resuelve `SqlCommand`
- [[reflexion-y-metaobject|Reflexión y MetaObject]] ([Reflexión y MetaObject](../concepts/reflexion-y-metaobject.md)) — `ParamNameResolver`, `TypeParameterResolver`, `ExceptionUtil`
- [[cursores|Cursores]] ([Cursores](../concepts/cursores.md)) — el retorno `Cursor` de la rama `executeForCursor`
- [[mybatis-mapa-de-paquetes-y-clases|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)) — índice de clases
- [[generacion-de-claves|Generación de claves (KeyGenerator)]] ([Generación de claves (KeyGenerator)](../concepts/generacion-de-claves.md)) — artículo relacionado que remite a este
- [[io-recursos-y-vfs|Recursos, classloaders y VFS]] ([Recursos, classloaders y VFS](../concepts/io-recursos-y-vfs.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/binding/MapperRegistry.java, binding/MapperProxyFactory.java, binding/MapperProxy.java, binding/MapperMethod.java, binding/MapperMethodInvoker.java, binding/BindingException.java, reflection/ParamNameResolver.java, reflection/ExceptionUtil.java, session/Configuration.java, session/defaults/DefaultSqlSession.java
- [Collection: mybatis @ 860c800740dd (delta)](../../raw/repos/2026-12-22-mybatis-0002-860c800740dd.md) — manifiesto delta `71f98d09d59f..860c800740dd`; ficheros citados: session/defaults/DefaultSqlSession.java (afirmaciones revisadas, sin cambios de contenido)
