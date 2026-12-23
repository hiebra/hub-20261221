---
title: "Puntero delta"
category: concept
sources:
  - raw/notes/2026-12-23-experiment-git-delta-pointer.md
  - raw/notes/2026-12-22-experiment-git-delta-manifest.md
  - raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md
  - raw/articles/2026-12-22-git-diff-tree-and-diff-manual.md
  - raw/repos/2026-12-22-git-wiki-skill-last-commit.md
  - raw/articles/2026-12-22-karpathy-llm-wiki-gist.md
  - raw/papers/2026-12-22-xue-llm-commit-message-what-vs-why.md
created: 2026-12-22
updated: 2026-12-23
tags: [delta-pointer, git-diff-tree, immutable-sources, llm-wiki, checkpoint]
aliases: [manifiesto delta, delta pointer, diff como fuente, manifiesto incremental]
confidence: medium-high
volatility: warm
summary: "Un puntero delta es una fuente raw inmutable de alrededor de 1 kB que fija el nuevo commit ingerido y lleva la orden git que recalcula los cambios desde el puntero anterior. No guarda ni el diff ni la lista de rutas, porque se derivan de los dos commits. La compilación de llm-wiki lo recoge como una fuente nueva."
---

# Puntero delta

> El puntero delta lleva el avance de un repositorio al modelo de fuentes inmutables de llm-wiki. No guarda el diff: guarda el commit nuevo y la orden que recalcula los cambios. Es la respuesta mínima a "el diff con el commit actual sería una nueva fuente".

## Qué contiene

Además de los campos obligatorios de toda fuente raw:

| Campo | Significado |
|---|---|
| `revision` | commit actual; pasa a ser el checkpoint |
| `manifest_kind` | `baseline` o `delta` |
| `seq` | número de orden dentro de la colección |
| `supersedes` | ruta raw del puntero anterior, igual que usa `/wiki:refresh` |
| `pathspec` | directorios o ficheros a los que se limita la ingesta, si los hay |

El cuerpo lleva las órdenes ya resueltas, para que el compilador no tenga que abrir otro fichero:

```bash
git diff --name-status -M100% <base> <actual>
git log --no-merges --oneline <base>..<actual>
```

El baseline es igual, con una orden que lista todas las rutas del commit.

## Limitar la ingesta a directorios o ficheros

El filtro usa la sintaxis de pathspec de git: directorios (`src/`), ficheros (`docs/api.md`) y exclusiones (`:!src/gen/`). Se guarda en el puntero y se reutiliza en las ejecuciones siguientes. Los commits que solo tocan otras rutas no generan puntero.

Cambiar el filtro produce un baseline nuevo. Un delta no bastaría: los ficheros de un directorio recién añadido que no cambiaron desde el commit base no aparecerían en él.

## Qué no guarda y por qué

Dos commits determinan su diff. Mientras existan, todo lo demás se deriva:

- **La lista de rutas y los blob SHA.** Salen de la primera orden, que solo lee árboles.
- **Los asuntos de los commits.** Salen de la segunda. Aportan parte del porqué, que el diff no explica.
- **El commit base como campo.** Es el `revision` del puntero que indica `supersedes`.
- **Los hunks.** Son código, y copiarlo es lo que se quiere evitar. Además, los estudios sobre LLM y diffs encuentran que el diff sirve para describir qué cambió y mucho menos por qué. La compilación lee el fichero actual, como detalla [[compilacion-incremental-por-delta|Compilación incremental por delta]] ([Compilación incremental por delta](compilacion-incremental-por-delta.md)).

Guardar la lista tendría además un coste: el protocolo de compile lee entera cada fuente nueva, y un listado completo de un repositorio grande gastaría contexto en hashes.

Lo que se pierde: si el commit base desaparece, tampoco queda registro de qué cambió. La salida es la misma con o sin lista, un baseline nuevo.

## El checkpoint es el propio puntero

No hay fichero de estado. El último commit ingerido es el `revision` del puntero con mayor `seq` de la colección. Como `raw/` es inmutable y solo crece, el checkpoint no puede desincronizarse de lo ingerido, y viaja con el hub en git. Es la misma idea que el `log.md` solo-anexable del patrón original, aplicada a una fuente que cambia; ese patrón da por hecho que las fuentes solo se añaden y no dice nada de diffs. Otras herramientas guardan un único SHA mutable, como el `last_commit` de la skill git-wiki; ninguna de las revisadas guarda el diff como fuente.

Detalles en [[checkpoint-ultimo-commit-ingerido|Checkpoint del último commit ingerido]] ([Checkpoint del último commit ingerido](checkpoint-ultimo-commit-ingerido.md)).

## Encaje con llm-wiki 1.0.0

Verificado con el prototipo `git-delta-manifest.sh`:

- Un run sin cambios en las rutas elegidas no escribe nada.
- Un manifiesto con tabla de la versión anterior sirve como base de un puntero.
- Los campos extra del frontmatter no generan avisos en `llm-wiki lint`.
- Un fallo a mitad no deja fichero, así que el checkpoint no avanza.

Limitaciones conocidas del plugin que afectan al delta:

- Los punteros llevan la etiqueta `collection-manifest` y están exentos de la comprobación de cobertura de lint, de modo que lint no avisa si un delta se quedó sin compilar.
- La compilación incremental compara fechas (`ingested` frente a `Last compiled`), con resolución de un día. Un delta ingerido el mismo día que la última compilación puede quedar fuera; `/wiki:compile --source <ruta>` evita la ambigüedad.
- `/wiki:compile` no tiene git entre sus herramientas preaprobadas, así que la primera orden puede pedir permiso.

## Renombrados

Con `-M100%` git empareja solo renombrados exactos, que decide comparando SHA. Un fichero movido y editado a la vez aparece como una línea `D` y otra `A`. Detectarlo como renombrado exige el umbral por defecto del 50 %, que obliga a descargar los blobs candidatos. El prototipo elige no descargar.

## See Also

- [[manifiesto-git-por-referencia|Manifiesto git por referencia]] ([Manifiesto git por referencia](manifiesto-git-por-referencia.md)) — el formato oficial, que sí guarda el listado
- [[checkpoint-ultimo-commit-ingerido|Checkpoint del último commit ingerido]] ([Checkpoint del último commit ingerido](checkpoint-ultimo-commit-ingerido.md)) — validación del commit base antes de calcular el delta
- [[delta-barato-con-clon-blobless|Delta barato con clon blobless]] ([Delta barato con clon blobless](delta-barato-con-clon-blobless.md)) — por qué el cálculo no descarga contenido
- [[limites-del-diff-como-fuente|Límites del diff como fuente]] ([Límites del diff como fuente](limites-del-diff-como-fuente.md)) — dónde falla el enfoque
- [[ingesta-incremental-de-repos-git|Ingesta incremental de repos git]] ([Ingesta incremental de repos git](../topics/ingesta-incremental-de-repos-git.md)) — el procedimiento completo

## Sources

- [Experimento con punteros](../../raw/notes/2026-12-23-experiment-git-delta-pointer.md) — formato, comportamiento del script y resultado de lint
- [Experimento inicial](../../raw/notes/2026-12-22-experiment-git-delta-manifest.md) — versión anterior con tabla y pruebas de git
- [nvk/llm-wiki v1.0.0](../../raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md) — formato de manifiesto, `supersedes`, reglas de compile y lint
- [git-diff-tree y git-diff](../../raw/articles/2026-12-22-git-diff-tree-and-diff-manual.md) — formato raw y umbrales de renombrado
- [Skill git-wiki](../../raw/repos/2026-12-22-git-wiki-skill-last-commit.md) — alternativa con un único `last_commit` mutable
- [LLM Wiki de Karpathy](../../raw/articles/2026-12-22-karpathy-llm-wiki-gist.md) — fuentes inmutables y log solo-anexable; no contempla fuentes cambiantes
- [Xue et al. y CoRaCMG](../../raw/papers/2026-12-22-xue-llm-commit-message-what-vs-why.md) — el diff describe el qué mejor que el porqué
