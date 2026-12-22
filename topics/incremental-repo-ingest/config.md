---
title: "Ingesta incremental de repositorios de código"
description: "Cómo ingerir un repositorio git cambiante en una wiki llm-wiki por referencia y compilar de forma incremental a partir del diff entre commits."
created: 2026-12-22
freshness_threshold: 70
---

# Wiki Configuration

## Scope

Ingesta por referencia (sin copiar código) de repositorios git que cambian
continuamente, sin depender de tags ni releases: checkpoint del último commit
ingerido, cálculo barato del delta entre commits, manifiestos inmutables como
fuente y compilación incremental de la wiki. Incluye el estado del arte en
sistemas comparables y los modos de fallo del enfoque.

Fuera de alcance: indexado vectorial/RAG de código como fin en sí mismo,
generación de documentación de API y cualquier flujo que copie el código
fuente al hub.

## Conventions

- Idioma de los artículos: español; identificadores, comandos y flags en su
  forma original.
- El código nunca se copia a `raw/`: se cita como
  `<collection>@<commit>:<path>` más el blob SHA.
- Lo verificado empíricamente en una sesión se registra en `raw/notes/` con
  los comandos y la salida relevantes.
