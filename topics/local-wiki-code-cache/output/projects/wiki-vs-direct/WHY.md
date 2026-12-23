# Wiki frente a pregunta directa

Objetivo: comprobar con ejecuciones reales la tesis
[wiki local como caché del código](../../../wiki/theses/wiki-local-como-cache-del-codigo.md).
Se hace la misma batería de preguntas al mismo modelo en dos condiciones:
con `/wiki:query` sobre un proyecto que tiene `.wiki/` al día, y con la
pregunta directa sobre el mismo proyecto sin `.wiki/`. Se repite con proyectos
Java Maven de cuatro tamaños (low, medium, high, xhigh).

## Contenido

- `code/ask.sh` — un turno de Claude Code sin interfaz en un directorio.
- `code/ask-opencode.sh` — lo mismo con OpenCode y `hiebra/llm-wiki`.
- `code/run.py` — todas las preguntas, en cada condición, con repeticiones.
- `code/summarize.py` — coste, tokens y llamadas a herramientas por turno.
- `code/grade.py` — corrección contra la respuesta esperada, sin ver la condición.
- `code/setup-wiki.sh` — wiki local con guía de compilación y manifiesto inicial.
- `code/report.py` — tablas de resultados de una ejecución.
- `data/<tamaño>-<proyecto>/` — preguntas con su respuesta esperada, tabla de
  turnos, respuestas, correcciones y copia de la wiki generada.

## Estado

- low (HikariCP): hecho el 2026-12-22. Resultados en `raw/notes/2026-12-22-experimento-low-hikaricp.md`.
- medium (mybatis-3): hecho el 2026-12-22. Resultados en `raw/notes/2026-12-22-experimento-medium-mybatis.md`.
- medium con proyecto desconocido (fetcharr, OpenCode Go, qwen3.8-flash): hecho el 2026-12-23. Resultados en `raw/notes/2026-12-23-experimento-medium-fetcharr-qwen.md`.
- high, xhigh: sin empezar.

## Segundo protocolo: cambios reales (desde 2026-12-23)

Las rondas anteriores solo medían consultas. Esta mide trabajo de desarrollo:
reproducir cambios que un proyecto real hizo con OpenSpec.

- **Proyecto:** `epam/ai-dial-core` (Java, desde 2023, unas 105 000 líneas de
  producción, 129 cambios OpenSpec archivados).
- **Tareas:** 8 cambios reales (`data/sdd-dial-core-tasks/`), entre altas,
  modificaciones, correcciones y una baja. El enunciado es el «Why», el «What
  Changes» y los requisitos del cambio; `design.md`, `tasks.md` e «Impact» no
  se dan, porque señalan la solución.
- **Condiciones:** `plain` (solo código), `wiki` (código, `.wiki/` y una
  indicación en el prompt de sistema para usar la skill `wiki-manager` o sus
  comandos) y `qmd` (lo mismo que `wiki`, con la wiki indexada con
  `tobi/qmd`). La documentación de llm-wiki recomienda `qmd` a partir de unos
  100 artículos.
- **Juez:** los tests de API que el proyecto añadió en ese mismo commit, que el
  modelo no ve. Un cambio está resuelto si pasan los que antes fallaban y
  siguen pasando los demás de esas clases.
- **Aislamiento:** cada ejecución tiene su propio disco y red. No ve specs, ni
  el historial, ni otras copias; `plain` no ve la wiki; solo hay salida hacia
  el proveedor del modelo (`code/sdd/sandbox.sh`).
- **Wiki:** compilada en el commit base de la primera tarea y puesta al día en
  orden cronológico antes de cada una.
- **Adaptaciones del proyecto:** jclouds 2.7.0 público en lugar del 2.7.3 de un
  registro privado, y un OpenAPI mínimo en lugar del real, que es una
  especificación.
- **Límite de OpenCode Go:** antes de cada ejecución, y cada minuto mientras
  corre, `code/sdd/allowance.sh` mira el consumo. Si se agota un límite, avisa de
  que seguir puede cobrar extra del saldo («Use balance») y corta la ejecución,
  que se repite después.
