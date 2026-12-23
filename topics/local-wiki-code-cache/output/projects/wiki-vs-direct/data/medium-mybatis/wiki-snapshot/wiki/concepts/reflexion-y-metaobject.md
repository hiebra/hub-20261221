---
title: "Reflexión y MetaObject"
category: concept
sources:
  - raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, reflection, metaobject, reflector, object-factory, param-names]
aliases: [Reflector, ReflectorFactory, DefaultReflectorFactory, MetaClass, MetaObject, SystemMetaObject, PropertyTokenizer, PropertyNamer, PropertyCopier, ObjectWrapper, BeanWrapper, MapWrapper, CollectionWrapper, ObjectFactory, DefaultObjectFactory, Invoker, ParamNameResolver, TypeParameterResolver, ArrayUtil, ExceptionUtil]
confidence: medium-high
volatility: warm
summary: "El paquete reflection es la capa con la que MyBatis lee y escribe propiedades de objetos arbitrarios: Reflector cachea getters, setters y campos de una clase (resolviendo conflictos de sobrecarga), MetaClass y MetaObject navegan expresiones como a.b[0].c sobre beans, mapas y colecciones, DefaultObjectFactory instancia resultados y ParamNameResolver decide los nombres de los parámetros de un método mapper (param1.., arg0.., collection, list, array)."
---

# Reflexión y MetaObject

> `org.apache.ibatis.reflection` es la infraestructura de introspección de MyBatis. Todo acceso a propiedades (enlace de parámetros `#{a.b}`, asignación de columnas a propiedades de resultados, configuración de DataSources, OGNL sobre parámetros) pasa por aquí. Sus piezas son: `Reflector` (metadatos cacheados de una clase), `MetaClass` (navegación por tipos), `MetaObject` y los `ObjectWrapper` (navegación por instancias), `ObjectFactory` (creación de objetos), los `Invoker` (acceso uniforme a métodos y campos), `ParamNameResolver` (nombres de parámetros de mappers) y `TypeParameterResolver` (resolución de genéricos).

## Mapa del paquete

| Pieza | Papel | Cita |
|---|---|---|
| `Reflector` | Metadatos de una clase: invokers y tipos de lectura/escritura por nombre de propiedad | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java` |
| `ReflectorFactory` / `DefaultReflectorFactory` | Obtención (y caché) de `Reflector` por `Type` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/DefaultReflectorFactory.java` |
| `MetaClass` | Consultas sobre tipos con expresiones anidadas (`a.b.c`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/MetaClass.java` |
| `MetaObject` | Lectura/escritura de valores sobre una instancia, delegando en un `ObjectWrapper` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/MetaObject.java` |
| `SystemMetaObject` | Fábricas por defecto y `NULL_META_OBJECT` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/SystemMetaObject.java` |
| `property.*` | `PropertyTokenizer`, `PropertyNamer`, `PropertyCopier` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/property/PropertyTokenizer.java` |
| `wrapper.*` | `ObjectWrapper` y sus implementaciones Bean/Map/Collection | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/ObjectWrapper.java` |
| `factory.*` | `ObjectFactory` y `DefaultObjectFactory` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/factory/DefaultObjectFactory.java` |
| `invoker.*` | `Invoker` y sus cuatro implementaciones | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/Invoker.java` |
| `ParamNameResolver`, `ParamNameUtil` | Nombres de parámetros de métodos mapper | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java` |
| `TypeParameterResolver` | Resolución de variables de tipo genéricas | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/TypeParameterResolver.java` |
| `ArrayUtil`, `ExceptionUtil`, `Jdk`, `OptionalUtil`, `ReflectionException` | Utilidades | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ArrayUtil.java` |

## Reflector

### Construcción

El constructor `Reflector(Type type)` acepta una `Class` o un `ParameterizedType` (del que toma el tipo crudo como `clazz`, conservando el `type` completo para resolver genéricos). Pasos, en orden: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java`

1. `addDefaultConstructor`: guarda cualquier constructor **declarado** con cero parámetros (sea cual sea su visibilidad).
2. `getClassMethods`: reúne los métodos de la clase y de todas sus superclases (sin llegar a `Object`), usando `getDeclaredMethods()` para incluir los privados, más `getMethods()` de cada interfaz implementada. Descarta los métodos *bridge* y deduplica por una firma con forma `tipoRetorno#nombre:param1,param2`; como recorre de la subclase hacia arriba, ante la misma firma gana el método de la subclase.
3. Si la clase es un *record* (`Class.isRecord()` invocado mediante un `MethodHandle`, que es `null` en JDK sin soporte): `addRecordGetMethods` registra como propiedad de lectura **todo método sin parámetros, con el nombre del método tal cual**; no se registran setters ni campos.
4. Si no es record: `addGetMethods`, `addSetMethods`, `addFields`, en ese orden.
5. Calcula `readablePropertyNames` y `writablePropertyNames` y rellena `caseInsensitivePropertyMap` con cada nombre en mayúsculas (`toUpperCase(Locale.ENGLISH)`) → nombre real.

Un nombre de propiedad es válido (`isValidPropertyName`) si no empieza por `$`, no es `serialVersionUID` y no es `class`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java`

### Getters y resolución de conflictos

Son candidatos los métodos sin parámetros cuyo nombre cumple `PropertyNamer.isGetter`. Se agrupan por nombre de propiedad y `resolveGetterConflicts` elige un ganador comparando cada candidato con el ganador provisional: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java`

| Relación entre tipos de retorno | Resultado |
|---|---|
| Mismo tipo y **no** es `boolean` primitivo | Ambiguo (se detiene) |
| Mismo tipo `boolean` | Gana el candidato si su nombre empieza por `is`; si no, se mantiene el ganador |
| El tipo del candidato es supertipo del ganador | Se mantiene el ganador (el más específico) |
| El tipo del ganador es supertipo del candidato | Gana el candidato |
| Tipos no relacionados | Ambiguo (se detiene) |

La ambigüedad **no lanza nada al construir**: se registra un `AmbiguousMethodInvoker` cuyo `invoke` lanzará `ReflectionException` con el mensaje `Illegal overloaded getter method with ambiguous type for property '<prop>' in class '<clase>'. This breaks the JavaBeans specification and can cause unpredictable results.` solo cuando se intente leer la propiedad. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/AmbiguousMethodInvoker.java`

### Setters y resolución de conflictos

Son candidatos los métodos de un parámetro cuyo nombre cumple `PropertyNamer.isSetter`. Para cada propiedad, `resolveSetterConflicts` recorre los setters: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java`

1. Si el getter de la propiedad no es ambiguo y el tipo del parámetro es **exactamente** el tipo del getter, ese setter es el elegido y se deja de buscar.
2. Si no, y mientras no se haya declarado ambigüedad, se compara con el mejor hasta ahora mediante `pickBetterSetter`: gana el de tipo de parámetro más específico (si uno es asignable desde el otro). Si los tipos no están relacionados, se registra un `AmbiguousMethodInvoker` con mensaje `Ambiguous setters defined for property '<prop>' in class '<clase>' with types '<tipo1>' and '<tipo2>'.` y el mejor pasa a ser `null`.
3. Al final, si hay un elegido se registra con `addSetMethod` (lo que sobrescribe un posible invoker ambiguo registrado antes, p. ej. si un setter posterior coincide exactamente con el getter).

### Campos

`addFields` recorre los campos declarados de la clase y, recursivamente, de sus superclases: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java`

- Si no hay ya setter para ese nombre, añade un `SetFieldInvoker` salvo que el campo sea a la vez `final` **y** `static` (un campo solo `final` sí se registra como escribible).
- Si no hay ya getter para ese nombre, añade un `GetFieldInvoker`.

Por tanto las propiedades sin métodos de acceso funcionan igualmente mediante acceso directo al campo, incluidos los privados.

### Consultas

| Método | Comportamiento | 
|---|---|
| `getDefaultConstructor()` | Devuelve el constructor o lanza `ReflectionException("There is no default constructor for " + clazz)` |
| `hasDefaultConstructor()` | `defaultConstructor != null` |
| `getGetInvoker(p)` / `getSetInvoker(p)` | Lanza `ReflectionException("There is no getter/setter for property named '<p>' in '<clazz>'")` si no existe |
| `getGetterType(p)` / `getSetterType(p)` | Clase de la propiedad; `ReflectionException` si no existe |
| `getGenericGetterType(p)` / `getGenericSetterType(p)` | `Entry<Type, Class<?>>` (tipo genérico resuelto y clase cruda) |
| `hasGetter(p)` / `hasSetter(p)` | Presencia en los mapas |
| `findPropertyName(name)` | Búsqueda insensible a mayúsculas; `null` si no hay |
| `getGetablePropertyNames()` / `getSetablePropertyNames()` | Arrays de nombres |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java`

`Reflector.canControlMemberAccessible()` (estático) devuelve `false` solo si hay `SecurityManager` y este rechaza `ReflectPermission("suppressAccessChecks")`. Lo consultan los invokers, `DefaultObjectFactory` y `PropertyCopier` antes de llamar a `setAccessible(true)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java`

## ReflectorFactory y caché

`ReflectorFactory` declara `isClassCacheEnabled()`, `setClassCacheEnabled(boolean)` y `findForClass(Type)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ReflectorFactory.java`

`DefaultReflectorFactory` tiene `classCacheEnabled = true` por defecto y un `ConcurrentHashMap<Type, Reflector>`. Con la caché activa, `findForClass` hace `reflectorMap.computeIfAbsent(type, Reflector::new)`; desactivada, crea un `Reflector` nuevo en cada llamada. La caché es por instancia de fábrica, no global. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/DefaultReflectorFactory.java`

## Invokers

`Invoker` tiene dos métodos: `invoke(Object target, Object[] args)` y `getType()`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/Invoker.java`

| Implementación | `invoke` | `getType()` | Cita |
|---|---|---|---|
| `MethodInvoker` | `method.invoke(target, args)` | Tipo del único parámetro si el método tiene exactamente uno; si no, tipo de retorno | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/MethodInvoker.java` |
| `AmbiguousMethodInvoker` | Lanza siempre `ReflectionException(exceptionMessage)` | Hereda de `MethodInvoker` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/AmbiguousMethodInvoker.java` |
| `GetFieldInvoker` | `field.get(target)` | `field.getType()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/GetFieldInvoker.java` |
| `SetFieldInvoker` | `field.set(target, args[0])`, devuelve `null` | `field.getType()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/invoker/SetFieldInvoker.java` |

Los tres invokers reales comparten patrón: intentan el acceso y, si salta `IllegalAccessException`, hacen `setAccessible(true)` y reintentan solo si `Reflector.canControlMemberAccessible()`; en caso contrario relanzan.

## Utilidades de propiedades

### PropertyNamer

- `isGetter(name)`: empieza por `get` y longitud > 3, o empieza por `is` y longitud > 2.
- `isSetter(name)`: empieza por `set` y longitud > 3.
- `isProperty(name)`: cualquiera de los dos.
- `methodToProperty(name)`: quita `is` (2 caracteres) o `get`/`set` (3); con otro prefijo lanza `ReflectionException("Error parsing property name '<name>'.  Didn't start with 'is', 'get' or 'set'.")`. Después pasa a minúscula la primera letra **solo si** el resto tiene longitud 1 o su segundo carácter no es mayúscula: `getName` → `name`, `getURL` → `URL`, `getX` → `x`.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/property/PropertyNamer.java`

### PropertyTokenizer

Parte una expresión por el primer `.`. Para `orders[0].items`: `name = "orders"`, `index = "0"`, `indexedName = "orders[0]"`, `children = "items"`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/property/PropertyTokenizer.java`

- `index` es el texto entre el primer `[` y el último carácter del token (se descarta el último carácter sin comprobar que sea `]`, salvo en el caso siguiente).
- Si el token contiene `[`, **no hay hijos** y no termina en `]`, lanza `IllegalArgumentException("Invalid index syntax in property: '<name>'. Missing closing bracket.")`. Con hijos presentes esa validación no se hace.
- Implementa `Iterator<PropertyTokenizer>`: `hasNext()` es `children != null`, `next()` crea un tokenizer sobre `children`, y `remove()` lanza `UnsupportedOperationException`.

### PropertyCopier

`copyBeanProperties(type, source, dest)` copia campo a campo (no por getters/setters) todos los campos declarados de `type` y de sus superclases. Si `field.set` lanza `IllegalAccessException`, reintenta con `setAccessible(true)` cuando está permitido. Cualquier excepción por campo se ignora en silencio (el comentario indica que solo fallarán los `final`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/property/PropertyCopier.java`

## MetaClass

Se crea con `MetaClass.forClass(type, reflectorFactory)` y encapsula el `Reflector` del tipo. Sus métodos aceptan expresiones con puntos y descienden creando un `MetaClass` del tipo de la propiedad intermedia. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/MetaClass.java`

- `findProperty(name)`: resuelve cada segmento sin distinguir mayúsculas (`Reflector.findPropertyName`) y devuelve la ruta con los nombres reales, o `null` si el primer segmento no existe. Si falla un segmento intermedio, devuelve lo acumulado hasta ahí (que termina en `.`).
- `findProperty(name, useCamelCaseMapping)`: si el flag es `true`, primero elimina **todos** los `_` del nombre (`name.replace("_", "")`); la equivalencia camelCase se consigue por la búsqueda insensible a mayúsculas (`USER_NAME` → `USERNAME` → `userName`).
- `getGetterType` / `getGenericGetterType`: si el segmento lleva índice (`prop[0]`) y el tipo es una `Collection` parametrizada con exactamente un argumento de tipo, devuelve el tipo del elemento (si es `Class` o `ParameterizedType`).
- `getSetterType(name)`: para descender usa el tipo del **getter** del segmento intermedio, sin el tratamiento de elemento de colección anterior.
- `hasGetter` / `hasSetter`: comprueban cada segmento; devuelven `false` en cuanto uno falta.
- `getGetInvoker`, `getSetInvoker`, `hasDefaultConstructor`, `getGetterNames`, `getSetterNames`: delegan en el `Reflector`.

## MetaObject

### Creación y elección de wrapper

`MetaObject.forObject(object, objectFactory, objectWrapperFactory, reflectorFactory)` devuelve `SystemMetaObject.NULL_META_OBJECT` si `object == null`. En otro caso el constructor privado elige el `ObjectWrapper` con esta prioridad: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/MetaObject.java`

1. El objeto ya es un `ObjectWrapper` → se usa tal cual.
2. `objectWrapperFactory.hasWrapperFor(object)` → `objectWrapperFactory.getWrapperFor(this, object)`.
3. Es un `Map` → `MapWrapper`.
4. Es una `Collection` → `CollectionWrapper`.
5. Cualquier otro → `BeanWrapper`.

`getValue(name)` y `setValue(name, value)` construyen un `PropertyTokenizer` y delegan en `objectWrapper.get/set`. `metaObjectForProperty(name)` obtiene el valor y lo envuelve en otro `MetaObject` con las mismas fábricas (o `NULL_META_OBJECT` si es `null`). El resto (`hasGetter`, `getSetterType`, `findProperty`, `isCollection`, `add`, `addAll`...) delega directamente en el wrapper. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/MetaObject.java`

### SystemMetaObject

| Miembro | Valor |
|---|---|
| `DEFAULT_OBJECT_FACTORY` | `new DefaultObjectFactory()` |
| `DEFAULT_OBJECT_WRAPPER_FACTORY` | `new DefaultObjectWrapperFactory()` |
| `NULL_META_OBJECT` | `MetaObject` sobre una instancia de la clase privada `NullObject` |
| `forObject(object)` | `MetaObject.forObject(object, DEFAULT_OBJECT_FACTORY, DEFAULT_OBJECT_WRAPPER_FACTORY, new DefaultReflectorFactory())` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/SystemMetaObject.java`

`SystemMetaObject.forObject` crea un `DefaultReflectorFactory` **nuevo en cada llamada**, así que por esta vía la caché de reflectors no se comparte entre llamadas (solo dentro del árbol de `MetaObject` que nace de ella). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/SystemMetaObject.java`

`DefaultObjectWrapperFactory.hasWrapperFor` devuelve siempre `false` y `getWrapperFor` lanza `ReflectionException("The DefaultObjectWrapperFactory should never be called to provide an ObjectWrapper.")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/DefaultObjectWrapperFactory.java`

## Wrappers

`ObjectWrapper` define `get`, `set`, `findProperty`, `getGetterNames`, `getSetterNames`, `getSetterType`, `getGetterType`, `hasSetter`, `hasGetter`, `instantiatePropertyValue`, `isCollection`, `add`, `addAll`, y dos métodos `default` (`getGenericSetterType`, `getGenericGetterType`) que lanzan `UnsupportedOperationException("'<clase>' must override the default method 'getGenericSetterType()'.")` (o `...GetterType()`) si un wrapper propio no los sobrescribe. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/ObjectWrapper.java`

### BaseWrapper (lógica común de Bean y Map)

- `resolveCollection(prop, object)`: si el nombre del token es vacío (expresión que empieza por `[`, como `[0]`) devuelve el propio objeto; si no, `metaObject.getValue(prop.getName())`.
- `getCollectionValue` / `setCollectionValue`: si la colección es `null` lanzan `ReflectionException("Cannot get the value '<indexedName>' because the property '<name>' is null.")` (o `Cannot set ...`). Si es `Map`, usan el índice **como `String`** de clave. Si no, hacen `Integer.parseInt(index)` y aceptan `List`, `Object[]` y los ocho arrays de primitivos; cualquier otro tipo produce `ReflectionException("... is not Map, List or Array.")`.
- `getChildValue(prop)`: obtiene el `MetaObject` de `prop.getIndexedName()`; si es `NULL_META_OBJECT` devuelve `null` (la navegación por un intermedio nulo no falla al leer); si no, sigue con `prop.getChildren()`.
- `setChildValue(prop, value)`: si el intermedio es nulo y `value == null`, no hace nada (no instancia la ruta); si `value != null`, llama a `instantiatePropertyValue` para crear el intermedio y continúa.

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/BaseWrapper.java`

### Comparativa

| Operación | `BeanWrapper` | `MapWrapper` | `CollectionWrapper` |
|---|---|---|---|
| `get` simple | Invoker de lectura del `MetaClass` | `map.get(name)` | `UnsupportedOperationException` |
| `set` simple | Invoker de escritura | `map.put(name, value)` | `UnsupportedOperationException` |
| `findProperty` | `metaClass.findProperty(name, useCamelCaseMapping)` | Devuelve `name` sin cambios | `UnsupportedOperationException` |
| `getGetterNames` / `getSetterNames` | Del `Reflector` | Claves del mapa | `UnsupportedOperationException` |
| `getGetterType` / `getSetterType` (simple) | Del `MetaClass` | Clase del valor actual, u `Object.class` si es `null`/ausente | `UnsupportedOperationException` |
| `hasSetter` | Según `MetaClass` (y el valor intermedio si existe) | Siempre `true` | `UnsupportedOperationException` |
| `hasGetter` | Según `MetaClass` (y el valor intermedio si existe) | `map.containsKey`; con ruta anidada, `true` si la clave existe y su valor es `null` | `UnsupportedOperationException` |
| `instantiatePropertyValue` | `objectFactory.create(tipo del setter)` y lo asigna | Crea un `HashMap` y lo asigna | `UnsupportedOperationException` |
| `isCollection` | `false` | `false` | `true` |
| `add` / `addAll` | `UnsupportedOperationException` | `UnsupportedOperationException` | `collection.add` / `addAll` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/BeanWrapper.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/MapWrapper.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/CollectionWrapper.java`

Detalles de `BeanWrapper`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/BeanWrapper.java`

- Para tipos con rutas anidadas (`getGetterType`, `getSetterType` y sus variantes genéricas) consulta primero el **valor real** del intermedio; solo si es nulo recurre al tipo declarado vía `MetaClass`.
- Errores de lectura: las `RuntimeException` se propagan tal cual; el resto se envuelve en `ReflectionException("Could not get property '<p>' from <clase>.  Cause: ...")`.
- Errores de escritura: **todo** `Throwable` se envuelve en `ReflectionException("Could not set property '<p>' of '<clase>' with value '<v>' Cause: ...")`.
- `instantiatePropertyValue` que falla lanza `ReflectionException("Cannot set value of property '<name>' because '<name>' is null and cannot be instantiated on instance of <tipo>. Cause:...")`. `BaseWrapper.setChildValue` invoca este método con `name = null`, por lo que en ese camino el mensaje contiene literalmente `null` como nombre. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/BaseWrapper.java`

## ObjectFactory

`ObjectFactory` declara `setProperties(Properties)` (método `default` vacío), `create(Class<T>)`, `create(Class<T>, List<Class<?>> constructorArgTypes, List<Object> constructorArgs)` e `isCollection(Class<T>)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/factory/ObjectFactory.java`

`DefaultObjectFactory` (serializable) primero traduce interfaces a implementaciones con `resolveInterface` (comparación por identidad exacta de la clase, `==`): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/factory/DefaultObjectFactory.java`

| Tipo pedido | Clase instanciada |
|---|---|
| `List`, `Collection`, `Iterable` | `ArrayList` |
| `Map` | `HashMap` |
| `SortedSet` | `TreeSet` |
| `Set` | `HashSet` |
| cualquier otro | el propio tipo |

Después `instantiateClass`:

- Si `constructorArgTypes` **o** `constructorArgs` es `null`: usa `getDeclaredConstructor()` sin argumentos.
- Si no: `getDeclaredConstructor(tipos...)` y `newInstance(valores...)`.
- En ambos casos, ante `IllegalAccessException` reintenta con `setAccessible(true)` si `Reflector.canControlMemberAccessible()`.
- Cualquier excepción se convierte en `ReflectionException("Error instantiating <type> with invalid types (<simpleNames separados por coma>) or values (<valores separados por coma>). Cause: <e>")`.

`isCollection(type)` es `Collection.class.isAssignableFrom(type)`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/factory/DefaultObjectFactory.java`

## ParamNameResolver

Decide cómo se llaman los argumentos de un método mapper y cómo se empaquetan en el objeto de parámetros que recibe el statement (véase [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md))). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

### Constantes

| Constante | Valor |
|---|---|
| `GENERIC_NAME_PREFIX` | `"param"` |
| `GENERIC_NAME_CACHE` | Array de 10 cadenas precalculadas: `param1` … `param10` |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

### Reglas de nombres (constructor)

El constructor `ParamNameResolver(Configuration config, Method method, Class<?> mapperClass)` lee `config.isUseActualParamName()` y recorre los parámetros del método: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

1. Los **parámetros especiales** se saltan: aquellos cuyo tipo es asignable a `RowBounds` o a `ResultHandler`. No reciben nombre ni cuentan para la numeración.
2. Si el parámetro lleva `@Param`, el nombre es `value()` de la anotación; además se activan `hasParamAnnotation` y `useParamMap`.
3. Si no lleva `@Param` y `useActualParamName` es `true`, el nombre es el que da `ParamNameUtil.getParamNames(method)`, es decir `java.lang.reflect.Parameter.getName()` en la posición real del parámetro. Según el Javadoc de la clase, eso es el nombre real si se compiló con `-parameters` y `argX` (X = índice real) en caso contrario. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameUtil.java`
4. Si aún no hay nombre (`useActualParamName` desactivado), el nombre es `String.valueOf(map.size())`: el número de parámetros **no especiales ya registrados** (`"0"`, `"1"`, ...), que puede diferir del índice real.

Ejemplos del propio Javadoc: `aMethod(int a, RowBounds rb, int b)` → índices `[0, 2]` y nombres `["a", "b"]`, `["arg0", "arg2"]` o `["0", "1"]` según el caso. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

`useParamMap` queda en `true` si hay algún `@Param` o si hay más de un parámetro no especial. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

Además se construye un `typeMap` nombre → tipo genérico resuelto (con `TypeParameterResolver.resolveParamTypes(method, mapperClass)`). Si hay exactamente un parámetro no especial se añaden entradas extra: `array` si su tipo es un `GenericArrayType`; `collection` si su clase es asignable a `Collection`, y también `list` si es asignable a `List`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

### getNamedParams(Object[] args)

| Situación | Resultado |
|---|---|
| `args == null` o no hay parámetros no especiales | `null` |
| Un único parámetro y **ningún** `@Param` | `wrapToMapIfCollection(valor, useActualParamName ? nombre : null)`: el propio objeto salvo que sea colección o array |
| Resto (varios parámetros, o uno con `@Param`) | Un `ParamMap` con cada `nombre → valor` y además `param1`, `param2`, … → valor |

`mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

En el `ParamMap`, el nombre genérico `paramN` (N empieza en 1 y cuenta solo parámetros no especiales; a partir del undécimo se concatena en vez de usar la caché) **no se añade si coincide con uno de los nombres explícitos**, para no pisar un parámetro anotado como `@Param("param2")`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

`wrapToMapIfCollection(object, actualParamName)` (estático, público): `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

- `Collection` → `ParamMap` con clave `collection`; si además es `List`, clave `list`; y, si `actualParamName` no es `null`, también esa clave.
- Array (no nulo) → `ParamMap` con clave `array` y, si procede, el nombre real.
- Cualquier otro objeto (incluido `null`) → se devuelve tal cual.

### getType(name) y getNames()

`getNames()` devuelve los nombres como array. `getType(name)` tokeniza el nombre, busca el tipo en `typeMap` y, si no lo encuentra y el nombre empieza por `param`, interpreta el sufijo numérico como posición (base 1) para localizar el nombre real (un sufijo no numérico se ignora). Si la expresión lleva índice (`x[0]`): con un `ParameterizedType` devuelve el segundo argumento de tipo si el tipo crudo es un `Map` con más de un argumento (el índice de un mapa se refiere al valor) o el primero en otro caso; con una clase array devuelve el tipo componente. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

## TypeParameterResolver

Resuelve tipos genéricos declarados en una superclase o interfaz al tipo real visto desde una subclase concreta (`srcType`). Puntos de entrada públicos: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/TypeParameterResolver.java`

| Método | Devuelve |
|---|---|
| `resolveFieldType(Field, Type srcType)` | Tipo del campo resuelto |
| `resolveReturnType(Method, Type srcType)` | Tipo de retorno resuelto |
| `resolveParamTypes(Method, Type srcType)` | Tipos de los parámetros resueltos |
| `resolveClassTypeParams(Class<?> classWithTypeParams, Class<?> childClass)` | Los parámetros de tipo de una clase vistos desde una subclase |

`resolveType` despacha según la forma del tipo: `TypeVariable` → `resolveTypeVar`; `ParameterizedType` → resuelve cada argumento y devuelve un `ParameterizedTypeImpl`; `GenericArrayType` → resuelve el componente y devuelve una clase array real si el componente quedó en `Class`, o un `GenericArrayTypeImpl` si no; `WildcardType` → resuelve cotas y devuelve un `WildcardTypeImpl`; cualquier otro (una `Class`) se devuelve tal cual. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/TypeParameterResolver.java`

`resolveTypeVar(typeVar, srcType, declaringClass)`: `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/TypeParameterResolver.java`

1. `srcType` debe ser `Class` o `ParameterizedType`; si no, `IllegalArgumentException("The 2nd arg must be Class or ParameterizedType, but was: <clase>")`.
2. Si `srcType` es un `ParameterizedType` cuyo tipo crudo es la clase declarante, devuelve directamente el argumento de tipo real en la posición de la variable.
3. Si la clase de `srcType` es la propia clase declarante (no hay subclase que concrete), devuelve la **primera cota** de la variable, u `Object.class` si no tiene.
4. Si no, examina con `scanSuperTypes` la superclase genérica y luego cada interfaz genérica; el primer resultado no nulo gana. Si nada resuelve, `Object.class`.

`scanSuperTypes` traduce antes las variables del padre con los argumentos de `srcType` (`translateParentTypeVars`), y si el padre es la clase declarante toma el argumento en la posición de la variable; si ese argumento sigue siendo una `TypeVariable`, devuelve `Object.class`. Si la clase declarante está más arriba, recurre por la jerarquía. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/TypeParameterResolver.java`

Las clases internas `ParameterizedTypeImpl`, `WildcardTypeImpl` y `GenericArrayTypeImpl` implementan `equals`, `hashCode` y `toString` para ser comparables con las implementaciones del JDK. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/TypeParameterResolver.java`

## Utilidades

| Clase | Qué hace | Cita |
|---|---|---|
| `ArrayUtil` | `hashCode(obj)`: 0 si `null`, `Arrays.hashCode` según tipo de componente si es array, `obj.hashCode()` si no. `equals(a, b)`: `true` si ambos `null`; `false` si las clases difieren; `Arrays.equals` (no `deepEquals`) para arrays. `toString(obj)`: `"null"`, `Arrays.toString` para arrays o `obj.toString()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ArrayUtil.java` |
| `ExceptionUtil` | `unwrapThrowable(t)`: desenvuelve en bucle `InvocationTargetException` (`getTargetException()`) y `UndeclaredThrowableException` (`getUndeclaredThrowable()`) hasta llegar a otra cosa | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ExceptionUtil.java` |
| `Jdk` | Tres flags estáticos `@Deprecated` (desde 3.5.0) calculados con `Resources.classForName`: `parameterExists` (`java.lang.reflect.Parameter`), `dateAndTimeApiExists` (`java.time.Clock`), `optionalExists` (`java.util.Optional`) | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Jdk.java` |
| `OptionalUtil` | `@Deprecated` (desde 3.5.0); `ofNullable(value)` devuelve `Optional.ofNullable(value)` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/OptionalUtil.java` |
| `ParamNameUtil` | `getParamNames(Method)` y `getParamNames(Constructor)`: lista de `Parameter.getName()` | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameUtil.java` |
| `ReflectionException` | Extiende `PersistenceException`; cuatro constructores habituales | `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ReflectionException.java` |

`ExceptionUtil.unwrapThrowable` es el helper que usan todos los proxies de MyBatis (logging JDBC, conexiones del pool, wrappers) para no exponer excepciones de reflexión al llamante. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ExceptionUtil.java`

## Observaciones

- En `Reflector.getSetterType` y `Reflector.getGetterType` la variable local se llama `clazz` y oculta el campo del mismo nombre; cuando la propiedad no existe esa variable es `null`, de modo que el mensaje resultante termina en `in 'null'` en lugar de nombrar la clase. Las variantes `getGenericSetterType`/`getGenericGetterType` y `getSetInvoker`/`getGetInvoker` sí incluyen la clase. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java`
- `getGenericSetterType`/`getGenericGetterType` implementan el "no existe" lanzando la excepción desde dentro de la función de `computeIfAbsent`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/Reflector.java`
- `PropertyTokenizer` solo valida el corchete de cierre cuando el token no tiene hijos; `a[0.b` no dispara la excepción (el primer `.` corta antes) y `a[0x.b` produciría el índice `0` descartando el último carácter. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/property/PropertyTokenizer.java`
- `MetaClass.getSetterType` desciende con `metaClassForProperty(String)` (tipo crudo del getter), mientras que `getGenericSetterType`, `getGetterType` y `hasGetter` usan la variante que entiende índices de colección; `hasSetter` usa también la variante simple. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/MetaClass.java`
- El `CollectionWrapper` recibe el `MetaObject` en el constructor pero no lo guarda. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/wrapper/CollectionWrapper.java`
- En `ParamNameResolver`, con un único parámetro sin `@Param` el objeto se pasa "desnudo": los nombres `param1` o el nombre real no existen como claves salvo que el valor sea colección o array (y entonces solo `collection`/`list`/`array` más el nombre real si `useActualParamName`). `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/reflection/ParamNameResolver.java`

## See Also

- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — dónde encaja la capa de reflexión
- [[mapper-proxy-y-binding|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)) — usa `ParamNameResolver` para convertir argumentos en el objeto de parámetros
- [[mapeo-de-resultados|Mapeo de resultados (ResultSetHandler)]] ([Mapeo de resultados (ResultSetHandler)](../concepts/mapeo-de-resultados.md)) — crea objetos con `ObjectFactory` y asigna columnas con `MetaObject`
- [[statement-handlers-y-parametros|StatementHandlers y enlace de parámetros]] ([StatementHandlers y enlace de parámetros](../concepts/statement-handlers-y-parametros.md)) — lee valores de parámetros con `MetaObject.getValue`
- [[type-handlers|TypeHandlers y alias de tipos]] ([TypeHandlers y alias de tipos](../concepts/type-handlers.md)) — consumen los tipos resueltos por `Reflector` y `TypeParameterResolver`
- [[datasources|DataSources (pooled, unpooled, JNDI)]] ([DataSources (pooled, unpooled, JNDI)](../concepts/datasources.md)) — las fábricas asignan propiedades mediante `SystemMetaObject.forObject`
- [[mybatis-configuracion|Configuración de MyBatis (settings y valores por defecto)]] ([Configuración de MyBatis (settings y valores por defecto)](../references/mybatis-configuracion.md)) — settings `useActualParamName`, `mapUnderscoreToCamelCase`, `objectFactory`, `reflectorFactory`
- [[carga-perezosa|Carga perezosa (lazy loading)]] ([Carga perezosa (lazy loading)](../concepts/carga-perezosa.md)) — artículo relacionado que remite a este

## Sources

- [Collection: mybatis @ 71f98d09d59f (baseline)](../../raw/repos/2026-12-22-mybatis-0001-71f98d09d59f.md) — manifiesto baseline; ficheros citados (bajo `src/main/java/org/apache/ibatis/reflection/`): `Reflector.java`, `ReflectorFactory.java`, `DefaultReflectorFactory.java`, `MetaClass.java`, `MetaObject.java`, `SystemMetaObject.java`, `ParamNameResolver.java`, `ParamNameUtil.java`, `TypeParameterResolver.java`, `ArrayUtil.java`, `ExceptionUtil.java`, `Jdk.java`, `OptionalUtil.java`, `ReflectionException.java`, `property/PropertyTokenizer.java`, `property/PropertyNamer.java`, `property/PropertyCopier.java`, `wrapper/ObjectWrapper.java`, `wrapper/BaseWrapper.java`, `wrapper/BeanWrapper.java`, `wrapper/MapWrapper.java`, `wrapper/CollectionWrapper.java`, `wrapper/DefaultObjectWrapperFactory.java`, `factory/ObjectFactory.java`, `factory/DefaultObjectFactory.java`, `invoker/Invoker.java`, `invoker/MethodInvoker.java`, `invoker/AmbiguousMethodInvoker.java`, `invoker/GetFieldInvoker.java`, `invoker/SetFieldInvoker.java`
