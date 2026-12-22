---
title: "Generación de claves (KeyGenerator)"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, keygen, generated-keys, selectkey, insert]
aliases: [KeyGenerator, Jdbc3KeyGenerator, SelectKeyGenerator, NoKeyGenerator, useGeneratedKeys, selectKey, keyProperty, keyColumn]
confidence: medium-high
volatility: warm
summary: "Las tres implementaciones de KeyGenerator (Jdbc3KeyGenerator, SelectKeyGenerator, NoKeyGenerator): cuándo se elige cada una, en qué momento se ejecutan processBefore/processAfter, cómo se reparten las claves generadas entre objetos, colecciones y ParamMaps, y qué errores se lanzan."
---

# Generación de claves (KeyGenerator)

> Un `KeyGenerator` es el gancho que permite a MyBatis escribir en el objeto parámetro las claves que genera la base de datos (columnas autoincrementales vía JDBC `getGeneratedKeys`) o las que obtiene con una consulta auxiliar (`<selectKey>` / `@SelectKey`). Cada `MappedStatement` tiene exactamente uno; los `StatementHandler` y el `BatchExecutor` lo invocan antes y después de ejecutar la sentencia.

## Contrato

`KeyGenerator` tiene dos métodos con la misma firma `(Executor executor, MappedStatement ms, Statement stmt, Object parameter)`: `processBefore` y `processAfter`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/KeyGenerator.java`

| Implementación | `processBefore` | `processAfter` | Instancia compartida |
|---|---|---|---|
| `NoKeyGenerator` | No hace nada | No hace nada | `NoKeyGenerator.INSTANCE` |
| `Jdbc3KeyGenerator` | No hace nada | `processBatch(ms, stmt, parameter)` | `Jdbc3KeyGenerator.INSTANCE` |
| `SelectKeyGenerator` | Ejecuta el select de clave solo si `executeBefore == true` | Ejecuta el select de clave solo si `executeBefore == false` | No; una instancia por `<selectKey>` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/NoKeyGenerator.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/SelectKeyGenerator.java`

## Qué generador recibe cada statement

### Valor por defecto del `MappedStatement.Builder`

Al construir el builder, `keyGenerator` vale `Jdbc3KeyGenerator.INSTANCE` si `configuration.isUseGeneratedKeys()` es `true` **y** el comando es `SqlCommandType.INSERT`; en otro caso `NoKeyGenerator.INSTANCE`. `keyProperty` y `keyColumn` se guardan como arrays (`keyProperties`, `keyColumns`) tras partir la cadena con `delimitedStringToArray`: una cadena `null` o en blanco da `null`, y cualquier otra se parte con `split(",")` (sin recortar espacios). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/mapping/MappedStatement.java`

El setting `useGeneratedKeys` es `false` por defecto (campo `boolean` sin inicializar). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

### Desde XML

`XMLStatementBuilder` procesa primero los `<selectKey>` y los elimina del nodo. Luego calcula el id `<id del statement>!selectKey` (con el namespace aplicado) y: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java`

1. si `configuration.hasKeyGenerator(keyStatementId)`, usa ese `SelectKeyGenerator` (el `<selectKey>` gana sobre `useGeneratedKeys`);
2. si no, lee el atributo `useGeneratedKeys`, cuyo valor por defecto es `configuration.isUseGeneratedKeys() && SqlCommandType.INSERT.equals(sqlCommandType)`: `true` → `Jdbc3KeyGenerator.INSTANCE`, `false` → `NoKeyGenerator.INSTANCE`.

Cada `<selectKey>` se registra como un `MappedStatement` propio con estos valores: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java`

| Aspecto | Valor |
|---|---|
| id | `parentId + SelectKeyGenerator.SELECT_KEY_SUFFIX` |
| `statementType` | atributo `statementType`, por defecto `PREPARED` |
| `order` | atributo `order`, por defecto `"AFTER"`; `executeBefore` es `true` solo si vale exactamente `"BEFORE"` |
| `sqlCommandType` | `SELECT` |
| `useCache`, `flushCache`, `resultOrdered` | `false` |
| `fetchSize`, `timeout`, `parameterMap`, `resultMap`, `resultSetType` | `null` |
| su propio `keyGenerator` | `NoKeyGenerator.INSTANCE` |
| `keyProperty`, `keyColumn`, `resultType`, `databaseId` | de los atributos del nodo |

Después se registra con `configuration.addKeyGenerator(id, new SelectKeyGenerator(keyStatement, executeBefore))`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java` La constante `SELECT_KEY_SUFFIX` vale `"!selectKey"`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/SelectKeyGenerator.java` Véase [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)).

### Desde anotaciones

`MapperAnnotationBuilder` solo considera generadores para comandos `INSERT` o `UPDATE`; para el resto usa `NoKeyGenerator.INSTANCE`. Dentro de INSERT/UPDATE: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java`

1. si el método tiene `@SelectKey`, se crea un `SelectKeyGenerator` ("overrides everything else") con id `<Tipo>.<método>!selectKey`, `executeBefore = selectKey.before()`, y `keyProperty` tomado de la anotación;
2. si no hay `@Options`: `configuration.isUseGeneratedKeys() ? Jdbc3KeyGenerator.INSTANCE : NoKeyGenerator.INSTANCE`;
3. si hay `@Options`: `options.useGeneratedKeys() ? Jdbc3KeyGenerator.INSTANCE : NoKeyGenerator.INSTANCE`, con `keyProperty` y `keyColumn` de `@Options`.

Diferencia respecto al XML: en la rama 2 no se comprueba que el comando sea `INSERT`, de modo que con el setting global activo un `@Update` sin `@Options` también recibe `Jdbc3KeyGenerator`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java` Véase [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)).

## Cuándo se ejecuta

| Momento | Dónde | Detalle |
|---|---|---|
| Antes del SQL | Constructor de `BaseStatementHandler`, solo si el `boundSql` recibido es `null` | `keyGenerator.processBefore(executor, mappedStatement, null, parameter)`, antes de calcular el `BoundSql` |
| Después del SQL (`PREPARED`) | `PreparedStatementHandler.update` | Siempre `processAfter` tras `ps.execute()` |
| Después del SQL (`CALLABLE`) | `CallableStatementHandler.update` | Siempre `processAfter`, y luego los parámetros de salida |
| Después del SQL (`STATEMENT`) | `SimpleStatementHandler.update` | `processAfter` solo si el generador es `instanceof Jdbc3KeyGenerator` o `instanceof SelectKeyGenerator`; con otro generador no se llama |
| Al vaciar el lote | `BatchExecutor.doFlushStatements` | Ver "Modo batch" |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/PreparedStatementHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/CallableStatementHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/SimpleStatementHandler.java`

Para que el driver devuelva las claves, cuando el generador es `instanceof Jdbc3KeyGenerator` el `PreparedStatementHandler` prepara con `Statement.RETURN_GENERATED_KEYS` si `getKeyColumns()` es `null` o con el array de nombres de columna si no lo es, y el `SimpleStatementHandler` ejecuta con `statement.execute(sql, Statement.RETURN_GENERATED_KEYS)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/PreparedStatementHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/SimpleStatementHandler.java` Véase [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)).

### Modo batch

En `BatchExecutor.doFlushStatements`, tras `stmt.executeBatch()` de cada statement acumulado: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java`

- si la clase del generador es **exactamente** `Jdbc3KeyGenerator` (`Jdbc3KeyGenerator.class.equals(keyGenerator.getClass())`), se llama una vez a `processBatch(ms, stmt, parameterObjects)` con la lista de todos los parámetros del lote;
- si no, y la clase no es exactamente `NoKeyGenerator` (comentario "issue #141"), se llama a `processAfter(this, ms, stmt, parameter)` una vez por cada parámetro del lote;
- con rollback (`isRollback == true`) no se ejecuta nada y se devuelve una lista vacía.

Una subclase de `Jdbc3KeyGenerator` caería en la segunda rama por la comparación exacta de clases. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/BatchExecutor.java` Véase [[executors|Executors]] ([Executors](../concepts/executors.md)).

## `Jdbc3KeyGenerator`

### `processBatch`

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`

1. Si `ms.getKeyProperties()` es `null` o de longitud 0, retorna sin pedir las claves al driver.
2. Abre `stmt.getGeneratedKeys()` en un try-with-resources (el `ResultSet` se cierra siempre).
3. Si `rsmd.getColumnCount() < keyProperties.length` no hace nada (el código solo tiene el comentario `// Error?`): no asigna ninguna clave ni lanza excepción.
4. En otro caso llama a `assignKeys`.
5. Cualquier `Exception` del bloque se envuelve en `ExecutorException("Error getting generated key or setting result to parameter object. Cause: " + e)`. Esto incluye las `ExecutorException` que lanzan los pasos internos (demasiadas claves, setter inexistente...), que quedan como causa.

Las columnas del `ResultSet` de claves se emparejan con `keyProperties` **por posición**: la propiedad `i` lee la columna `i + 1`. `keyColumn` no interviene aquí; solo se usa al preparar el statement. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`

### A qué objeto va cada clave: tres casos

`assignKeys` elige según el tipo del parámetro: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`

| Parámetro | Método | Situación (según comentarios del código) |
|---|---|---|
| `instanceof ParamMap` o `instanceof StrictMap` | `assignKeysToParamMap` | Varios parámetros o uno con `@Param` |
| `instanceof ArrayList` no vacío cuyo primer elemento es `ParamMap` | `assignKeysToParamMapList` | Lo anterior en operación batch |
| Cualquier otro | `assignKeysToParam` | Un solo parámetro sin `@Param` |

`ParamMap` es `org.apache.ibatis.binding.MapperMethod.ParamMap` y `StrictMap` es `org.apache.ibatis.session.defaults.DefaultSqlSession.StrictMap` (según los imports). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`

**`assignKeysToParam`.** Convierte el parámetro en colección con `collectionize`: una `Collection` se usa tal cual, un `Object[]` se envuelve con `Arrays.asList`, y cualquier otro objeto se trata como lista de un elemento. Si la colección está vacía, retorna. Crea un `KeyAssigner` por cada `keyProperty` y recorre el `ResultSet`: cada fila de claves se asigna al siguiente elemento de la colección. Si hay más filas que elementos lanza `ExecutorException` con uno de dos mensajes, formateado con `params.size()`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`

- parámetro que no es `Map`: `"Too many keys are generated. There are only %d target objects. You either specified a wrong 'keyProperty' or encountered a driver bug like #1523."`;
- parámetro que es `Map` (un `Map` normal pasado como único parámetro cuenta como un solo objeto destino): un mensaje más largo que empieza por `"Too many keys are generated. There are only %d target object(s). "` y recomienda pasar la colección como único parámetro o declarar los parámetros con `@Param` y prefijar `keyProperty` con el nombre (p. ej. `'list.id'`).

Que haya **menos** filas de claves que elementos no es error: los elementos sobrantes quedan sin asignar.

**`assignKeysToParamMap`.** Si el mapa está vacío, retorna. Para cada `keyProperty` resuelve a qué entrada del mapa pertenece (ver siguiente apartado) y agrupa los asignadores por nombre de parámetro; por cada nombre crea un iterador sobre `collectionize(paramMap.get(nombre))`. Por cada fila de claves avanza un elemento en **cada** grupo y le asigna sus columnas. Así `@Param("list") List<X>` con `keyProperty="list.id"` reparte una clave por elemento. Si algún iterador se agota lanza `ExecutorException` con el primer mensaje anterior, pero formateado con `counter`, el número de filas ya procesadas. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`

**`assignKeysToParamMapList`.** Cada fila de claves corresponde al siguiente `ParamMap` de la lista. Los asignadores se construyen una sola vez, con el primer `ParamMap`, y conservan el nombre del parámetro para hacer `paramMap.get(paramName)` en cada fila. Si se acaban los `ParamMap` lanza el mismo mensaje con `counter`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`

### Resolución de `keyProperty` contra un `ParamMap`

`getAssignerForParamMap` considera que hay **un solo parámetro** cuando el mapa no contiene la clave `"param2"` (`ParamNameResolver.GENERIC_NAME_PREFIX + "2"`; el prefijo vale `"param"`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

| `keyProperty` | Un solo parámetro | Varios parámetros |
|---|---|---|
| Sin punto (`id`) | Propiedad `id` del único parámetro | `ExecutorException("Could not determine which parameter to assign generated keys to. Note that when there are multiple parameters, 'keyProperty' must include the parameter name (e.g. 'param.id'). Specified key properties are [...] and available parameters are [...]")` |
| Con punto y el prefijo es una clave del mapa (`user.id`) | Propiedad `id` del parámetro `user` | Igual |
| Con punto y el prefijo no es clave del mapa (`address.id`) | Se toma `address.id` entero como propiedad anidada del único parámetro | `ExecutorException("Could not find parameter 'address'. Note that when there are multiple parameters, ...")` |

Para el "único parámetro" se usa la primera clave que devuelva `paramMap.keySet().iterator().next()` ("any key works"). El código documenta una salvedad: si el único parámetro está anotado con `@Param("param2")`, hay que referenciarlo con el nombre (p. ej. `param2.x`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`

### `KeyAssigner`

Cada asignador guarda posición de columna, nombre de parámetro opcional y nombre de propiedad, y resuelve su `TypeHandler` de forma perezosa en la primera asignación: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`

1. si tiene `paramName`, el destino es `((ParamMap) param).get(paramName)`;
2. crea un `MetaObject` del destino; si no hay setter para la propiedad lanza `ExecutorException("No setter found for the keyProperty '<prop>' in '<clase>'.")`;
3. obtiene el tipo genérico del setter y el `JdbcType` de la columna (`JdbcType.forCode(rsmd.getColumnType(pos))`), y busca `typeHandlerRegistry.getTypeHandler(tipo, jdbcType)`; si no hay, `getTypeHandler(jdbcType)`;
4. si sigue sin handler no asigna nada (comentario `// Error?`); si lo hay, `metaParam.setValue(propiedad, typeHandler.getResult(rs, pos))`;
5. una `SQLException` se envuelve en `ExecutorException("Error getting generated key or setting result to parameter object. Cause: " + e)`.

## `SelectKeyGenerator`

Se construye con el `MappedStatement` de la consulta de clave y el flag `executeBefore`. `processGeneratedKeys` solo actúa si `parameter != null`, `keyStatement != null` y `keyStatement.getKeyProperties() != null`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/SelectKeyGenerator.java`

1. Crea un executor nuevo con `configuration.newExecutor(executor.getTransaction(), ExecutorType.SIMPLE)`, que comparte la transacción del executor padre y **no se cierra** (el comentario indica que la transacción la cerrará el executor padre).
2. Ejecuta `keyExecutor.query(keyStatement, parameter, RowBounds.DEFAULT, Executor.NO_RESULT_HANDLER)`.
3. Lista vacía → `ExecutorException("SelectKey returned no data.")`; más de un elemento → `ExecutorException("SelectKey returned more than one value.")`.
4. Con exactamente una fila, envuelve el resultado en un `MetaObject` y asigna:

| Caso | Asignación |
|---|---|
| Una `keyProperty` y el resultado tiene getter con ese nombre | `parámetro.prop = resultado.prop` |
| Una `keyProperty` y el resultado no tiene ese getter | `parámetro.prop = resultado` (se asume un valor simple) |
| Varias `keyProperties` y `keyColumns` `null` o vacío | Para cada propiedad, `parámetro.prop = resultado.prop` |
| Varias `keyProperties` y `keyColumns` con la misma longitud | `parámetro.keyProperties[i] = resultado.keyColumns[i]` |
| Varias `keyProperties` y `keyColumns` de longitud distinta | `ExecutorException("If SelectKey has key columns, the number must match the number of key properties.")` |

Toda asignación pasa por `setValue`, que lanza `ExecutorException("No setter found for the keyProperty '<prop>' in <clase>.")` si el parámetro no tiene setter. Las `ExecutorException` se relanzan tal cual; cualquier otra excepción se envuelve en `ExecutorException("Error selecting key or setting result to parameter object. Cause: " + e)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/SelectKeyGenerator.java`

Como `processBefore` se llama desde el constructor del `StatementHandler` antes de calcular el `BoundSql`, un `selectKey` con `order="BEFORE"` deja la clave disponible para el SQL del insert. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java`

## Cosas a tener en cuenta

- `Jdbc3KeyGenerator` ignora silenciosamente dos situaciones: menos columnas generadas que `keyProperties`, y ausencia de `TypeHandler` para la propiedad. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`
- En el mensaje de "too many keys" el número mostrado es `params.size()` en `assignKeysToParam` pero el contador de filas ya procesadas en las variantes de `ParamMap`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java`
- Los dos mensajes de "No setter found" difieren en las comillas: `Jdbc3KeyGenerator` entrecomilla la clase y `SelectKeyGenerator` no. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/Jdbc3KeyGenerator.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/executor/keygen/SelectKeyGenerator.java`
- `Configuration` guarda los generadores de `selectKey` en un `StrictMap` llamado "Key Generators collection", accesible con `addKeyGenerator`, `getKeyGenerator`, `hasKeyGenerator`, `getKeyGeneratorNames` y `getKeyGenerators`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión general del flujo de ejecución
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — quién invoca `processBefore`/`processAfter` y cómo se prepara el statement
- [[executors|Executors]] ([Executors](../concepts/executors.md)) — `BatchExecutor` y la asignación de claves al vaciar el lote
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — `keyGenerator`, `keyProperties` y `keyColumns` del `MappedStatement`
- [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) — origen de los `ParamMap`
- [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) — `@Options` y `@SelectKey`

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: src/main/java/org/apache/ibatis/executor/keygen/KeyGenerator.java, Jdbc3KeyGenerator.java, SelectKeyGenerator.java, NoKeyGenerator.java (mismo paquete); src/main/java/org/apache/ibatis/executor/statement/BaseStatementHandler.java, PreparedStatementHandler.java, SimpleStatementHandler.java, CallableStatementHandler.java; src/main/java/org/apache/ibatis/executor/BatchExecutor.java; src/main/java/org/apache/ibatis/mapping/MappedStatement.java; src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java; src/main/java/org/apache/ibatis/builder/annotation/MapperAnnotationBuilder.java; src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java; src/main/java/org/apache/ibatis/session/Configuration.java
