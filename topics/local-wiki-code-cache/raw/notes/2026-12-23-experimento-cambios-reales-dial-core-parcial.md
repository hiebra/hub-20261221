---
title: "Experimento con cambios reales: ai-dial-core, resultados parciales"
source: "MANUAL"
type: notes
ingested: 2026-12-23
tags: [experimento, wiki-local, cambios-reales, openspec, ai-dial-core, opencode, qwen, qmd, parcial]
summary: "Primera pasada, sin terminar, del protocolo de cambios reales: 13 de 24 ejecuciones, las 13 con el cambio resuelto. En T1 a T4 la wiki sola empata en coste con no tenerla (0,146 y 0,148 USD por cambio) y con qmd baja a 0,120. Ponerla al día costó de 0,10 a 0,68 USD por tarea. No permite concluir nada todavía."
---

# Experimento con cambios reales: ai-dial-core, resultados parciales

Ejecutado el 2026-12-23. **Pasada sin terminar: 13 de 24 ejecuciones.** El
protocolo está en `output/projects/wiki-vs-direct/WHY.md` («Segundo
protocolo»). Los datos están en
`output/projects/wiki-vs-direct/sdd-dial-core-parcial-2026-12-23.tar.gz`: tabla
de ejecuciones, cambio que produjo cada una, resultado de los tests,
validaciones y las wikis de T1 a T6. No incluye las trazas.

## Condiciones

| Elemento | Valor |
|---|---|
| Proyecto | `epam/ai-dial-core`, Java, desde 2023, unas 105 000 líneas de producción |
| Modelo | `qwen3.8-flash` por OpenCode Go, para compilar la wiki y para resolver los cambios |
| Harness | OpenCode 1.19.6 sin interfaz; cada ejecución aislada en disco y red |
| Wiki | `hiebra/llm-wiki` 1.0.0; compilada en el commit base de T1 y puesta al día antes de cada tarea |
| `plain` | Solo el código |
| `wiki` | Código y `.wiki/`, con la indicación en el system prompt de consultarla primero |
| `qmd` | Lo mismo que `wiki`, con la wiki indexada con `@tobilu/qmd` 2.9.0 |
| Búsqueda con `qmd` | `search` (texto) y `vsearch` (semántica). La híbrida con reordenación superó los 45 s por consulta sin GPU y no se ofreció |
| Repeticiones | 1 |

La batería son 8 cambios elegidos a mano de los 129 cambios OpenSpec
archivados. En el historial hay 85 commits que traen un solo cambio con su
código y sus tests. Los enunciados y commits están en
`output/projects/wiki-vs-direct/data/sdd-dial-core-tasks/`.

**Validación.** En las 8 tareas los tests que hacen de juez fallan sin el
cambio y pasan todos con el original.

## Estado

| Tarea | Tipo | Cambio | plain | wiki | qmd |
|---|---|---|---|---|---|
| T1 | modificación | share-list-timestamps | resuelto | resuelto | resuelto |
| T2 | corrección | validate-routes-on-write | resuelto | resuelto | resuelto |
| T3 | modificación | deployment-id-header-all-deployments | resuelto | resuelto | resuelto |
| T4 | corrección | fix-invalid-entity-secret-redaction | resuelto | resuelto | resuelto |
| T5 | alta | model-provider-lifecycle-fields | falta | resuelto | falta |
| T6 | alta | deployment-fields-selection | falta | falta | falta |
| T7 | baja | drop-conflicting-reasoning | falta | falta | falta |
| T8 | modificación | fix-complex-resource-file-timestamps | falta | falta | falta |

Falta también poner la wiki al día para T7 y T8. La pasada se paró al agotarse
la ventana de 5 horas de OpenCode Go.

## Resultados de T1 a T4

Costes en USD a precio de lista, incluidos los subagentes.

| Media por cambio | plain | wiki | qmd |
|---|---|---|---|
| Resueltos | 4 de 4 | 4 de 4 | 4 de 4 |
| Coste | 0,148 | 0,146 | 0,120 |
| Tokens de entrada (millones) | 6,1 | 6,6 | 5,5 |
| Pasos | 92,5 | 87,5 | 80,5 |
| Tiempo | 15,7 min | 13,3 min | 13,9 min |

| Coste por tarea | plain | wiki | qmd |
|---|---|---|---|
| T1 | 0,092 | 0,117 | 0,147 |
| T2 | 0,220 | 0,187 | 0,112 |
| T3 | 0,190 | 0,205 | 0,158 |
| T4 | 0,089 | 0,077 | 0,063 |

T5 con `wiki`: resuelto, 0,097 USD y 13,7 min. Las nueve ejecuciones con wiki
la consultaron, entre 6 y 18 veces cada una.

## Coste de mantener la wiki

| Compilación | Líneas añadidas desde la anterior | Coste (USD) | Artículos | Palabras |
|---|---|---|---|---|
| Inicial (base de T1) | — | 0,643 | 17 | 16 855 |
| Para T2 | 834 | 0,104 | 18 | 18 613 |
| Para T3 | 5 533 | 0,497 | 19 | 23 308 |
| Para T4 | 8 460 | 0,556 | 20 | 28 572 |
| Para T5 | 10 947 | 0,610 | 22 | 35 994 |
| Para T6 | 17 706 | 0,683 | 23 | 44 694 |

Entre dos tareas se acumulan muchos commits reales. Cuatro de las cinco
actualizaciones costaron casi lo mismo que la compilación inicial, y cada una
de ellas equivale a entre tres y cinco cambios resueltos. En las rondas
anteriores la actualización era un solo commit propio, con dos cambios.

## Lectura

- **Acierto.** No distingue entre condiciones: todo sale resuelto.
- **Coste.** La wiki sola empata con no tenerla. Con `qmd` la media baja un
  19 %, pero en T1 fue la condición más cara. La diferencia entre tareas es
  mayor que la diferencia entre condiciones.
- **Mantenimiento.** El ahorro por cambio visto hasta ahora no paga lo que
  cuesta poner la wiki al día. La tesis no incluye ese coste en su veredicto.
- **Tesis.** Sin veredicto. Estos datos ni la apoyan ni la contradicen.

## Límites

- Cuatro tareas comparables y una repetición: las diferencias pueden ser azar.
- Los 8 cambios no son una muestra aleatoria. Son pequeños o medianos, y que
  todos salgan resueltos puede indicar que son demasiado fáciles.
- Los tiempos son orientativos: varias ejecuciones compartían la máquina entre
  sí y con la compilación de la wiki.
- La documentación de llm-wiki recomienda `qmd` a partir de unos 100 artículos;
  esta wiki tiene entre 17 y 23.
- La indicación de consultar la wiki se reforzó tras ver que el modelo la
  ignoraba. Se hizo antes de conocer ningún resultado y se empezó de cero.
- El juez comprueba el comportamiento de la API, no la calidad del código.
- Se sustituyó jclouds 2.7.3, de un registro privado, por la versión pública
  2.7.0, y el OpenAPI del proyecto por un fichero mínimo.
