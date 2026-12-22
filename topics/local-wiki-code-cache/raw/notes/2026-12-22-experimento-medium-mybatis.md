---
title: "Experimento medium: /wiki:query frente a pregunta directa sobre mybatis-3"
source: "session"
type: notes
ingested: 2026-12-22
tags: [experimento, wiki-query, wiki-local, mybatis, claude-code, tamano-medium]
summary: "Segunda ejecución del protocolo de la tesis, sobre mybatis-3 (393 clases, 40 139 líneas de producción). Con wiki: 39 de 39 respuestas correctas a 0,51 USD por pregunta. Sin wiki: 39 de 39 a 0,23 USD. Sin código, de memoria, el modelo acertó 11 de 13."
---

# Experimento medium: /wiki:query frente a pregunta directa sobre mybatis-3

Ejecutado el 2026-12-22 en la misma sesión que el
[experimento low](2026-12-22-experimento-low-hikaricp.md) y con el mismo
procedimiento, scripts, modelo y harness. Datos en
`output/projects/wiki-vs-direct/data/medium-mybatis/`.

## Condiciones que cambian respecto a low

| Elemento | Valor |
|---|---|
| Proyecto | `mybatis/mybatis-3`, commit `b5f9844693e53d45f1add2e4be961acbca0d8458` |
| Preparación | Se borró todo salvo `src/main` y `src/test`; también `src/site`, que es documentación. Repositorio nuevo con un commit (`71f98d09d59f`) |
| Tamaño | 393 ficheros Java y 40 139 líneas en `src/main`; 1 025 ficheros Java y 77 280 líneas en `src/test` |
| Commit de cambio | `860c800740dd`: `LruCache` pasa de 1024 a 512 entradas por defecto; `selectOne()` devuelve la primera fila en lugar de lanzar `TooManyResultsException` |
| Preguntas | 13, con los mismos tipos que en low, subidas (commit `527a990`) antes de construir la wiki |
| Guía de compilación | La misma de low, con el nombre de la colección cambiado |
| Manifiesto delta | El de la copia guardada; el inicial (2 045 líneas) no se copió al hub |

## Construcción de la wiki

| Paso | Resultado | Tiempo | Coste (USD, precio de lista) |
|---|---|---|---|
| Compilación inicial | 25 artículos, 74 740 palabras; usó 7 subagentes para leer el código; no leyó `src/test` | 13 min 58 s | 30,89 |
| Compilación del delta | 3 artículos corregidos, 3 con solo la cita actualizada, 1 nuevo (historial) | 2 min 17 s | 2,06 |

`check-citations.sh` pasó de 815 citas al día y 8 caducadas a 832 al día.
`llm-wiki lint` pasó sin avisos.

## Resultados

| Condición | Turnos | Correctas | Incorrectas | Coste medio | Tokens de entrada (media) | Llamadas a herramientas | Tiempo medio |
|---|---|---|---|---|---|---|---|
| A, con wiki | 39 | 39 | 0 | 0,51 USD | 203 635 | 5,6 | 19,9 s |
| B, sin wiki | 39 | 39 | 0 | 0,23 USD | 102 428 | 3,4 | 15,6 s |
| C, sin código | 13 | 11 | 2 | 0,24 USD | 29 487 | 0,0 | 11,6 s |

Por tipo de pregunta (correctas sobre turnos, y coste medio en USD):

| Tipo | A | B |
|---|---|---|
| Localización (2 preguntas) | 6/6, 0,50 | 6/6, 0,22 |
| Comportamiento (4) | 12/12, 0,49 | 12/12, 0,20 |
| Transversal (3) | 9/9, 0,73 | 9/9, 0,37 |
| Inexistente (2) | 6/6, 0,45 | 6/6, 0,19 |
| Cambio reciente (2) | 6/6, 0,29 | 6/6, 0,15 |

A no fue más barata que B en ninguna de las 13 preguntas.

## Observaciones

- **El modelo conoce el proyecto casi entero.** Sin código acertó 11 de 13;
  las dos que falló son las del commit de cambio, donde dio el comportamiento
  original.
- **B usó herramientas en los 39 turnos** y leyó código en 34. En las dos
  preguntas de cambio reciente acertó las seis veces, a diferencia de low.
- **A consultó el código en 3 de 39 turnos**; en el resto respondió solo con
  la wiki.
- **B nunca leyó `.wiki/`.**

## Comparación con low

| Medida | low (9 708 líneas) | medium (40 139 líneas) |
|---|---|---|
| Coste por pregunta con wiki | 0,42 USD | 0,51 USD |
| Coste por pregunta sin wiki | 0,24 USD | 0,23 USD |
| Tokens de entrada con wiki | 174 596 | 203 635 |
| Tokens de entrada sin wiki | 96 895 | 102 428 |
| Tamaño de la wiki | 18 439 palabras | 74 740 palabras |
| Compilación inicial | 8,74 USD | 30,89 USD |
| Puesta al día de un commit | 1,86 USD | 2,06 USD |
| Aciertos sin código | 7 de 13 | 11 de 13 |

Con cuatro veces más código, el coste sin wiki no subió y el coste con wiki
subió un 21 %.

## Lectura respecto a la tesis

- P1 (A acierta al menos tanto como B): se cumple por empate, 39 y 39.
- P2 (A cuesta menos): no se cumple. A costó 2,2 veces lo que B.
- P3 (ventaja mayor en preguntas transversales): no se cumple; la diferencia
  de coste es la mayor ahí (0,36 USD).
- P4 (tras el commit de cambio, A responde lo nuevo): se cumple, 6 de 6.

## Límites

Los mismos de low. Además, que el modelo acierte 11 de 13 sin código indica
que en B sabe de antemano qué clase buscar; eso abarata B de una forma que no
se daría en un proyecto que el modelo no conozca. No se revisaron más que 10
correcciones a mano; coincidían con la clave.

Coste total de la ejecución, incluidas compilación y corrección: unos 69 USD
a precio de lista.
