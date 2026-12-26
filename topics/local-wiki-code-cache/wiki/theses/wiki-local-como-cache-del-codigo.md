---
title: "Thesis: una wiki local al día con el último commit facilita el trabajo de un LLM sobre un proyecto de código"
type: thesis
status: investigating
created: 2026-12-22
updated: 2026-12-24
verdict: pending
core_claim: "En un proyecto de código, una wiki local cuyo raw referencia el src y está al día con el último commit permite que un LLM responda sobre el proyecto mejor, o igual de bien con menos coste, usando /wiki:query que el mismo LLM sin acceso a .wiki/."
key_variables: [acceso-a-la-wiki, wiki-al-dia-con-head, raw-que-referencia-src, acierto, coste-por-pregunta, tipo-de-pregunta]
falsification: "Sobre la misma batería de preguntas, el mismo LLM con /wiki:query no supera en acierto ni en coste al LLM sin .wiki/, o acierta menos."
tags: [llm-wiki, wiki-local, cache, agentes-de-codigo, experimento, wiki-query]
summary: "Tesis del usuario: la wiki es una caché inteligente de raw y, con el raw referenciando el src y al día con el último commit, una wiki local facilita el trabajo de un LLM sobre un proyecto de código. Formulada con su protocolo de prueba (/wiki:query frente a preguntas directas sin .wiki/); tres ejecuciones hechas, sin veredicto."
volatility: warm
sources:
  - raw/notes/2026-12-22-experimento-low-hikaricp.md
  - raw/notes/2026-12-22-experimento-medium-mybatis.md
  - raw/notes/2026-12-23-experimento-medium-fetcharr-qwen.md
  - raw/notes/2026-12-23-ll-medir-wiki-local-con-cambios-reales.md
---

# Thesis: una wiki local al día con el último commit facilita el trabajo de un LLM sobre un proyecto de código

> Enunciado original: «La wiki es una caché inteligente de raw y, como tal, una wiki local debería facilitar el trabajo de un LLM que opere sobre un proyecto de código (p. ej. Java Maven) si su raw referencia el src y está actualizado al último commit (para probar la tesis habría que usar un wiki:query y comparar con una batería de preguntas directas al mismo LLM pero sin acceso al directorio .wiki).»

## Core Claim

En un proyecto de código, una wiki local (`.wiki/`) cuyo `raw` referencia el `src` y está al día con el último commit permite que un LLM responda sobre el proyecto mejor, o igual de bien con menos coste, usando `/wiki:query` que el mismo LLM sin acceso a `.wiki/`.

El enunciado contiene dos afirmaciones:

1. **Conceptual.** La wiki es una caché inteligente de `raw`: una capa derivada y regenerable, que guarda síntesis en lugar de copias y cuyo contenido se puede rastrear hasta `raw`.
2. **Empírica.** Con esa caché al día, el LLM trabaja mejor sobre el proyecto que leyendo el código directamente.

Y dos condiciones, que la tesis da por cumplidas y no afirma:

- **`raw` referencia el `src`.** El código no se copia: `raw` contiene manifiestos que fijan un commit y listan cada ruta con su blob SHA.
- **Al día con el último commit.** El manifiesto más reciente apunta a `HEAD` y no queda ningún manifiesto sin compilar. Esta lectura incluye la compilación: un `raw` al día con una wiki sin recompilar no cuenta como caché al día. Es una interpretación del enunciado, pendiente de confirmar con su autor.

## Key Variables

- **Variable independiente: acceso a la wiki.** Condición A: `/wiki:query` con `.wiki/` al día. Condición B: la misma pregunta hecha directamente, sin `.wiki/`.
- **Constantes:** modelo, harness, nivel de esfuerzo, repositorio y commit, texto de las preguntas, herramientas para leer el código.
- **Variables dependientes:** acierto de la respuesta y coste por pregunta (tokens, llamadas a herramientas, tiempo).
- **Moderadores:** tipo de pregunta, tamaño del proyecto y calidad de la compilación.

## Testable Prediction

- **P1.** En la batería, A acierta al menos tanto como B.
- **P2.** A consume menos tokens y menos llamadas a herramientas que B.
- **P3.** La ventaja de A es mayor en las preguntas transversales, que obligan a leer varios ficheros o módulos, y pequeña o nula en las que se resuelven en un solo fichero.
- **P4.** Tras un commit que cambia un comportamiento y la puesta al día de la wiki, A responde con el comportamiento nuevo.

## Falsification Criteria

- A no supera a B ni en acierto ni en coste.
- A acierta menos que B: la wiki introduce errores o devuelve el estado de un commit anterior.
- P4 falla: con la wiki puesta al día, A sigue respondiendo con el comportamiento antiguo.

## Test Protocol

1. **Proyecto.** Un proyecto Java Maven fijado a un commit. Debe ser uno que el modelo no conozca de su entrenamiento (privado o reciente); si no, B puede responder de memoria.
2. **Wiki.** `init --local`, ingesta por referencia con `/wiki:ingest-collection --manifest-only` y `/wiki:compile`. Se anota el coste de construirla.
3. **Batería.** Las preguntas se escriben antes de ejecutar nada, cada una con su respuesta esperada comprobada en el código de ese commit. Tipos:
   - localización (dónde se hace algo);
   - comportamiento (qué ocurre cuando…);
   - transversales (arquitectura, flujo entre módulos);
   - inexistentes (algo que el proyecto no hace);
   - cambio reciente (la respuesta cambió en el último commit, para P4).
4. **Condiciones.** A y B con el mismo modelo y harness. En B, `.wiki/` se retira de la copia de trabajo; no basta con pedir que se ignore. Cada pregunta se hace en una sesión nueva.
5. **Repeticiones.** Al menos tres por pregunta y condición.
6. **Corrección.** Contra la respuesta esperada, sin saber de qué condición viene cada respuesta.
7. **Medidas.** Acierto, tokens, llamadas a herramientas y tiempo por pregunta; aparte, coste de construir la wiki y de ponerla al día.

## Assumptions

- **La ingesta por referencia es viable.** Lo respalda el topic `incremental-repo-ingest`: [Ingesta incremental de repos git](../../../incremental-repo-ingest/wiki/topics/ingesta-incremental-de-repos-git.md). Allí está probada, con un repositorio de prueba, la generación del manifiesto inicial y de los manifiestos delta sin copiar código. No está probada la compilación sobre un repositorio real; este experimento sería la primera vez.
- **La wiki se mantiene al día.** Quién la actualiza y cuándo queda fuera de la tesis.

## Scope Boundary

Fuera de la tesis:

- El comportamiento con una wiki que no está al día.
- El mecanismo de ingesta y de actualización (ver Assumptions).
- Las tareas que modifican código. El protocolo mide preguntas y respuestas, que es solo una parte de «el trabajo de un LLM sobre un proyecto».
- Wikis de conocimiento general no ligadas a un repositorio.

Tipo de evidencia previsto: un experimento propio con el protocolo de arriba. La literatura sobre contexto precomputado para agentes de código sería un complemento.

## Evidence For

- **Experimento low (HikariCP, 9 708 líneas), acierto.** Con `/wiki:query`, 39 de 39 respuestas correctas; sin `.wiki/`, 36 de 39. Los tres fallos sin wiki son una misma pregunta que el modelo respondió de memoria sin leer el código. Fuerza: débil (un proyecto, una pregunta decide la diferencia). [Nota del experimento](../../raw/notes/2026-12-22-experimento-low-hikaricp.md)
- **Experimento low, P4.** Tras un commit de cambio y la compilación del manifiesto delta, las 6 respuestas con wiki dieron el comportamiento nuevo. Fuerza: moderada para este tamaño. [Nota del experimento](../../raw/notes/2026-12-22-experimento-low-hikaricp.md)
- **Experimento medium (mybatis-3, 40 139 líneas), P4.** Tras el commit de cambio y la compilación del delta, las 6 respuestas con wiki dieron el comportamiento nuevo. Poner la wiki al día costó casi lo mismo que en low (2,06 frente a 1,86 USD). Fuerza: moderada. [Nota del experimento](../../raw/notes/2026-12-22-experimento-medium-mybatis.md)
- **Experimento medium con proyecto desconocido (fetcharr, 34 183 líneas, qwen3.8-flash), coste.** Con wiki cada pregunta costó de media un 70 % menos (0,0050 frente a 0,0165 USD). La mayor parte sale de una pregunta sobre algo inexistente, en la que el modelo sin wiki buscó sin parar; sin ella la ventaja es del 15 % y la mediana es igual. Fuerza: débil. [Nota del experimento](../../raw/notes/2026-12-23-experimento-medium-fetcharr-qwen.md)
- **El mismo experimento, P3 y P4.** En las preguntas transversales la wiki costó menos de la mitad y dio 8 de 9 correctas frente a 5 de 9 (los parciales sin wiki son omisiones). Las 6 respuestas sobre el commit de cambio fueron correctas. Fuerza: moderada. [Nota del experimento](../../raw/notes/2026-12-23-experimento-medium-fetcharr-qwen.md)

## Evidence Against

- **Experimento low, coste.** Con wiki cada pregunta costó 0,42 USD de media y 174 596 tokens de entrada; sin wiki, 0,24 USD y 96 895. La wiki fue más barata en 2 de 13 preguntas. Construirla y ponerla al día costó 10,60 USD más. Fuerza: moderada para este tamaño. [Nota del experimento](../../raw/notes/2026-12-22-experimento-low-hikaricp.md)
- **Experimento medium, acierto y coste.** Empate en acierto (39 de 39 con wiki y sin ella). Con wiki cada pregunta costó 0,51 USD y sin wiki 0,23; la wiki no fue más barata en ninguna de las 13 preguntas. Con cuatro veces más código que en low, el coste sin wiki no subió y el coste con wiki subió un 21 %. Construir la wiki costó 30,89 USD. Fuerza: moderada. [Nota del experimento](../../raw/notes/2026-12-22-experimento-medium-mybatis.md)
- **Experimento medium con proyecto desconocido, errores de la wiki.** La compilación dejó una afirmación falsa y las tres respuestas con wiki a esa pregunta la repitieron; sin wiki, las tres fueron correctas. En conjunto el acierto empata (33 y 32 de 39). Fuerza: moderada, porque muestra el mecanismo directamente. [Nota del experimento](../../raw/notes/2026-12-23-experimento-medium-fetcharr-qwen.md)

Pendientes: tamaños high y xhigh.

## Nuances & Caveats

Limitaciones conocidas antes de investigar:

- **A y B difieren en dos cosas a la vez:** el contenido de la wiki y el procedimiento de `/wiki:query`. Una tercera condición, la pregunta directa con `.wiki/` presente, permitiría separarlas.
- **El coste de la caché no entra en el veredicto.** La tesis no afirma que la wiki compense lo que cuesta construirla y actualizarla. Con las medidas del paso 7 se puede calcular a partir de cuántas preguntas compensa.
- **Un proyecto y un modelo no generalizan.** El resultado valdrá para ese proyecto, ese modelo y esa forma de compilar.

- **El modelo puede responder de memoria sobre un proyecto público.** Sin código acertó 7 de 13 preguntas en low y 11 de 13 en medium. Eso reduce lo que la wiki puede aportar y explica el único fallo de la condición sin wiki.
- **Una wiki al día puede ser falsa.** Estar compilada en `HEAD` no garantiza que lo escrito sea correcto: un error de compilación se sirve con la misma seguridad que un acierto, y `/wiki:query` no lo contrasta con el código.
- **El caso favorable no está aislado.** La ejecución donde la wiki abarata cambia a la vez proyecto, modelo, harness y corrector respecto a la de mybatis-3.
- **Preguntar no es trabajar sobre el proyecto.** La tarea de la prueba debe ser la misma actividad de la que habla la tesis; por indicación del autor, desde el 2026-12-23 se mide con cambios reales y no con preguntas. [Lecciones](../../raw/notes/2026-12-23-ll-medir-wiki-local-con-cambios-reales.md)
- **Tener la wiki no es usarla.** En cada ejecución hay que verificar en las trazas que el modelo la consulta; con una indicación débil la ignoró. [Lecciones](../../raw/notes/2026-12-23-ll-medir-wiki-local-con-cambios-reales.md)

(más, durante la investigación)

## Verdict

**Status**: Investigating — en pausa desde el 2026-12-24 por decisión del autor, sin veredicto. Cómo retomarla: [tarea del inventario](../../inventory/candidates/terminar-la-primera-pasada-de-cambios-reales-sobre-ai-dial-core.md).

## See Also

- [[medir-si-una-wiki-ayuda-a-un-llm|Cómo medir si una wiki local ayuda a un LLM]] ([Cómo medir si una wiki local ayuda a un LLM](../topics/medir-si-una-wiki-ayuda-a-un-llm.md)) — guía de método para esta prueba
