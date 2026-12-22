---
title: "Manifiesto delta"
category: concept
sources:
  - raw/notes/2026-12-22-experiment-git-delta-manifest.md
  - raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md
  - raw/articles/2026-12-22-git-diff-tree-and-diff-manual.md
  - raw/repos/2026-12-22-git-wiki-skill-last-commit.md
  - raw/articles/2026-12-22-karpathy-llm-wiki-gist.md
  - raw/papers/2026-12-22-xue-llm-commit-message-what-vs-why.md
created: 2026-12-22
updated: 2026-12-22
tags: [delta-manifest, git-diff-tree, immutable-sources, llm-wiki, checkpoint]
aliases: [delta manifest, diff como fuente, manifiesto incremental]
confidence: medium-high
volatility: warm
summary: "Un manifiesto delta es una fuente raw inmutable que registra qué rutas cambiaron entre el último commit ingerido y el actual, con sus blob SHA y los asuntos de los commits, sin hunks ni código. Convierte el diff en una fuente nueva que la compilación incremental de llm-wiki recoge sola. Es una propuesta de esta wiki, probada con un prototipo."
---

# Manifiesto delta

> El manifiesto delta lleva el diff entre dos commits al modelo de fuentes inmutables de llm-wiki. En lugar de un listado completo del árbol, contiene solo las filas que cambiaron desde el manifiesto anterior. Es la pieza que falta en el plugin y la respuesta directa a "el diff con el commit actual sería una nueva fuente".

## Qué contiene

El frontmatter es el de un manifiesto de colección normal. Importan cinco campos; los cuatro últimos son añadidos:

| Campo | Significado |
|---|---|
| `revision` | commit actual; pasa a ser el checkpoint |
| `base_revision` | commit del manifiesto anterior |
| `manifest_kind` | `baseline` o `delta` |
| `seq` | número de orden dentro de la colección |
| `supersedes` | ruta raw del manifiesto anterior, igual que usa `/wiki:refresh` |

El cuerpo tiene dos secciones. La primera lista los commits entre base y actual con su fecha y asunto. La segunda es una tabla con una fila por ruta cambiada:

```markdown
| Status | Path | Blob SHA | Previous path | Previous blob SHA |
|---|---|---|---|---|
| M | `a.py` | `a3a461d7…` | — | `926848f8…` |
| R | `c.py` | `66618ad0…` | `b.py` | `66618ad0…` |
| D | `docs/x.md` | — | — | `5d909cd7…` |
| A | `new.py` | `14be37dc…` | — | — |
```

Sale de una sola orden, `git diff-tree -r -M100% --no-commit-id --no-abbrev <base> <actual>`, cuya salida ya trae estado y los dos blob SHA por ruta.

## Por qué no lleva hunks

Un hunk es código. Guardarlo en `raw/` sería copiar, que es justo lo que se quiere evitar, y además no hace falta: con base, actual y ruta, `git diff <base> <actual> -- <ruta>` lo reproduce cuando se necesite. Hay también una razón de calidad. Los estudios sobre LLM y diffs encuentran que el diff aislado sirve para describir qué cambió y mucho menos para explicar por qué, y que un diff grande que mezcla varios cambios desvía la atención del modelo. Por eso el delta funciona como índice de qué revisar, y la compilación lee el fichero actual, como detalla [[compilacion-incremental-por-delta|Compilación incremental por delta]] ([Compilación incremental por delta](compilacion-incremental-por-delta.md)).

La lista de commits cubre parte del porqué sin coste: los asuntos están en los objetos commit, que un clon sin blobs ya tiene.

## El checkpoint es el propio manifiesto

No hay fichero de estado. El último commit ingerido es el `revision` del manifiesto con mayor `seq` de la colección. Como `raw/` es inmutable y solo crece, el checkpoint no puede desincronizarse de lo ingerido, y viaja con el hub en git. Es la misma idea que el `log.md` solo-anexable del patrón original, aplicada a una fuente que cambia; ese patrón da por hecho que las fuentes solo se añaden y no dice nada de diffs. Otras herramientas guardan un único SHA mutable, como el `last_commit` de la skill git-wiki; ninguna de las revisadas guarda el diff como fuente.

Detalles en [[checkpoint-ultimo-commit-ingerido|Checkpoint del último commit ingerido]] ([Checkpoint del último commit ingerido](checkpoint-ultimo-commit-ingerido.md)).

## Encaje con llm-wiki 1.0.0

Verificado con el prototipo `git-delta-manifest.sh`:

- El primer run produce un baseline con la misma tabla `| Path | Blob SHA |` que `--manifest-only`.
- Un run sin cambios no escribe nada.
- Los campos extra del frontmatter no generan avisos en `llm-wiki lint`.
- Un fallo a mitad no deja fichero, así que el checkpoint no avanza.

Limitaciones conocidas del plugin que afectan al delta:

- Los manifiestos están exentos de la comprobación de cobertura de lint, de modo que lint no avisa si un delta se quedó sin compilar.
- La compilación incremental compara fechas (`ingested` frente a `Last compiled`), con resolución de un día. Un delta ingerido el mismo día que la última compilación puede quedar fuera; `/wiki:compile --source <ruta>` evita la ambigüedad.

## Renombrados

Con `-M100%` git empareja solo renombrados exactos, que decide comparando SHA. Un fichero movido y editado a la vez aparece como una fila `D` y otra `A`. Detectarlo como renombrado exige el umbral por defecto del 50 %, que obliga a descargar los blobs candidatos. El prototipo elige no descargar.

## See Also

- [[manifiesto-git-por-referencia|Manifiesto git por referencia]] ([Manifiesto git por referencia](manifiesto-git-por-referencia.md)) — el formato base del que deriva
- [[checkpoint-ultimo-commit-ingerido|Checkpoint del último commit ingerido]] ([Checkpoint del último commit ingerido](checkpoint-ultimo-commit-ingerido.md)) — validación del commit base antes de calcular el delta
- [[delta-barato-con-clon-blobless|Delta barato con clon blobless]] ([Delta barato con clon blobless](delta-barato-con-clon-blobless.md)) — por qué el cálculo no descarga contenido
- [[limites-del-diff-como-fuente|Límites del diff como fuente]] ([Límites del diff como fuente](limites-del-diff-como-fuente.md)) — dónde falla el enfoque
- [[ingesta-incremental-de-repos-git|Ingesta incremental de repos git]] ([Ingesta incremental de repos git](../topics/ingesta-incremental-de-repos-git.md)) — el procedimiento completo

## Sources

- [Experimento](../../raw/notes/2026-12-22-experiment-git-delta-manifest.md) — formato generado, comportamiento del prototipo y resultado de lint
- [nvk/llm-wiki v1.0.0](../../raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md) — formato de manifiesto, `supersedes`, reglas de compile y lint
- [git-diff-tree y git-diff](../../raw/articles/2026-12-22-git-diff-tree-and-diff-manual.md) — formato raw y umbrales de renombrado
- [Skill git-wiki](../../raw/repos/2026-12-22-git-wiki-skill-last-commit.md) — alternativa con un único `last_commit` mutable
- [LLM Wiki de Karpathy](../../raw/articles/2026-12-22-karpathy-llm-wiki-gist.md) — fuentes inmutables y log solo-anexable; no contempla fuentes cambiantes
- [Xue et al. y CoRaCMG](../../raw/papers/2026-12-22-xue-llm-commit-message-what-vs-why.md) — el diff describe el qué mejor que el porqué
