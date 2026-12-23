---
title: "Historial de cambios de MyBatis"
category: reference
sources:
  - raw/repos/2026-12-22-mybatis-0002-860c800740dd.md
created: 2026-12-22
updated: 2026-12-22
tags: [mybatis, historial, cambios, delta, commits]
aliases: [historial de cambios, changelog de la wiki, deltas de mybatis]
confidence: medium-high
volatility: warm
summary: "Registro de los manifiestos delta compilados en esta wiki: rango de commits, rutas cambiadas, cambio de comportamiento relevante y artículos revisados en cada uno. Primera entrada: 71f98d09d59f..860c800740dd (LruCache pasa a 512 entradas por defecto; selectOne devuelve la primera fila en vez de lanzar TooManyResultsException)."
---

# Historial de cambios de MyBatis

> Registro cronológico de los cambios del código de MyBatis que han llegado a esta wiki mediante manifiestos delta. Cada entrada indica el rango de commits, una línea por cambio relevante y los artículos cuyas afirmaciones y citas se revisaron. Sirve para saber desde qué commit vale cada afirmación y qué comportamiento había antes.

## 71f98d09d59f..860c800740dd (2026-12-22)

Rango `71f98d09d59fa5c90b985e34a19565a12cbf105c..860c800740dd9eef65d77399f3643243f75f5901`, 1 commit: `860c800` — "LruCache keeps 512 entries by default; selectOne returns the first row instead of throwing on several". Dos rutas modificadas (M), ninguna añadida, renombrada ni borrada.

| Estado | Ruta | Cambio relevante | Artículos revisados |
|---|---|---|---|
| M | `cache/decorators/LruCache.java` | El constructor llama a `setSize(512)` en lugar de `setSize(1024)`: el tamaño por defecto de la caché LRU baja de 1024 a 512 claves. El resto de la clase no cambia. | [[cache\|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)), [[mybatis-mapa-de-paquetes-y-clases\|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)) |
| M | `session/defaults/DefaultSqlSession.java` | `selectOne(statement, parameter)` devuelve `null` si la lista está vacía y `list.get(0)` en cualquier otro caso; ya no lanza `TooManyResultsException` con más de un resultado, y se elimina el `import` de esa excepción. El resto de la clase no cambia. | [[sqlsession-y-ciclo-de-vida\|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)), [[arquitectura-de-mybatis\|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)), [[cache\|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)), [[cursores\|Cursores]] ([Cursores](../concepts/cursores.md)), [[mapper-proxy-y-binding\|Binding de mappers (MapperProxy)]] ([Binding de mappers (MapperProxy)](../concepts/mapper-proxy-y-binding.md)), [[mybatis-mapa-de-paquetes-y-clases\|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)) |

Rutas relativas a `src/main/java/org/apache/ibatis/`. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/cache/decorators/LruCache.java` `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java`

### Consecuencias

- **`<cache/>` sin `size`.** El parseo XML deja `size` en `null` y `CacheBuilder` solo llama a `setSize` cuando hay valor, así que la caché LRU resultante admite 512 claves en lugar de 1024. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/cache/decorators/LruCache.java`
- **`@CacheNamespace` no cambia.** El atributo `size` de la anotación sigue valiendo `1024` por defecto y se pasa explícitamente, de modo que XML y anotaciones dan ahora tamaños por defecto distintos (512 y 1024). `FifoCache` tampoco cambia: su constructor sigue usando `1024`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/annotations/CacheNamespace.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/cache/decorators/FifoCache.java`
- **`selectOne` con varias filas.** Los métodos mapper que devuelven un único objeto (rama final de `MapperMethod.execute`) reciben la primera fila sin aviso cuando la consulta devuelve varias; antes fallaban con `TooManyResultsException("Expected one result (or null) to be returned by selectOne(), but found: N")`. `mybatis@860c800740dd9eef65d77399f3643243f75f5901:src/main/java/org/apache/ibatis/session/defaults/DefaultSqlSession.java` `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/binding/MapperMethod.java`
- **`TooManyResultsException` queda sin uso.** La clase sigue en `org.apache.ibatis.exceptions` (su ruta no figura en el delta), pero ningún código de `src/main` la lanza en `860c800740dd`. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/exceptions/TooManyResultsException.java`
- **No afectado.** `SqlRunner.selectOne` (paquete `jdbc`) es independiente de `DefaultSqlSession` y sigue exigiendo exactamente una fila. `mybatis@71f98d09d59fa5c90b985e34a19565a12cbf105c:src/main/java/org/apache/ibatis/jdbc/SqlRunner.java`

### Citas actualizadas

En los seis artículos revisados, las citas a las dos rutas pasan de `mybatis@71f98d09d59f…` a `mybatis@860c800740dd…`. Cambian de contenido tres: caché (tamaño por defecto de `LruCache` y cadena de `<cache/>`), SqlSession (`selectOne`) y arquitectura (`selectOne` y uso de `TooManyResultsException`). En cursores, binding de mappers y el mapa de paquetes las afirmaciones se contrastaron con el fichero en `860c800740dd` y siguen siendo válidas; solo cambia el commit de la cita. Las citas a rutas que no figuran en el delta conservan el commit `71f98d09d59f`.

## See Also

- [[cache|Caché de primer y segundo nivel]] ([Caché de primer y segundo nivel](../concepts/cache.md)) — decoradores de caché y tamaño por defecto de `LruCache`
- [[sqlsession-y-ciclo-de-vida|SqlSession y su ciclo de vida]] ([SqlSession y su ciclo de vida](../concepts/sqlsession-y-ciclo-de-vida.md)) — comportamiento actual de `selectOne`
- [[arquitectura-de-mybatis|Arquitectura de MyBatis]] ([Arquitectura de MyBatis](../topics/arquitectura-de-mybatis.md)) — flujo principal en el que encajan estos cambios
- [[mybatis-mapa-de-paquetes-y-clases|Mapa de paquetes y clases de MyBatis]] ([Mapa de paquetes y clases de MyBatis](../references/mybatis-mapa-de-paquetes-y-clases.md)) — de una ruta cambiada al artículo que la documenta

## Sources

- [Collection: mybatis @ 860c800740dd (delta)](../../raw/repos/2026-12-22-mybatis-0002-860c800740dd.md) — manifiesto delta `71f98d09d59f..860c800740dd`; ficheros citados: `cache/decorators/LruCache.java`, `session/defaults/DefaultSqlSession.java`
