---
title: "Elegir el modelo y probar los casos válidos"
kind: task
status: active
priority: p1
created: 2026-12-26
updated: 2026-12-26
last_checked: 2026-12-26
next_action: "Que el usuario elija el modelo on-prem; después, montar la ejecución aislada y pasar los 5 casos válidos."
sources:
  - raw/notes/2026-12-26-causeway-21-casos-comprobados.md
  - raw/notes/2026-12-26-decisiones-de-la-bateria.md
tags: [bateria, causeway, on-prem, aislamiento]
confidence: medium
summary: "Hay 5 casos de Causeway listos. Falta elegir el modelo, montar la ejecución aislada y ver si los resuelve antes de escribir tests para los demás."
---

# Elegir el modelo y probar los casos válidos

## Why Track This

La [batería](../../wiki/topics/bateria-de-casos-desde-openspec.md) solo sirve si el
modelo resuelve unos casos y otros no. Conviene saberlo con los 5 que ya valen
antes de escribir tests para los otros 16.

## Current State

Casos válidos, los que tienen `validado` = `si` en
`output/projects/bateria-openspec/data/causeway-casos.tsv`. Son pequeños.

## Next Action

1. Elegir el modelo on-prem. Es decisión del usuario.
2. Montar la ejecución aislada. Hay un aislamiento de disco y red ya probado, para
   otro proyecto, en
   `topics/local-wiki-code-cache/output/projects/wiki-vs-direct/code/sdd/sandbox.sh`.
3. Pasar los 5 casos y juzgarlos con sus tests.
4. Según salga:
   - si los resuelve todos, hacen falta casos más grandes: escribir tests para
     los marcados `derivar`;
   - si resuelve unos y otros no, ampliar primero con los 4 `ajustar` y el
     `incompleto`;
   - si los falla todos, probar otro modelo.

## Notes

- El paso 3 sí puede gastar cuota si el modelo se usa a través de un servicio.
- Los tests nuevos se escriben sin mirar la solución.
- Para dar variedad, hay otros proyectos en
  `output/projects/bateria-openspec/data/candidatos-jvm.tsv`.
