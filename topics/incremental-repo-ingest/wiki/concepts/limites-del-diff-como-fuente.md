---
title: "Límites del diff como fuente"
category: concept
sources:
  - raw/papers/2026-12-22-tan-outdated-code-element-references.md
  - raw/papers/2026-12-22-xue-llm-commit-message-what-vs-why.md
  - raw/papers/2026-12-22-ou-lapata-hierarchical-merging.md
  - raw/articles/2026-12-22-git-diff-tree-and-diff-manual.md
  - raw/articles/2026-12-22-github-rest-compare-two-commits.md
  - raw/papers/2026-12-22-repoagent-incremental-doc-update.md
  - raw/repos/2026-12-22-sourcegraph-zoekt-delta-builds.md
created: 2026-12-22
updated: 2026-12-22
tags: [documentation-drift, diff-comprehension, rename-detection, anti-entropy, failure-modes]
aliases: [riesgos del diff incremental, modos de fallo, deriva de documentación]
confidence: medium-high
volatility: warm
summary: "Dónde falla actualizar una wiki a partir del diff entre commits: el diff no explica el porqué, las líneas cambiadas no identifican los artículos afectados, las referencias a código renombrado o borrado caducan en silencio, el parcheo repetido acumula error y la fontanería tiene límites duros. Cada fallo tiene una mitigación barata."
---

# Límites del diff como fuente

> Usar el diff entre commits como unidad de trabajo es barato, pero tiene cinco puntos débiles documentados. Ninguno invalida el enfoque; todos piden una medida concreta.

## 1. El diff dice qué, no por qué

Un estudio revisado por pares sobre generación de mensajes de commit midió, en commits curados de un solo fichero, que los modelos describen el qué mejor que el porqué (2,59 frente a 2,20 sobre 3 en GPT-3.5) y lo atribuye al contexto limitado. Otro análisis de fallos concluye que parte de los errores vienen del propio diff: uno que mezcla varios cambios desvía el foco hacia los secundarios, y la motivación de un cambio de regla de negocio o de un plan de retirada no está en el diff.

Un diff entre el último commit ingerido y el actual abarca muchos commits, así que es el caso mezclado por construcción. Ningún estudio encontrado mide diffs grandes de varios ficheros.

**Medida:** no dar hunks al modelo como fuente principal. Incluir los asuntos de los commits en el [[manifiesto-delta|manifiesto delta]] ([manifiesto delta](manifiesto-delta.md)) y leer el fichero actual.

## 2. Líneas cambiadas no son artículos afectados

El diff lista ficheros de código. No apunta a los artículos que hablan de ellos, ni a los que hablan de código que depende del cambiado. RepoAgent resuelve lo primero con un grafo de referencias y deja lo segundo sin cubrir a propósito.

**Medida:** citas `colección@commit:ruta` en el cuerpo de los artículos como índice inverso, descrito en [[compilacion-incremental-por-delta|Compilación incremental por delta]] ([Compilación incremental por delta](compilacion-incremental-por-delta.md)).

## 3. Las referencias caducan en silencio

Un estudio sobre miles de proyectos de GitHub encontró que el 28,9 % de los más populares tiene hoy al menos una referencia en su documentación a un elemento de código que ya no existe, que el 82,3 % la tuvo en algún momento, y que esas referencias llevan de media más de cuatro años obsoletas. Las causas observadas son renombrados y borrados.

Git agrava el caso del renombrado: no lo almacena, lo infiere por similitud con un umbral del 50 %, y deja de buscar por encima de un límite de candidatos. Un fichero movido y muy editado aparece como un borrado y un alta sin relación.

**Medida:** una pasada determinista que resuelva cada cita contra el commit actual. El detector del estudio es así de simple, y también tiene falsos positivos discutidos, como menciones deliberadas a código retirado.

## 4. Parchear sobre parcheado acumula error

Actualizar el artículo N+1 a partir del artículo N y un resumen del cambio es fusión recursiva de resúmenes, que amplifica las alucinaciones según un trabajo de ACL 2025. Lo que funciona es volver a la fuente en cada paso. Los sistemas incrementales en producción añaden una reconstrucción periódica: Zoekt fuerza una construcción completa cuando se acumulan demasiados deltas, y GraphRAG reconoce que su actualización incremental a veces obliga a recalcular buena parte del índice.

**Medida:** releer el fichero actual en cada revisión y programar un baseline nuevo cada cierto número de deltas.

No hay medida publicada de cuánto se degrada la calidad por ronda incremental.

## 5. Límites duros de la fontanería

- La API de comparación de GitHub recorta a 300 ficheros y 250 commits sin avisar; los ficheros binarios no traen parche.
- Un clon superficial puede no tener el commit base.
- Un force-push seguido de poda deja el commit base inexistente.
- Rutas que contienen `|` o comillas invertidas romperían la tabla Markdown del manifiesto.

**Medida:** git local sobre un clon blobless, validación del commit base y baseline nuevo como reserva, según [[checkpoint-ultimo-commit-ingerido|Checkpoint del último commit ingerido]] ([Checkpoint del último commit ingerido](checkpoint-ultimo-commit-ingerido.md)).

## Lo que queda fuera del alcance del diseño

Los cambios de comportamiento que no tocan el fichero citado. Si un artículo describe una función y cambia algo que esa función llama, ninguna cita queda marcada. Es el mismo hueco que RepoAgent acepta.

## See Also

- [[manifiesto-delta|Manifiesto delta]] ([Manifiesto delta](manifiesto-delta.md)) — por qué no incluye hunks
- [[compilacion-incremental-por-delta|Compilación incremental por delta]] ([Compilación incremental por delta](compilacion-incremental-por-delta.md)) — reglas que aplican estas medidas
- [[delta-barato-con-clon-blobless|Delta barato con clon blobless]] ([Delta barato con clon blobless](delta-barato-con-clon-blobless.md)) — límites de las API de comparación
- [[sistemas-de-actualizacion-incremental|Sistemas de actualización incremental]] ([Sistemas de actualización incremental](../references/sistemas-de-actualizacion-incremental.md)) — cómo tratan otros los borrados y renombrados

## Sources

- [Tan, Wagner y Treude](../../raw/papers/2026-12-22-tan-outdated-code-element-references.md) — prevalencia y persistencia de referencias obsoletas
- [Xue et al. y CoRaCMG](../../raw/papers/2026-12-22-xue-llm-commit-message-what-vs-why.md) — brecha entre qué y porqué; diffs mezclados
- [Ou y Lapata; GraphRAG 1.0](../../raw/papers/2026-12-22-ou-lapata-hierarchical-merging.md) — acumulación de error y recomputación parcial
- [git-diff-tree y git-diff](../../raw/articles/2026-12-22-git-diff-tree-and-diff-manual.md) — renombrados inferidos y su límite
- [API de comparación de GitHub](../../raw/articles/2026-12-22-github-rest-compare-two-commits.md) — recortes de la API
- [RepoAgent](../../raw/papers/2026-12-22-repoagent-incremental-doc-update.md) — hueco de propagación aceptado
- [Zoekt](../../raw/repos/2026-12-22-sourcegraph-zoekt-delta-builds.md) — reconstrucción completa al acumular deltas
