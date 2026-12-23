---
title: "Ingesta incremental de repositorios de código"
summary: "Cómo ingerir un repositorio git cambiante en una wiki llm-wiki por referencia y compilar de forma incremental a partir del diff entre commits."
updated: 2026-12-23
---

# Ingesta incremental de repositorios de código

> Cómo ingerir un repositorio git cambiante en una wiki llm-wiki por referencia y compilar de forma incremental a partir del diff entre commits.

Last updated: 2026-12-23

## Statistics

- Sources: 20 raw documents
- Articles: 8 compiled wiki articles
- Outputs: 1 generated artifacts
- Last compiled: 2026-12-23
- Last lint: 2026-12-23

## Quick Navigation

- [All Sources](raw/_index.md)
- [Concepts](wiki/concepts/_index.md)
- [Topics](wiki/topics/_index.md)
- [References](wiki/references/_index.md)
- [Outputs](output/_index.md)

## Start Here

- [Ingesta incremental de repos git](wiki/topics/ingesta-incremental-de-repos-git.md) — la respuesta completa
- [Playbook](output/projects/git-delta-manifest/playbook-ingesta-incremental-repo-2026-12-22.md) — procedimiento y scripts

## Recent Changes

- 2026-12-23: El manifiesto delta pasa a ser un puntero: no guarda el diff ni la lista de rutas, se recalculan con git. La ingesta se puede limitar a directorios o ficheros, y el filtro se recuerda.
- 2026-12-22: Investigación inicial. 19 fuentes ingeridas, 8 artículos compilados, proyecto `git-delta-manifest` con playbook y dos scripts probados.
