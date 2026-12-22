---
title: "Parseo de tokens, propiedades y XPath"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, parsing, xpath, placeholders, token-parser, xml]
aliases: [GenericTokenParser, PropertyParser, TokenHandler, XPathParser, XNode, ParsingException, placeholders, enable-default-value]
confidence: medium-high
volatility: warm
summary: "El paquete parsing aporta las utilidades de bajo nivel sobre las que se construye toda la lectura de XML y SQL: GenericTokenParser (búsqueda de tokens con apertura/cierre y escapes con barra invertida), PropertyParser (sustitución de ${clave} con valor por defecto opcional), y XPathParser/XNode (DOM + XPath con sustitución de variables en atributos y cuerpos)."
---

# Parseo de tokens, propiedades y XPath

> `org.apache.ibatis.parsing` es un paquete pequeño (seis clases) del que dependen los builders de XML y el SQL dinámico. Resuelve tres problemas: localizar tokens delimitados (`${...}`, `#{...}`) en un texto y delegar su sustitución, sustituir placeholders por propiedades de configuración, y navegar documentos XML con XPath obteniendo nodos (`XNode`) cuyos atributos y cuerpo ya tienen las variables resueltas.

## Mapa del paquete

| Clase | Tipo | Papel |
|---|---|---|
| `TokenHandler` | interfaz | Un método: `String handleToken(String content)` |
| `GenericTokenParser` | clase | Busca tokens `apertura…cierre` y sustituye cada uno por lo que devuelve el handler |
| `PropertyParser` | clase estática | Sustituye `${clave}` usando un `Properties` |
| `XPathParser` | clase | Construye el `Document` DOM y evalúa expresiones XPath |
| `XNode` | clase | Envoltorio inmutable de un `org.w3c.dom.Node` con getters tipados |
| `ParsingException` | excepción | Subclase de `PersistenceException` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/TokenHandler.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/ParsingException.java`

## GenericTokenParser

Se construye con `(openToken, closeToken, handler)` y tiene un único método público, `parse(String text)`. Usos dentro del repositorio:

| Apertura / cierre | Handler | Dónde |
|---|---|---|
| `${` / `}` | `VariableTokenHandler` | `PropertyParser.parse` |
| `${` / `}` | `BindingTokenParser`, `DynamicCheckerTokenParser` | `TextSqlNode` |
| `#{` / `}` | `ParameterMappingTokenHandler` | `DynamicContext`, `RawSqlSource` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/PropertyParser.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/TextSqlNode.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/DynamicContext.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/defaults/RawSqlSource.java`

### Algoritmo de `parse`

1. Si `text` es `null` o vacío devuelve `""` (nunca `null`).
2. Si el texto no contiene el token de apertura, devuelve el texto tal cual (misma instancia).
3. En bucle, para cada aparición del token de apertura a partir del `offset` actual:
   - **Apertura escapada** (`start > 0` y el carácter anterior es `\`): se copia el texto previo **sin la barra**, se añade el token de apertura literal y se continúa. El handler no se invoca.
   - **Apertura normal**: se copia el texto previo y se busca el token de cierre desde el final de la apertura.
     - Si el cierre encontrado está precedido por `\` (y no está pegado a la apertura), es un **cierre escapado**: se añade a la expresión el contenido sin la barra más el token de cierre literal y se sigue buscando el siguiente cierre.
     - Si no hay cierre, se copia el resto del texto **desde la apertura incluida**, sin modificar, y se termina.
     - Si hay cierre, se añade `handler.handleToken(expresión)` y se avanza tras el cierre.
4. Al salir del bucle se copia el texto restante.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/GenericTokenParser.java`

### Tratamiento de escapes y casos límite

| Entrada (con tokens `${` y `}`) | Efecto |
|---|---|
| `\${x}` | Sale `${x}` literal; se elimina la barra y no se llama al handler |
| `${a\}b}` | Una sola llamada al handler con la expresión `a}b` |
| `${}` | Llamada al handler con expresión vacía (la condición `end <= offset` impide mirar el carácter anterior) |
| `${x` (sin cierre) | Se deja tal cual, sin llamar al handler |
| `${a${b}}` | No hay anidamiento: el primer `}` cierra; el handler recibe `a${b` y el último `}` queda como texto |
| `${x}` en la posición 0 | Nunca se considera escapado (la comprobación exige `start > 0`) |

Otros detalles derivados del código:

- La detección de escape mira **solo el carácter inmediatamente anterior**; no existe forma de escapar la propia barra invertida (`\\${x}` se trata como apertura escapada y conserva una barra).
- El resultado del handler se añade con `StringBuilder.append`, por lo que un handler que devuelva `null` inserta el texto `null`.
- El texto devuelto por el handler no se vuelve a analizar: la sustitución es de una sola pasada.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/GenericTokenParser.java`

## PropertyParser

`PropertyParser.parse(String string, Properties variables)` crea un `VariableTokenHandler` y un `GenericTokenParser("${", "}", handler)` en cada llamada. La clase no es instanciable (constructor privado).

### Claves especiales y valores por defecto

Las dos claves se leen **del mismo `Properties` de variables** que se usa para sustituir (no de propiedades del sistema), una vez por llamada a `parse`:

| Constante | Clave completa | Valor por defecto | Efecto |
|---|---|---|---|
| `KEY_ENABLE_DEFAULT_VALUE` | `org.apache.ibatis.parsing.PropertyParser.enable-default-value` | `"false"` | Activa la sintaxis `${clave:valorPorDefecto}`; se interpreta con `Boolean.parseBoolean` |
| `KEY_DEFAULT_VALUE_SEPARATOR` | `org.apache.ibatis.parsing.PropertyParser.default-value-separator` | `":"` | Separador entre clave y valor por defecto |

El prefijo común es la constante privada `KEY_PREFIX = "org.apache.ibatis.parsing.PropertyParser."`. Si `variables` es `null` se usan directamente los valores por defecto.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/PropertyParser.java`

### Resolución de un placeholder (`handleToken`)

1. Si `variables` es `null`: devuelve `"${" + content + "}"` (el placeholder queda intacto).
2. Si los valores por defecto están activados: busca la **primera** aparición del separador (`indexOf`). Si existe, la clave es lo anterior y el valor por defecto lo posterior, y devuelve `variables.getProperty(key, defaultValue)`. Si no hay separador, sigue al paso 3 con el contenido entero como clave.
3. Si `variables.containsKey(key)`: devuelve `variables.getProperty(key)`.
4. En otro caso devuelve `"${" + content + "}"`.

Consecuencias:

- Un placeholder sin definir **no produce error**: sobrevive en el texto. En el cuerpo de un statement eso es justo lo que después se interpreta como `${}` de SQL dinámico (véase [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md))).
- Con los valores por defecto desactivados (el caso por defecto), `${a:b}` busca literalmente la clave `a:b`.
- La clave y el valor por defecto no se recortan (`substring` directo): los espacios cuentan.
- Un placeholder escapado en la entrada (`\${x}`) sale como `${x}` sin barra, por el comportamiento de `GenericTokenParser`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/PropertyParser.java`

## XPathParser

### Constructores

Hay 16 constructores: cuatro orígenes (`String xml`, `Reader`, `InputStream`, `Document`) por cuatro combinaciones de argumentos opcionales.

| Argumentos adicionales | `validation` | `variables` | `entityResolver` |
|---|---|---|---|
| ninguno | `false` | `null` | `null` |
| `boolean validation` | el dado | `null` | `null` |
| `validation, Properties variables` | el dado | las dadas | `null` |
| `validation, variables, EntityResolver entityResolver` | el dado | las dadas | el dado |

Todos llaman primero a `commonConstructor` (que guarda los tres valores y crea el `XPath` con `XPathFactory.newInstance().newXPath()`) y después crean el documento; con origen `Document` se usa el documento recibido sin reparsear. `setVariables(Properties)` permite cambiar las variables después.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/XPathParser.java`

### Configuración del `DocumentBuilderFactory`

| Ajuste | Valor |
|---|---|
| `setFeature(XMLConstants.FEATURE_SECURE_PROCESSING, …)` | `true` |
| `setValidating` | el flag `validation` |
| `setNamespaceAware` | `false` |
| `setIgnoringComments` | `true` |
| `setIgnoringElementContentWhitespace` | `false` |
| `setCoalescing` | `false` |
| `setExpandEntityReferences` | `false` |

El `DocumentBuilder` recibe el `entityResolver` (puede ser `null`) y un `ErrorHandler` que **relanza** los `error` y `fatalError` e ignora los `warning`. Cualquier excepción al crear el documento se envuelve en `BuilderException("Error creating document instance.  Cause: " + e)`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/XPathParser.java`

### Métodos de evaluación

Cada método tiene dos variantes: `evalX(expression)` (raíz = el documento) y `evalX(Object root, expression)`.

| Método | Cómo obtiene el valor | ¿Sustituye variables? |
|---|---|---|
| `evalString` | `XPathConstants.STRING` y después `PropertyParser.parse(result, variables)` | Sí |
| `evalBoolean` | `XPathConstants.BOOLEAN` | No |
| `evalShort`, `evalInteger`, `evalLong`, `evalFloat` | `valueOf(evalString(...))` del tipo correspondiente | Sí (vía `evalString`) |
| `evalDouble` | `XPathConstants.NUMBER` directamente | No |
| `evalNodes` | `XPathConstants.NODESET` → `List<XNode>` (lista vacía si no hay coincidencias) | En cada `XNode` |
| `evalNode` | `XPathConstants.NODE` → `XNode`, o `null` si no hay nodo | En el `XNode` |

Cualquier excepción de la evaluación XPath se envuelve en `BuilderException("Error evaluating XPath.  Cause: " + e)`. Nótese la asimetría: `evalDouble` es el único método numérico que no pasa por `evalString`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/XPathParser.java`

## XNode

`XNode(XPathParser xpathParser, Node node, Properties variables)` calcula **en el constructor** y guarda en campos `final`: el nombre (`node.getNodeName()`), los atributos y el cuerpo. La sustitución de variables ocurre por tanto una sola vez, al crear el nodo.

### Atributos y cuerpo

- **Atributos** (`parseAttributes`): cada valor de atributo pasa por `PropertyParser.parse(valor, variables)` y se guarda en un `Properties`.
- **Cuerpo** (`parseBody`): si el propio nodo es texto o CDATA, su contenido; si no, el contenido del **primer hijo** que sea `TEXT_NODE` o `CDATA_SECTION_NODE`. No se concatenan varios fragmentos: si el elemento mezcla texto y subelementos, el cuerpo es solo el primer trozo de texto. El contenido pasa por `PropertyParser.parse`. Si no hay ningún hijo de texto, el cuerpo es `null`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/XNode.java`

### Getters tipados

| Familia | Métodos | Conversión | Si falta |
|---|---|---|---|
| Cuerpo | `getStringBody`, `getBooleanBody`, `getIntBody`, `getLongBody`, `getDoubleBody`, `getFloatBody` | `Boolean.valueOf`, `Integer.valueOf`, `Long.valueOf`, `Double.valueOf`, `Float.valueOf` | Devuelve `def` (o `null` en la variante sin argumento) |
| Atributo | `getStringAttribute`, `getBooleanAttribute`, `getIntAttribute`, `getLongAttribute`, `getDoubleAttribute`, `getFloatAttribute` | las mismas | Devuelve `def` (o `null`) |
| Atributo enum | `getEnumAttribute(enumType, name[, def])` | `Enum.valueOf(enumType, value)` | Devuelve `def` (o `null`) |

`getStringAttribute` tiene además una variante con `Supplier<String>` cuyo valor por defecto solo se calcula si el atributo falta. "Falta" significa que el valor es `null`; un atributo presente pero vacío no dispara el valor por defecto. `getBooleanAttribute` usa `Boolean.valueOf`, de modo que cualquier texto distinto de `true` (sin distinguir mayúsculas) es `false`.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/XNode.java`

### Navegación

| Método | Comportamiento |
|---|---|
| `getNode()`, `getName()` | El `Node` DOM subyacente y su nombre |
| `newXNode(Node)` | Nuevo `XNode` con el mismo parser y variables |
| `getParent()` | `XNode` del padre, o `null` si el padre no es un `Element` |
| `getChildren()` | Solo los hijos de tipo `ELEMENT_NODE` (texto y comentarios excluidos) |
| `getChildrenAsProperties()` | `Properties` con los atributos `name`/`value` de cada hijo; se omiten los hijos a los que les falte alguno de los dos |
| `evalString`, `evalBoolean`, `evalDouble`, `evalNodes`, `evalNode` | Delegan en el `XPathParser` usando este nodo como raíz |
| `getPath()` | Nombres de los elementos ancestros unidos con `/`, desde la raíz hasta el nodo |
| `getValueBasedIdentifier()` | Identificador derivado de los ancestros (ver abajo) |
| `toString()` | Reserializa el nodo como XML con sangría de dos espacios |

`getValueBasedIdentifier()` recorre el nodo y sus ancestros y, para cada uno, toma el primer atributo presente entre `id`, `value` y `property` (en ese orden de preferencia). Si existe, sustituye los `.` por `_` y genera `nombre[valor]`; si no, solo `nombre`. Los tramos se unen con `_`, de la raíz al nodo (forma general: `raiz_hijo[valor]_nieto[valor]`).

`toString()` escribe ` />` cuando el nodo no tiene hijos, los atributos como `clave="valor"` (ya con variables sustituidas) y los textos con `trim()`, omitiendo los vacíos.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/XNode.java`

## Excepciones

`ParsingException` extiende `PersistenceException` y ofrece los cuatro constructores habituales (vacío, mensaje, mensaje + causa, causa). En el código de producción de este repositorio **ninguna clase la lanza ni la referencia**: los errores de `XPathParser` salen como `BuilderException` (del paquete `builder`), y `GenericTokenParser`/`PropertyParser` no lanzan excepciones propias.
`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/ParsingException.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/parsing/XPathParser.java`

## Quién usa este paquete

- `XMLLanguageDriver` crea un `XPathParser(script, false, configuration.getVariables(), new XMLMapperEntityResolver())` para los scripts de anotación que empiezan por `<script>`, y aplica `PropertyParser.parse` al resto.
  `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLLanguageDriver.java`
- `XMLScriptBuilder` recorre los hijos DOM de un `XNode` con `newXNode` y `getStringBody("")` para construir los `SqlNode`.
  `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/scripting/xmltags/XMLScriptBuilder.java`
- Los builders de configuración y de mappers trabajan íntegramente sobre `XPathParser`/`XNode`; véase [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)).

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — visión de conjunto; este paquete es la capa más baja del arranque
- [[sql-dinamico|SQL dinámico y lenguajes de scripting]] ([SQL dinámico y lenguajes de scripting](../concepts/sql-dinamico.md)) — principal consumidor de `GenericTokenParser` (`${}` y `#{}`)
- [[construccion-xml-de-la-configuracion|Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)]] ([Construcción desde XML (XMLConfigBuilder, XMLMapperBuilder)](../concepts/construccion-xml-de-la-configuracion.md)) — uso de `XPathParser` y `XNode` para leer la configuración y los mappers
- [[mappers-por-anotaciones|Mappers por anotaciones]] ([Mappers por anotaciones](../concepts/mappers-por-anotaciones.md)) — scripts `<script>` y sustitución de propiedades en anotaciones
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — de dónde salen las variables (`properties`) que se sustituyen

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados: `src/main/java/org/apache/ibatis/parsing/GenericTokenParser.java`, `parsing/PropertyParser.java`, `parsing/TokenHandler.java`, `parsing/ParsingException.java`, `parsing/XPathParser.java`, `parsing/XNode.java`; de apoyo: `scripting/xmltags/TextSqlNode.java`, `scripting/xmltags/DynamicContext.java`, `scripting/xmltags/XMLLanguageDriver.java`, `scripting/xmltags/XMLScriptBuilder.java`, `scripting/defaults/RawSqlSource.java`
