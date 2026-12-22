---
title: "Wiki local como caché del código de un proyecto"
description: "Si una wiki local de llm-wiki, cuyo raw referencia el código fuente y está al día con el último commit, facilita el trabajo de un LLM sobre ese proyecto, y cómo comprobarlo."
created: 2026-12-22
freshness_threshold: 70
---

# Wiki Configuration

## Scope

La wiki local (`.wiki/`) de un proyecto de código entendida como caché de
`raw/`: qué aporta a un LLM que trabaja sobre ese proyecto frente a leer el
código directamente, en qué condiciones, y cómo medirlo. Incluye el diseño y
los resultados de los experimentos que comparan `/wiki:query` con preguntas
directas al mismo modelo sin acceso a `.wiki/`.

Fuera de alcance: el mecanismo para ingerir el repositorio por referencia y
mantenerlo al día, que pertenece al topic `incremental-repo-ingest`; wikis de
conocimiento general no ligadas a un repositorio; indexado vectorial salvo
como término de comparación.

## Conventions

- Idioma de los artículos: español; identificadores, comandos y flags en su
  forma original.
- Cada ejecución de un experimento se registra en `raw/notes/` con modelo,
  harness, commit del repositorio, peticiones exactas y salida relevante.
- El código del proyecto medido no se copia al hub: se cita como
  `<collection>@<commit>:<path>`.
