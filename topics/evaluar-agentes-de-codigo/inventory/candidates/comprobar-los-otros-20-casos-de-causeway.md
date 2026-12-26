---
title: "Comprobar los otros 20 casos de Causeway"
kind: task
status: active
priority: p1
created: 2026-12-26
updated: 2026-12-26
last_checked: 2026-12-26
next_action: "Comprobar que los tests de los otros 20 casos de Causeway fallan antes del cambio y pasan después."
sources:
  - raw/notes/2026-12-26-causeway-primer-caso.md
  - raw/notes/2026-12-26-decisiones-de-la-bateria.md
tags: [bateria, causeway, tests, sin-red]
confidence: high
summary: "Hay 21 casos candidatos en Apache Causeway y uno comprobado. Faltan los otros 20 y, después, montar la ejecución aislada con el modelo on-prem."
---

# Comprobar los otros 20 casos de Causeway

## Why Track This

Son la base de la [batería](../../wiki/topics/bateria-de-casos-desde-openspec.md).
Un caso no vale hasta que se ve que su juez distingue entre hecho y sin hacer.

## Current State

Comprobado uno, `guard-service-selection-during-context-shutdown`. La lista, con
sus commits, tests y escenarios, está en
`output/projects/bateria-openspec/data/causeway-casos.tsv`.

## Next Action

1. Escribir un script que haga con cada caso lo que se hizo con el primero, según
   la [nota](../../raw/notes/2026-12-26-causeway-primer-caso.md): tests nuevos o modificados del
   change, en la versión de antes y en la de después, sin conexión la segunda
   vez.
2. Con cada caso, anotar si vale y por qué no. Mirar si sus tests usan clases que
   la spec no nombra: esos necesitan tests derivados.
3. `reconcile-command-reference-data` tiene 12 commits de código y 216 ficheros;
   probablemente no sirva.
4. Guardar los resultados en una nota nueva de `raw/notes/`.

## Notes

- No gasta cuota de modelos: solo compila y ejecuta tests.
- Después quedaría elegir el modelo on-prem y montar la ejecución aislada. Hay un
  aislamiento de disco y red ya probado, para otro proyecto, en
  `topics/local-wiki-code-cache/output/projects/wiki-vs-direct/code/sdd/sandbox.sh`.
- Para dar variedad, los siguientes candidatos están en
  `output/projects/bateria-openspec/data/candidatos-jvm.tsv`.
