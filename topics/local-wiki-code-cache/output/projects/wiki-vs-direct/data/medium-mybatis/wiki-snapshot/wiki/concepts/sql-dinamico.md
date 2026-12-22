---
title: "SQL dinámico y lenguajes de scripting"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, sql-dinamico, scripting, ognl, sqlnode, language-driver]
aliases: [LanguageDriver, XMLLanguageDriver, RawLanguageDriver, XMLScriptBuilder, SqlNode, DynamicSqlSource, RawSqlSource, DynamicContext, OgnlCache, ExpressionEvaluator, foreach, trim, where, set, choose, bind]
confidence: medium-high
volatility: warm
summary: "Cómo el paquete scripting convierte el cuerpo de un statement (XML o cadena de anotación) en un SqlSource: decisión estático/dinámico, árbol de SqlNode (if, choose, trim, where, set, foreach, bind), sustitución de ${} y #{}, y evaluación OGNL. Recoge prefijos exactos de where/set, reglas booleanas e iterables y constantes de DynamicContext."
---

# SQL dinámico y lenguajes de scripting

> El paquete `org.apache.ibatis.scripting` transforma el texto de un statement en un `SqlSource`. Un `LanguageDriver` decide, al arrancar, si el SQL es estático (`RawSqlSource`, mappings calculados una sola vez) o dinámico (`DynamicSqlSource`, árbol de `SqlNode` que se reevalúa en cada ejecución con OGNL). Aquí viven las etiquetas `<if>`, `<choose>`, `<trim>`, `<where>`, `<set>`, `<foreach>` y `<bind>`, y la diferencia real entre `${}` y `#{}`.

## Piezas y responsabilidades

| Clase | Papel |
|---|---|
| `LanguageDriver` | Interfaz: crea el `ParameterHandler` y el `SqlSource` (desde `XNode` o desde `String`) |
| `LanguageDriverRegistry` | Mapa clase de driver → instancia, más el driver por defecto |
| `XMLLanguageDriver` | Driver por defecto; delega en `XMLScriptBuilder` |
| `RawLanguageDriver` | Subclase de `XMLLanguageDriver` que rechaza contenido dinámico |
| `XMLScriptBuilder` | Recorre el DOM del statement y construye el árbol de `SqlNode` |
| `SqlNode` | Interfaz con un único método `boolean apply(DynamicContext context)` |
| `DynamicContext` | Acumulador del SQL, mapa de bindings y parser de `#{}` |
| `DynamicSqlSource` / `RawSqlSource` | `SqlSource` dinámico / estático |
| `ExpressionEvaluator`, `OgnlCache`, `OgnlClassResolver`, `OgnlMemberAccess` | Evaluación de expresiones OGNL |
| `ScriptingException` | `PersistenceException` propia del paquete |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/LanguageDriver.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/SqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/ScriptingException.java`

## LanguageDriver y su registro

`LanguageDriver` declara tres métodos abstractos —`createParameterHandler(mappedStatement, parameterObject, boundSql)`, `createSqlSource(configuration, XNode, parameterType)` y `createSqlSource(configuration, String, parameterType)`— y dos sobrecargas `default` que añaden un `ParamNameResolver` y que, por defecto, lo ignoran y delegan en la versión de tres argumentos.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/LanguageDriver.java`

`LanguageDriverRegistry` guarda un `HashMap` de clase → instancia:

- `register(Class)`: con `null` lanza `IllegalArgumentException("null is not a valid Language Driver")`; si la clase no estaba, la instancia con su constructor sin argumentos (`getDeclaredConstructor().newInstance()`); cualquier fallo se envuelve en `ScriptingException("Failed to load language driver for " + cls.getName())`.
- `register(LanguageDriver instance)`: mismo rechazo de `null`; solo guarda la instancia si su clase no estaba ya registrada (no sustituye).
- `setDefaultDriverClass(cls)` registra la clase y la marca como driver por defecto; `getDefaultDriver()` devuelve su instancia.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/LanguageDriverRegistry.java`

`Configuration` fija `XMLLanguageDriver` como driver por defecto y registra además `RawLanguageDriver`; sus alias de tipo son `XML` y `RAW`. `setDefaultScriptingLanguage(null)` vuelve a `XMLLanguageDriver`, y `getLanguageDriver(null)` devuelve el driver por defecto (con una clase no nula la registra bajo demanda).
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

`XMLLanguageDriver.createParameterHandler` devuelve siempre un `DefaultParameterHandler` (véase [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md))).
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLLanguageDriver.java`

## Cómo se decide si un SQL es dinámico

### Desde un nodo XML (`XMLScriptBuilder`)

`parseScriptNode()` llama a `parseDynamicTags(context)` y, según el flag `isDynamic`, crea `new DynamicSqlSource(configuration, rootSqlNode)` o `new RawSqlSource(configuration, rootSqlNode, parameterType, paramNameResolver)`. `parseDynamicTags` recorre **todos** los hijos DOM del nodo:

| Hijo | Resultado | ¿Marca dinámico? |
|---|---|---|
| Texto o CDATA cuyo `trim()` es vacío | `EmptySqlNode` (clase interna que añade los espacios tal cual; se cachea por contenido en un mapa estático `emptyNodeCache`) | No |
| Texto o CDATA con al menos un `${...}` | `TextSqlNode` | Sí |
| Texto o CDATA sin `${...}` | `StaticTextSqlNode` | No |
| Elemento con handler registrado | El handler añade su nodo | Sí, siempre |
| Elemento sin handler | `BuilderException("Unknown element <" + nodeName + "> in SQL statement.")` | — |

Los nombres de elemento reconocidos son exactamente nueve: `trim`, `where`, `set`, `foreach`, `if`, `choose`, `when`, `otherwise`, `bind`. `if` y `when` comparten la misma clase de handler (`IfHandler`). Cualquier elemento, incluido un `<bind>` aislado, convierte el statement en dinámico.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLScriptBuilder.java`

"Contiene `${...}`" lo decide `TextSqlNode.isDynamic()`: pasa el texto por un `GenericTokenParser("${", "}", ...)` con un handler que solo levanta un flag. Por tanto un `\${` escapado, o un `${` sin `}` de cierre, no cuentan (véase [[parseo-de-tokens-y-xpath|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md))).
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/TextSqlNode.java`

El texto se obtiene con `child.getStringBody("")`, que ya viene con las variables de configuración sustituidas por `PropertyParser`; un `${clave}` definido en las variables desaparece antes de esta comprobación y solo los `${...}` no resueltos cuentan como dinámicos.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/XNode.java`

### Desde una cadena (anotaciones, providers)

`XMLLanguageDriver.createSqlSource(configuration, String script, parameterType, paramNameResolver)`:

1. Si `script.startsWith("<script>")`, crea un `XPathParser(script, false, configuration.getVariables(), new XMLMapperEntityResolver())`, evalúa `/script` y sigue el camino XML anterior. La comprobación es literal: sin espacios previos.
2. Si no, aplica `PropertyParser.parse(script, configuration.getVariables())`, envuelve el resultado en un `TextSqlNode` y, si `isDynamic()`, devuelve `new DynamicSqlSource(configuration, textSqlNode)`; en caso contrario `new RawSqlSource(configuration, script, parameterType, paramNameResolver)`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLLanguageDriver.java`

En ambos caminos el `DynamicSqlSource` se construye con el constructor de dos argumentos, de modo que su `paramNameResolver` queda a `null`; el resolver solo llega a `RawSqlSource`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLScriptBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/DynamicSqlSource.java`

### RawLanguageDriver

`RawLanguageDriver` sobrescribe `createSqlSource(configuration, XNode, parameterType)` (tres argumentos) y `createSqlSource(configuration, String, parameterType, paramNameResolver)` (cuatro argumentos): llama a `super` y después exige que la clase del resultado sea exactamente `RawSqlSource`; si no, lanza `BuilderException("Dynamic content is not allowed when using RAW language")`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/RawLanguageDriver.java`

Detalle observable: **no** sobrescribe la variante `XNode` de cuatro argumentos, que es la que invoca `XMLStatementBuilder` para el statement principal (`langDriver.createSqlSource(configuration, context, parameterTypeClass, paramNameResolver)`). Esa llamada resuelve directamente en `XMLLanguageDriver` y no pasa por `checkIsNotDynamic`; la comprobación solo se ejecuta en la variante `XNode` de tres argumentos (usada por `XMLStatementBuilder` para los `<selectKey>`) y en la de cadena.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/RawLanguageDriver.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/xml/XMLStatementBuilder.java`

## SqlSource estático y dinámico

**`RawSqlSource`** hace todo el trabajo en el constructor y después solo delega `getBoundSql` en el `SqlSource` interno:

- Constructor con `SqlNode`: crea `new DynamicContext(configuration, parameterType, paramNameResolver)` (sin objeto de parámetro), aplica el nodo raíz y construye el resultado con `SqlSourceBuilder.buildSqlSource(configuration, sql, context.getParameterMappings())`.
- Constructor con `String`: si `parameterType` es `null` usa `Object.class`; pasa el SQL por un `GenericTokenParser("#{", "}", ParameterMappingTokenHandler)` y construye igual.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/RawSqlSource.java`

**`DynamicSqlSource.getBoundSql(parameterObject)`** repite en cada ejecución:

1. `new DynamicContext(configuration, parameterObject, null, paramNameResolver, true)` — `parameterType` a `null` y `paramExists` a `true`.
2. `rootSqlNode.apply(context)`.
3. `SqlSourceBuilder.buildSqlSource(configuration, context.getSql(), context.getParameterMappings())` y `getBoundSql(parameterObject)` sobre el resultado.
4. Copia **todos** los bindings del contexto al `BoundSql` como parámetros adicionales (`setAdditionalParameter`), lo que incluye `_parameter`, `_databaseId` y cualquier variable creada con `<bind>`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/DynamicSqlSource.java`

`SqlSourceBuilder.buildSqlSource` devuelve un `StaticSqlSource`; si `configuration.isShrinkWhitespacesInSql()` es `true`, antes colapsa el SQL con `replaceAll("\\s+", " ").trim()`. El campo `shrinkWhitespacesInSql` de `Configuration` no tiene inicializador (vale `false`).
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/SqlSourceBuilder.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

## DynamicContext

### Constantes y acumulación del SQL

| Constante | Valor | Contenido del binding |
|---|---|---|
| `PARAMETER_OBJECT_KEY` | `"_parameter"` | El objeto de parámetro (puede ser `null`) |
| `DATABASE_ID_KEY` | `"_databaseId"` | `configuration.getDatabaseId()` |

El SQL se acumula en un `StringJoiner(" ")`: cada llamada a `appendSql` añade un fragmento y los fragmentos quedan **separados por un espacio**; `getSql()` devuelve el resultado con `trim()`. `bind(name, value)` es un `put` en el mapa de bindings.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/DynamicContext.java`

### Resolución de nombres (ContextMap y ContextAccessor)

Los bindings son un `ContextMap` (subclase de `HashMap<String, Object>`). Al construir el contexto:

- Si el parámetro es `null` o es un `Map`: `new ContextMap(null, false)`.
- En otro caso: `new ContextMap(metaObject, existsTypeHandler)`, donde `existsTypeHandler` es `typeHandlerRegistry.hasTypeHandler(parameterObject.getClass())`.

`ContextMap.get(key)` busca en este orden:

1. Si la clave está en el propio mapa, devuelve ese valor.
2. Si no hay `MetaObject` del parámetro, devuelve `null`.
3. Si el parámetro tiene `TypeHandler` (`fallbackParameterObject`) y no tiene getter con ese nombre, devuelve **el propio objeto de parámetro** (así cualquier nombre resuelve a un parámetro simple).
4. En otro caso, `parameterMetaObject.getValue(key)` (sin modificar el mapa).

En un bloque estático se registra `ContextAccessor` como `PropertyAccessor` de OGNL para `ContextMap`. Su `getProperty` devuelve `map.get(name)` si la clave existe o el resultado no es `null`; si no, y `_parameter` es un `Map`, devuelve `((Map) parameterObject).get(name)`; en último caso `null`. Es lo que permite referenciar directamente las claves de un parámetro `Map`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/DynamicContext.java`

## `${}` frente a `#{}`

| | `${expr}` | `#{prop}` |
|---|---|---|
| Quién lo procesa | `TextSqlNode.apply`, con `GenericTokenParser("${", "}", BindingTokenParser)` | `DynamicContext.parseParam`, con `GenericTokenParser("#{", "}", ParameterMappingTokenHandler)` |
| Resultado en el SQL | El valor de la expresión OGNL como texto (`String.valueOf(value)`); `null` se convierte en `""` | Un `?`, y se añade un `ParameterMapping` a la lista |
| Efecto sobre estático/dinámico | Hace dinámico el statement | Ninguno |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/TextSqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/DynamicContext.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterMappingTokenHandler.java`

Detalles de `${}` (`BindingTokenParser.handleToken`): antes de evaluar, lee `_parameter`; si es `null` hace `bindings.put("value", null)`; si su clase es un tipo simple según `SimpleTypeRegistry.isSimpleType`, hace `bindings.put("value", parameter)`. Después evalúa el contenido con `OgnlCache.getValue(content, bindings)`. Por eso `${value}` funciona con un parámetro simple.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/TextSqlNode.java`

Orden de aplicación: `TextSqlNode.apply` hace `context.appendSql(context.parseParam(parser.parse(text)))`, es decir, primero sustituye los `${}` y **después** pasa el texto resultante por el parser de `#{}`. Si el valor inyectado por un `${}` contiene a su vez un `#{...}`, ese texto se procesa como parámetro. `StaticTextSqlNode.apply` solo hace `context.appendSql(context.parseParam(text))`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/TextSqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/StaticTextSqlNode.java`

El parser de `#{}` del contexto se crea de forma perezosa (`initTokenParser`) con el objeto de parámetro, el tipo, los bindings y el flag `paramExists`. Cuando `paramExists` es `true` (caso `DynamicSqlSource`) y el modo no es `OUT`, `ParameterMappingTokenHandler` **captura el valor en el propio `ParameterMapping`** en el momento de procesar el token, con este orden: si los bindings tienen getter para el primer segmento de la propiedad, `metaParameters.getValue(property)`; si el parámetro es `null`, `null`; si el parámetro tiene `TypeHandler`, el parámetro entero; si no, `MetaObject.getValue(property)` sobre el parámetro.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/DynamicContext.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterMappingTokenHandler.java`

## Los SqlNode

| Nodo | Etiqueta | `apply` | Devuelve |
|---|---|---|---|
| `MixedSqlNode` | (contenedor; también `<otherwise>`) | Aplica todos los hijos en orden | `true` |
| `StaticTextSqlNode` | texto sin `${}` | Añade el texto tras procesar `#{}` | `true` |
| `TextSqlNode` | texto con `${}` | Sustituye `${}`, procesa `#{}` y añade | `true` |
| `IfSqlNode` | `<if>`, `<when>` | Si `evaluateBoolean(test, bindings)`, aplica el contenido | resultado del test |
| `ChooseSqlNode` | `<choose>` | Primer `when` cuyo `apply` devuelve `true`; si ninguno, el `otherwise` | `true` si aplicó algo, `false` si no |
| `TrimSqlNode` | `<trim>` | Recorta/añade prefijos y sufijos | resultado del contenido |
| `WhereSqlNode` | `<where>` | `TrimSqlNode` preconfigurado | ídem |
| `SetSqlNode` | `<set>` | `TrimSqlNode` preconfigurado | ídem |
| `ForEachSqlNode` | `<foreach>` | Itera la colección | `true` |
| `VarDeclSqlNode` | `<bind>` | Evalúa la expresión y la liga a un nombre | `true` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/MixedSqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/IfSqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/ChooseSqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/VarDeclSqlNode.java`

Atributos XML que lee cada handler de `XMLScriptBuilder`:

| Etiqueta | Atributos |
|---|---|
| `if`, `when` | `test` |
| `trim` | `prefix`, `prefixOverrides`, `suffix`, `suffixOverrides` |
| `foreach` | `collection`, `nullable` (Boolean, puede faltar), `item`, `index`, `open`, `close`, `separator` |
| `bind` | `name`, `value` |
| `where`, `set`, `choose`, `otherwise` | ninguno |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLScriptBuilder.java`

### choose / when / otherwise

`ChooseHandler` recorre solo los hijos **elemento** del `<choose>`: los que resuelven a `IfHandler` van a la lista de condiciones, los que resuelven a `OtherwiseHandler` a la lista por defecto, y cualquier otro lanza `BuilderException("Unknown element <" + nodeName + "> in SQL statement.")`. Más de un `<otherwise>` lanza `BuilderException("Too many default (otherwise) elements in choose statement.")`; con cero, el nodo por defecto es `null`.

Consecuencias de cómo está escrito:

- Como `if` y `when` usan la misma clase `IfHandler`, un `<if>` hijo directo de `<choose>` se acepta y se trata como un `<when>`.
- `when` y `otherwise` están en el mapa general de handlers, así que `parseDynamicTags` los acepta también fuera de un `<choose>`: `<when>` se comporta como `<if>` y `<otherwise>` como un bloque incondicional (`MixedSqlNode`).
- El texto suelto entre los `<when>` se ignora (solo se miran elementos).

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLScriptBuilder.java`

### trim, where y set

| Nodo | `prefix` | `prefixesToOverride` | `suffix` | `suffixesToOverride` |
|---|---|---|---|---|
| `WhereSqlNode` | `"WHERE"` | `"AND "`, `"OR "`, `"AND\n"`, `"OR\n"`, `"AND\r"`, `"OR\r"`, `"AND\t"`, `"OR\t"` | `null` | `null` |
| `SetSqlNode` | `"SET"` | `","` | `null` | `","` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/WhereSqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/SetSqlNode.java`

Es decir, `<where>` elimina un `AND`/`OR` inicial seguido de espacio, salto de línea, retorno de carro o tabulador, y `<set>` elimina una coma inicial y una coma final.

Mecánica de `TrimSqlNode`:

- Los atributos `prefixOverrides`/`suffixOverrides` se parten por `|` (`split("\\|")`), se descartan las piezas vacías y cada pieza se pasa a mayúsculas con `Locale.ENGLISH`. No se hace `trim` de las piezas: los espacios forman parte del patrón. Un atributo ausente da una lista vacía.
- El contenido se aplica sobre un `FilteredDynamicContext` que acumula en un buffer propio (separando fragmentos con un espacio) en vez de escribir en el contexto real.
- `applyAll()`: hace `trim()` del buffer y calcula su versión en mayúsculas. **Solo si no está vacío** aplica prefijo y sufijo. Después añade el buffer al contexto real (también cuando está vacío).
- Prefijo: se toma el **primer** elemento de `prefixesToOverride` con el que empieza el SQL en mayúsculas y se borran `toRemove.trim().length()` caracteres desde el inicio; luego, si `prefix` no es `null`, se inserta `prefix + " "` al principio.
- Sufijo: se toma el primer elemento con el que termina el SQL en mayúsculas (comparando tanto `toRemove` como `toRemove.trim()`) y se borran `toRemove.trim().length()` caracteres del final; luego, si `suffix` no es `null`, se añade `" " + suffix`.
- La comparación es insensible a mayúsculas (se compara contra el SQL en mayúsculas), pero el borrado se hace sobre el SQL original.
- `bind` dentro de un `<trim>` se propaga al contexto delegado.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/TrimSqlNode.java`

### foreach

`ForEachSqlNode.apply`:

1. Evalúa `collection` con `evaluateIterable(expr, bindings, nullable)`. El flag `nullable` es el atributo de la etiqueta si está presente y, si no, `configuration.isNullableOnForEach()` (campo sin inicializador en `Configuration`: `false`).
2. Si el iterable es `null` o no tiene elementos, devuelve `true` **sin emitir nada** (ni `open` ni `close`).
3. Emite `open` (si no es `null`).
4. Por cada elemento crea un `PrefixedContext` con prefijo `""` si aún no se ha emitido nada o `separator` es `null`, y con prefijo `separator` en otro caso. Si el elemento es un `Map.Entry`, liga `index` → clave y `item` → valor; si no, `index` → contador entero desde 0 y `item` → el elemento. `index` e `item` solo se ligan si el atributo correspondiente no es `null`.
5. Emite `close` (si no es `null`).

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/ForEachSqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/session/Configuration.java`

Comportamiento de `PrefixedContext`:

- El separador se emite justo antes del primer fragmento **no vacío** (`sql != null && sql.trim().length() > 0`) de cada iteración. La variable `first` solo pasa a `false` cuando una iteración ha emitido realmente algo, así que las iteraciones que no generan SQL no producen separadores huérfanos al principio.
- Al crearse copia los bindings del contexto exterior (`putAll`).
- `bind(name, value)` liga en el contexto de la iteración y lo propaga al contexto exterior **salvo** que `name` coincida con `item` o con `index`: las variables del bucle no escapan del `<foreach>`, pero un `<bind>` interior sí.

**Nombres de variables generadas:** en este código `ForEachSqlNode` no genera nombres sintéticos ni reescribe los `#{item}` del contenido (no existe ningún prefijo del tipo `__frch_` en el árbol de fuentes). Las variables se ligan con el nombre literal de `item`/`index` en el contexto de cada iteración, y el valor de cada `#{...}` se captura en su `ParameterMapping` en el momento del parseo, como se describe en la sección de `#{}`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/ForEachSqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/builder/ParameterMappingTokenHandler.java`

### bind

`VarDeclSqlNode.apply` evalúa `value` con `OgnlCache.getValue(expression, context.getBindings())` y llama a `context.bind(name, value)`. No emite SQL.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/VarDeclSqlNode.java`

## Evaluación de expresiones (OGNL)

### Reglas booleanas — `ExpressionEvaluator.evaluateBoolean`

| Valor de la expresión | Resultado |
|---|---|
| `Boolean` | El propio valor |
| `Number` | `new BigDecimal(String.valueOf(value)).compareTo(BigDecimal.ZERO) != 0` (cero es `false`) |
| Cualquier otro | `value != null` |

Con estas reglas una cadena vacía, o la cadena `"false"`, evalúan a `true` (no son `null`).

### Reglas de iterables — `ExpressionEvaluator.evaluateIterable(expression, parameterObject, nullable)`

| Valor | Resultado |
|---|---|
| `null` con `nullable == true` | `null` |
| `null` con `nullable == false` | `BuilderException("The expression '" + expression + "' evaluated to a null value.")` |
| `Iterable` | El propio valor |
| Array (también de primitivos) | Se copia elemento a elemento a un `ArrayList` con `java.lang.reflect.Array` |
| `Map` | `entrySet()` |
| Otro | `BuilderException("Error evaluating expression '" + expression + "'.  Return value (" + value + ") was not iterable.")` |

La sobrecarga de dos argumentos está `@Deprecated` y equivale a `nullable = false`. La clase expone un singleton `ExpressionEvaluator.INSTANCE`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/ExpressionEvaluator.java`

### Infraestructura OGNL

- `OgnlCache.getValue(expression, root)` crea un contexto con `Ognl.createDefaultContext(root, MEMBER_ACCESS, CLASS_RESOLVER, null)` y evalúa la expresión ya parseada. Las expresiones parseadas se guardan en un `ConcurrentHashMap` estático indexado por el texto de la expresión, sin límite de tamaño ni expiración. Cualquier `OgnlException` se convierte en `BuilderException("Error evaluating expression '" + expression + "'. Cause: " + e)`.
  `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/OgnlCache.java`
- `OgnlClassResolver` extiende `DefaultClassResolver` y carga clases con `Resources.classForName(className)` en lugar de `Class.forName`.
  `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/OgnlClassResolver.java`
- `OgnlMemberAccess` (visibilidad de paquete): `isAccessible` devuelve el valor de `Reflector.canControlMemberAccessible()` calculado en el constructor. `setup` hace `setAccessible(true)` sobre miembros que no son accesibles y devuelve `Boolean.FALSE` en ese caso; `restore` está vacío a propósito (el comentario indica que revertir el flag no es seguro entre hilos).
  `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/OgnlMemberAccess.java`

## Casos límite a recordar

- Un statement con solo `#{}` es estático: los `ParameterMapping` se calculan una vez al arrancar.
- `<foreach>` sobre colección vacía no emite nada; sobre `null` lanza `BuilderException` salvo `nullable="true"` o `nullableOnForEach` activo.
- `<where>` y `<set>` con contenido vacío no emiten `WHERE` ni `SET`.
- Los fragmentos se unen con espacios, así que `open`, `separator` y `close` quedan rodeados de espacios en el SQL final (salvo que se active `shrinkWhitespacesInSql`, que solo colapsa espacios repetidos).

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/DynamicContext.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/TrimSqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/ForEachSqlNode.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión de conjunto; dónde encaja el `SqlSource` en la ejecución
- [[parseo-de-tokens-y-xpath|Parseo de tokens, propiedades y XPath]] ([Parseo de tokens, propiedades y XPath](../concepts/parseo-de-tokens-y-xpath.md)) — `GenericTokenParser`, `PropertyParser` y `XNode`, sobre los que se apoya todo este paquete
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — `DefaultParameterHandler`, que consume los `ParameterMapping` generados aquí
- [[modelo-de-mapeo|Modelo de mapeo (MappedStatement, ResultMap, BoundSql)]] ([Modelo de mapeo (MappedStatement, ResultMap, BoundSql)](../concepts/modelo-de-mapeo.md)) — `SqlSource`, `BoundSql` y `ParameterMapping`
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — `XMLStatementBuilder`, que invoca al `LanguageDriver`
- [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) — camino de cadena y `<script>` en anotaciones
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — `nullableOnForEach`, `shrinkWhitespacesInSql`, lenguaje por defecto
- [[utilidades-jdbc|Utilidades JDBC (SQL, ScriptRunner, SqlRunner)]] ([Utilidades JDBC (SQL, ScriptRunner, SqlRunner)](../concepts/utilidades-jdbc.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: `src/main/java/org/apache/ibatis/scripting/LanguageDriver.java`, `scripting/LanguageDriverRegistry.java`, `scripting/ScriptingException.java`, `scripting/defaults/RawSqlSource.java`, `scripting/defaults/RawLanguageDriver.java`, `scripting/xmltags/XMLLanguageDriver.java`, `scripting/xmltags/XMLScriptBuilder.java`, `scripting/xmltags/DynamicContext.java`, `scripting/xmltags/DynamicSqlSource.java`, `scripting/xmltags/SqlNode.java`, `scripting/xmltags/MixedSqlNode.java`, `scripting/xmltags/StaticTextSqlNode.java`, `scripting/xmltags/TextSqlNode.java`, `scripting/xmltags/IfSqlNode.java`, `scripting/xmltags/ChooseSqlNode.java`, `scripting/xmltags/TrimSqlNode.java`, `scripting/xmltags/WhereSqlNode.java`, `scripting/xmltags/SetSqlNode.java`, `scripting/xmltags/ForEachSqlNode.java`, `scripting/xmltags/VarDeclSqlNode.java`, `scripting/xmltags/ExpressionEvaluator.java`, `scripting/xmltags/OgnlCache.java`, `scripting/xmltags/OgnlClassResolver.java`, `scripting/xmltags/OgnlMemberAccess.java`; de apoyo: `builder/ParameterMappingTokenHandler.java`, `builder/SqlSourceBuilder.java`, `builder/xml/XMLStatementBuilder.java`, `parsing/XNode.java`, `session/Configuration.java` (solo las líneas de lenguaje de scripting, `nullableOnForEach` y `shrinkWhitespacesInSql`)
