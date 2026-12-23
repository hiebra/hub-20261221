---
title: "Experimento medium con proyecto desconocido: /wiki-query frente a pregunta directa sobre fetcharr con qwen3.8-flash"
source: "session"
type: notes
ingested: 2026-12-23
tags: [experimento, wiki-query, wiki-local, fetcharr, opencode, qwen, tamano-medium]
summary: "Repetición del tamaño medium con un proyecto que el modelo no conoce (fetcharr, 416 clases, 34 183 líneas), OpenCode Go y qwen3.8-flash. Con wiki: 33 de 39 correctas, 0,0050 USD de media por pregunta. Sin wiki: 32 de 39, 0,0165 USD; la diferencia de coste sale casi toda de una pregunta. Los tres fallos con wiki repiten un error de la propia wiki."
---

# Experimento medium con proyecto desconocido: fetcharr con qwen3.8-flash

Ejecutado el 2026-12-23. Repite el
[medium sobre mybatis-3](2026-12-22-experimento-medium-mybatis.md) con un
proyecto que el modelo no conoce. Datos en
`output/projects/wiki-vs-direct/data/medium-fetcharr-qwen/`.

## Condiciones

| Elemento | Valor |
|---|---|
| Proyecto | `egg82/fetcharr`, commit `f0faeb4fc83663940e2ec07118793afe8030ea67`; creado en febrero de 2026; Maven, 4 módulos con código |
| Preparación | Solo los `src/` de API, App, Lib y Webhook, en un repositorio nuevo (`ac8e4f8225a0`). El proyecto no tiene tests |
| Tamaño | 416 ficheros Java, 34 183 líneas; más de la mitad de los ficheros son esquemas de datos de APIs |
| Commit de cambio | `cdbd37418110`: `SEARCH_AMOUNT` pasa de 5 a 3 por defecto; las etiquetas de `SKIP_TAGS` se comparan distinguiendo mayúsculas |
| Modelo | `qwen3.8-flash` por OpenCode Go, variante por defecto, para compilar la wiki y para responder |
| Harness | OpenCode 1.19.6 sin interfaz; herramientas de lectura y búsqueda |
| Wiki | `hiebra/llm-wiki` 1.0.0, instalado con su instalador; comandos `/wiki-compile` y `/wiki-query` |
| Condición B y C | La misma configuración sin `llm-wiki` instalado |
| Preguntas | 13, subidas (commit `2b11f51`) antes de construir la wiki |
| Corrector | Claude Opus 5.6. En low y medium fue Fable 5.2, que ya no estaba disponible |

Un primer control C se descartó y se repitió: OpenCode anunciaba al modelo la
carpeta de `llm-wiki` y este la exploró. De ahí la configuración separada.

## Construcción de la wiki

| Paso | Resultado | Tiempo | Coste (USD, precio de lista) |
|---|---|---|---|
| Compilación inicial | 9 artículos; sin subagentes | 11 min 17 s | 0,220 |
| Compilación del delta | 2 artículos corregidos y 1 nuevo (historial) | 7 min 37 s | 0,079 |

La wiki final tiene 10 artículos y 6 178 palabras (mybatis-3: 74 740). `lint`
pasó. Solo hay 11 citas con el formato completo; el resto de afirmaciones cita
la ruta sin commit, así que `check-citations.sh` cubre poco.

## Resultados

| Condición | Turnos | Correctas | Parciales | Incorrectas | Sin respuesta |
|---|---|---|---|---|---|
| A, con wiki | 39 | 33 | 3 | 3 | 0 |
| B, sin wiki | 39 | 32 | 6 | 1 | 0 |
| C, sin código | 13 | 0 | 0 | 2 | 11 |

| Medida por pregunta | A | B |
|---|---|---|
| Coste medio (mediana), USD | 0,0050 (0,0039) | 0,0165 (0,0039) |
| Tokens de entrada, media (mediana) | 79 080 (53 191) | 675 084 (58 656) |
| Tiempo, media (mediana) | 38,6 s (32,3 s) | 56,6 s (28,2 s) |
| Coste medio sin contar N2 | 0,0044 | 0,0052 |

| Tipo | A: correctas, coste medio | B: correctas, coste medio |
|---|---|---|
| Localización (2 preguntas) | 6/6, 0,0037 | 6/6, 0,0039 |
| Comportamiento (4) | 9/12, 0,0051 | 10/12, 0,0032 |
| Transversal (3) | 8/9, 0,0051 | 5/9, 0,0112 |
| Inexistente (2) | 4/6, 0,0078 | 5/6, 0,0780 |
| Cambio reciente (2) | 6/6, 0,0032 | 6/6, 0,0022 |

A fue más barata en 7 de 13 preguntas: L2, C4, T1, T2, T3, N1 y N2.

## Observaciones

- **La wiki propagó un error suyo.** El artículo `mecanismo-de-actualizacion`
  dice que un updater que falla se reintenta a los 30 segundos. En el código,
  `updateTimes` se actualiza antes de ejecutar y se espera el intervalo entero.
  Las tres respuestas de A a C1 repiten el error; las tres de B aciertan. El
  mismo artículo recoge el dato que lo desmiente («fija `current` en memoria»),
  y ninguna de las tres respuestas fue al código a comprobarlo.
- **Una pregunta decide el coste de B.** N2 pide algo que no existe. Sin wiki,
  una repetición dio 154 pasos y gastó 19,6 millones de tokens (0,37 USD), y
  acabó con la única respuesta incorrecta de B; otra dio 46 pasos.
- **Los parciales de B son omisiones, no errores.** Revisados a mano: en T3 no
  dicen los valores por defecto, que la clave exige y la pregunta no pedía
  expresamente; en C2 dan bien la hora pero no que se hereda del ajuste
  general. Contando solo afirmaciones falsas: 3 en A y 1 en B.
- **Dos parciales de A son la prudencia de `/wiki-query`:** en N1 dice que la
  wiki no documenta Prowlarr, sin llegar a afirmar que no está soportado.
- **A tocó el código en 7 de 39 turnos.** B nunca vio una wiki.

## Lectura respecto a la tesis

- P1 (A acierta al menos tanto como B): 33 frente a 32, un empate. Con más
  afirmaciones falsas en A.
- P2 (A cuesta menos): se cumple en la media (−70 %), pero no en la mediana.
  Sin N2 la ventaja es del 15 %.
- P3 (ventaja mayor en transversales): se cumple por primera vez, en coste
  (menos de la mitad) y en correctas (8 frente a 5 de 9, con el matiz de arriba).
- P4 (tras el commit de cambio, A responde lo nuevo): se cumple, 6 de 6.

Construir y poner al día la wiki costó 0,30 USD. Se recupera en unas 26
preguntas con la media observada, y en unas 380 si se excluye N2.

## Límites

- Respecto a mybatis-3 cambian a la vez proyecto, modelo, harness y corrector.
  No se puede atribuir la mejora de la wiki solo a que el modelo no conozca el
  proyecto. Los costes en USD de las dos ejecuciones no son comparables.
- Con tres repeticiones, un turno anómalo mueve la media de B.
- El corrector cambió; se leyeron todas las respuestas no correctas de A y B y
  el comienzo de 12 correctas, sin discrepancias con la clave.
- El proyecto no se compiló ni se ejecutó; la clave sale de leer el código.
- La guía de compilación y las preguntas son del mismo autor.

Coste de Qwen en total: unos 1,15 USD a precio de lista, sin contar la
corrección ni el control descartado.
