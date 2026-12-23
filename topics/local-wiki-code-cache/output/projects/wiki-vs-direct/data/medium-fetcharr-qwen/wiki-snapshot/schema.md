---
title: "Fetcharr (código fuente) Topic Guide"
schema_state: advisory
created: 2026-12-22
updated: 2026-12-22
summary: "Human-owned topic guide for local vocabulary, relationships, source boundaries, and conventions."
---

# Fetcharr (código fuente) Topic Guide

> This is not a database schema and it does not make existing wiki content invalid.
> It is a human-owned guide for local vocabulary, relationships, source boundaries, and conventions.
> The librarian may propose improvements, but agents should not rewrite this file without explicit approval.

## State

- `schema_state`: `advisory`
- `advisory` means suggestions only.
- Keep this advisory until the librarian's topic-guide suggestions are consistently low-noise.
- `strict` is an advanced, explicit opt-in; it still never permits automatic content rewrites.

## Entity Types

| Type | Meaning |
|------|---------|
| `concept` | Bounded idea or mechanism compiled under `wiki/concepts/`. |
| `topic` | Broad theme or playbook compiled under `wiki/topics/`. |
| `reference` | Curated list, map, standard, or lookup page under `wiki/references/`. |
| `source` | Raw evidence under `raw/`; factual claims should trace back here. |
| `artifact` | Generated output, project file, inventory record, or dataset manifest. |

## Relationship Verbs

- `cites`: article or output cites a raw source.
- `supports`: source or article supports a claim, plan, or decision.
- `contradicts`: source or article conflicts with another claim.
- `supersedes`: newer article/output replaces an older one.
- `depends-on`: artifact or workflow relies on another artifact.
- `implements`: code, output, or project implements a plan.
- `relates-to`: weak relationship used when a stronger verb is not yet justified.

## Source Conventions

- Keep raw sources immutable under `raw/`.
- Compile durable synthesis under `wiki/` with explicit `sources:` frontmatter.
- Keep generated deliverables under `output/`.
- Use inventory for durable tracking state, not factual evidence.
- Use dataset manifests for large, mutable, binary, remote, or query-oriented data.
- El código de fetcharr no se copia a raw/. Se cita en el cuerpo de los artículos
  como `fetcharr@<commit completo>:<ruta>` y se lee con `git show <commit>:<ruta>`
  o directamente del fichero cuando el commit es el actual.
- Los manifiestos de raw/repos/ con `manifest_kind: delta` listan las rutas que
  cambiaron entre `base_revision` y `revision`.

## Compile Guidance

<!-- Record only topic-specific rules that improve article planning. -->
<!-- Examples: one article per mechanism; keep X separate from Y; refer Z claims to another topic. -->
- Shape article cardinality, boundaries, and scope here when this topic needs rules beyond the global defaults.
- This guidance does not redefine global categories or frontmatter and does not exempt raw sources from C6 coverage.
- In advisory mode, compilation explains deliberate deviations; in strict mode, it requests confirmation before writing them.

Al compilar un manifiesto baseline de código:

- Leer el código de producción (`src/main`) listado en el manifiesto; los tests
  solo cuando aclaren un comportamiento.
- Escribir un artículo `topic` con la arquitectura general y el flujo
  principal; un artículo `concept` por cada mecanismo o subsistema con
  comportamiento propio; un artículo `reference` con la configuración
  (parámetros, valores por defecto, reglas de validación) y otro con el mapa de
  paquetes y clases.
- Recoger valores concretos (constantes, valores por defecto, umbrales, nombres
  de propiedades) y condiciones exactas, no solo descripciones generales.
- Citar cada afirmación como `fetcharr@<commit>:<ruta>`.

Al compilar un manifiesto delta:

- Para cada fila, buscar los artículos que citan esa ruta
  (`grep -rl "fetcharr@[0-9a-f]*:<ruta>" wiki/`). Los demás artículos no se tocan.
- Fila M: leer el fichero en `revision`, revisar las afirmaciones y cambiar el
  commit de la cita. Usar `git diff <base_revision> <revision> -- <ruta>` solo
  para orientarse; lo que se escribe sale del fichero actual.
- Fila R: actualizar ruta y commit en las citas. Si el blob SHA es el mismo,
  no releer.
- Fila D: retirar o marcar las afirmaciones. Si un artículo se queda sin citas
  de código, señalarlo para revisión humana; no borrarlo.
- Fila A: añadirla a un artículo existente del mismo módulo si encaja, o
  proponer uno nuevo; si no, solo anotarla.
- Añadir el manifiesto delta a `sources:` de cada artículo modificado.
- Anotar cada delta en wiki/references/fetcharr-historial-de-cambios.md, con el
  rango de commits y una línea por cambio relevante, citando el delta en
  `sources:`.

## Adoption Notes

- Existing articles do not need immediate rewrites to adopt this guide.
- Librarian topic-guide scans should propose changes in `output/schema-proposal-*.md`.
- Promote only the small conventions that fit this topic; delete unused starter rows.
- Prefer staying advisory unless the human explicitly wants stricter convention warnings.
