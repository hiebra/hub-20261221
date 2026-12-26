---
title: "Disciplina de commit en SDD"
category: concept
sources:
  - raw/notes/2026-12-26-busqueda-de-fuentes.md
  - raw/notes/2026-12-26-decisiones-de-la-bateria.md
created: 2026-12-26
updated: 2026-12-26
tags: [sdd, git, openspec, intent-driven, spec-as-source, squash]
aliases: [openspec-git-discipline]
confidence: medium
volatility: warm
summary: "Qué tiene que quedar en el historial para recuperar qué se encargó y desde qué código, qué piden openspec-git-discipline y spec-as-source, y qué no garantizan."
---

# Disciplina de commit en SDD

> Para saber qué se le encargó a un agente hace falta que la spec quede guardada antes que el código y en otro commit. Si llegan juntos, no se puede distinguir la spec que se encargó de la que se retocó después de programar.

## Qué piden las skills de intent-driven

El repositorio `intent-driven-dev/intent-driven-template` incluye dos skills que
lo definen. La disciplina está en ellas, no en el esquema `intent-driven`.

- **`openspec-git-discipline`:** la propuesta tiene que estar en `main` antes del
  `apply`; se archiva desde `main` y con el código ya fusionado. El `apply` puede
  hacerse en `main`, en una rama o en un worktree.
- **`spec-as-source`** (opcional): nunca mezclar specs y código en un commit.
  `tasks.md` puede ir con cualquiera de los dos.
- **Preset `basic-with-git-discipline`** (desde el 2026-12-14): antes de cada
  `apply` compara la spec de la rama con la de `main`, y se detiene si difieren.
  Avisa, no bloquea, y requiere OpenSpec 2.4.0.

## Qué garantiza y qué no

- **Garantiza los encargos,** también con *squash*: como cada versión de la spec
  llega a `main` antes de su `apply`, la fusión del código no la arrastra.
- **No garantiza el resultado de cada `apply`.** Con un `update` en medio, dos
  tandas de código pueden llegar juntas a `main`.
- **No garantiza que se siga.** Son instrucciones para el agente. Cumplen mejor
  las herramientas que hacen los commits por sí mismas.

## See Also

- [[bateria-de-casos-desde-openspec|Batería de casos a partir de changes de OpenSpec]] ([Batería de casos a partir de changes de OpenSpec](../topics/bateria-de-casos-desde-openspec.md)) — para qué se usa aquí

## Sources

- [Búsqueda de fuentes de casos: cifras](../../raw/notes/2026-12-26-busqueda-de-fuentes.md)
- [Decisiones sobre la batería de casos](../../raw/notes/2026-12-26-decisiones-de-la-bateria.md)
