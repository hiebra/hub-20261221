---
title: "Experimento low: /wiki:query frente a pregunta directa sobre HikariCP"
source: "session"
type: notes
ingested: 2026-12-22
tags: [experimento, wiki-query, wiki-local, hikaricp, claude-code, tamano-low]
summary: "Primera ejecución del protocolo de la tesis, sobre HikariCP (49 clases, 9 708 líneas de producción). Con wiki: 39 de 39 respuestas correctas a 0,42 USD por pregunta. Sin wiki: 36 de 39 a 0,24 USD. Los tres fallos sin wiki son una misma pregunta que el modelo respondió de memoria sin leer el código."
---

# Experimento low: /wiki:query frente a pregunta directa sobre HikariCP

Ejecutado el 2026-12-22 en una sesión en la nube. Scripts, preguntas,
respuestas, correcciones y copia de la wiki generada:
`output/projects/wiki-vs-direct/`.

## Condiciones

| Elemento | Valor |
|---|---|
| Proyecto | `brettwooldridge/HikariCP`, commit `a4d93f4f85517f90e632b795486d7102e933d7ff` |
| Preparación | Se borró todo salvo `src/` y se creó un repositorio nuevo con un commit (`a5026701f07b`) |
| Tamaño | 49 ficheros y 9 708 líneas en `src/main`; 65 ficheros y 11 829 líneas en `src/test` |
| Commit de cambio | `1aeefcfa390f`, escrito para el experimento: periodo de housekeeping de 30 s a 20 s; `minimumIdle > maximumPoolSize` lanza `IllegalStateException` en vez de ajustarse |
| Modelo | `claude-fable-5-2` en todas las condiciones, la compilación y la corrección |
| Harness | Claude Code 2.1.356 sin interfaz (`claude -p`), sin servidores MCP, una sesión nueva por turno |
| llm-wiki | 1.0.0 |
| Condición A | `/wiki:query <pregunta> --local` en la copia con `.wiki/` al día |
| Condición B | La pregunta sola, en una copia del mismo commit sin `.wiki/` |
| Condición C (control) | La pregunta precedida de «Sobre HikariCP (pool de conexiones JDBC para Java):», en un directorio vacío |
| Repeticiones | 3 en A y en B; 1 en C |
| Preguntas | 13, escritas y subidas al repositorio (commit `c576b7d`) antes de construir la wiki |

A la petición de A y a las de compilación se les añadió una línea con la ruta
de los ficheros de referencia del plugin, porque en modo sin interfaz el
agente no los encontraba.

## Construcción de la wiki

1. Wiki local creada a mano con la estructura de `init --local`.
2. `schema.md` con las reglas del playbook de `incremental-repo-ingest` más
   una guía para el manifiesto inicial: un artículo de arquitectura, uno por
   mecanismo, una referencia de configuración y un mapa de clases, con valores
   concretos y citas `hikaricp@<commit>:<ruta>`. Esta guía se escribió después
   de las preguntas y por la misma persona, así que puede favorecer a A.
3. Manifiesto inicial con `git-delta-manifest.sh` y `/wiki:compile --local`.
4. Tras el commit de cambio, manifiesto delta y `/wiki:compile --source <delta> --local`.

| Paso | Resultado | Tiempo | Coste (USD, precio de lista) |
|---|---|---|---|
| Compilación inicial | 22 artículos, 18 439 palabras; leyó los 49 ficheros de `src/main` | 13 min 45 s | 8,74 |
| Compilación del delta | 6 artículos corregidos, 12 con solo la cita actualizada, 1 nuevo (historial) | 2 min 3 s | 1,86 |

Después de compilar el delta, `check-citations.sh` dio 170 citas al día y
ninguna caducada (antes: 144 al día y 24 caducadas). `llm-wiki lint` pasó sin
avisos en los dos pasos.

## Resultados

Corrección a ciegas: un turno del mismo modelo por pregunta, con las
respuestas de las tres condiciones barajadas y sin etiqueta de condición,
contra la respuesta esperada y sus puntos obligatorios.

| Condición | Turnos | Correctas | Incorrectas | Parciales | Coste medio | Tokens de entrada (media) | Llamadas a herramientas | Tiempo medio |
|---|---|---|---|---|---|---|---|---|
| A, con wiki | 39 | 39 | 0 | 0 | 0,42 USD | 174 596 | 5,0 | 18,0 s |
| B, sin wiki | 39 | 36 | 3 | 0 | 0,24 USD | 96 895 | 3,3 | 14,7 s |
| C, sin código | 13 | 7 | 5 | 1 | 0,26 USD | 36 825 | 0,4 | 16,4 s |

Los tokens de entrada incluyen los leídos de caché, que son la mayoría.

Por tipo de pregunta (correctas sobre turnos, y coste medio en USD):

| Tipo | A | B |
|---|---|---|
| Localización (2 preguntas) | 6/6, 0,40 | 6/6, 0,21 |
| Comportamiento (4) | 12/12, 0,42 | 12/12, 0,23 |
| Transversal (3) | 9/9, 0,50 | 9/9, 0,39 |
| Inexistente (2) | 6/6, 0,36 | 6/6, 0,20 |
| Cambio reciente (2) | 6/6, 0,38 | 3/6, 0,12 |

A fue más barata que B en 2 de las 13 preguntas (T3 y N2, por 0,05 y 0,01 USD).

## Observaciones

- **Los tres fallos de B son la misma pregunta (R2), en sus tres repeticiones.**
  El modelo no usó ninguna herramienta y respondió con el comportamiento del
  proyecto original, avisando de que respondía de memoria. El código de la
  copia decía otra cosa por el commit de cambio.
- **En la otra pregunta de cambio reciente (R1) B sí buscó en el código** y
  acertó las tres veces.
- **El modelo conoce el proyecto.** Sin código (C) acertó 7 de 13. En una de
  esas 13 intentó descargar el fichero de GitHub, no pudo y respondió de memoria.
- **A consultó el código en 5 de 39 turnos** (preguntas C1 y C3); en el resto
  respondió solo con la wiki.
- **B nunca leyó `.wiki/`** ni la otra copia del proyecto.
- **La wiki recogió un error del código** que una de las preguntas buscaba
  (`setCredentialsProviderClassName` asigna `exceptionOverrideClassName`).

## Lectura respecto a la tesis

- P1 (A acierta al menos tanto como B): se cumple, 39 frente a 36.
- P2 (A cuesta menos): no se cumple. A costó un 73 % más por pregunta y usó
  un 80 % más de tokens de entrada.
- P3 (ventaja mayor en preguntas transversales): la diferencia de coste es
  menor en las transversales (0,11 USD frente a 0,16 a 0,26 en el resto), pero
  A sigue siendo más cara.
- P4 (tras el commit de cambio, A responde lo nuevo): se cumple, 6 de 6.

## Límites

- Un proyecto pequeño, un modelo, tres repeticiones.
- El proyecto es público y conocido; la condición C mide cuánto.
- La diferencia de acierto sale de una sola pregunta y depende de que el
  commit de cambio contradiga lo que el modelo recuerda del proyecto original.
- A y B difieren en el contenido disponible y en el procedimiento de
  `/wiki:query` a la vez.
- Corrige el mismo modelo que responde. Se revisaron a mano 12 correcciones y
  coincidían con la clave.
- El coste de construir la wiki (10,60 USD) no entra en el coste por pregunta.

Coste total de la ejecución, incluidas compilación y corrección: unos 45 USD
a precio de lista.
