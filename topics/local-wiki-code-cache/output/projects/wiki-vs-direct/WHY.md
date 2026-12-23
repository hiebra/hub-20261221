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
