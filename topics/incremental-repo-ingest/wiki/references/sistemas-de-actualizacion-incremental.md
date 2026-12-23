---
title: "Sistemas de actualización incremental"
category: reference
sources:
  - raw/repos/2026-12-22-git-wiki-skill-last-commit.md
  - raw/papers/2026-12-22-repoagent-incremental-doc-update.md
  - raw/articles/2026-12-22-cursor-secure-codebase-indexing.md
  - raw/repos/2026-12-22-sourcegraph-zoekt-delta-builds.md
  - raw/repos/2026-12-22-nx-set-shas-last-successful-base.md
  - raw/articles/2026-12-22-karpathy-llm-wiki-gist.md
  - raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md
  - raw/notes/2026-12-22-research-leads-not-ingested.md
created: 2026-12-22
updated: 2026-12-23
tags: [incremental-update, checkpoint, merkle-tree, prior-art, comparison]
aliases: [estado del arte, comparación de sistemas incrementales]
confidence: medium
volatility: hot
summary: "Tabla comparativa de cómo ocho sistemas actualizan documentación, wikis o índices de código cuando cambia un repositorio: unidad de cambio, estado que persisten, cómo propagan y qué hacen con borrados y renombrados. Ninguno guarda el diff como fuente inmutable."
---

# Sistemas de actualización incremental

> Referencia rápida del estado del arte. Hay dos familias: las que parten de un SHA guardado y un diff de git, y las que comparan hashes de contenido sin depender de un control de versiones.

## Comparación

| Sistema | Unidad de cambio | Estado entre ejecuciones | Propagación | Borrados y renombrados |
|---|---|---|---|---|
| llm-wiki 1.0.0 (`--manifest-only`) | manifiesto completo por revisión | manifiestos inmutables en `raw/repos/` | la compilación incremental por fecha de `ingested` | sin tratamiento específico |
| Skill git-wiki | `git diff --name-status -M <last_commit> HEAD` | `last_commit` en `index.md`; `source_paths` por página | páginas cuyo `source_paths` cambió | marca la página como obsoleta, no borra; renombrados vía `-M` |
| Spec REFRESH (gist) | `git diff --name-status <last_sha>..HEAD` | `repos.json` con `init_sha` y `last_sha` por repositorio | fichero → módulo → dominio → índice | "eliminar o redirigir" la página |
| RepoAgent | objeto AST de los ficheros del commit | jerarquía del proyecto con grafo de referencias | un salto: el objeto y quienes lo referencian | elimina documentación de objetos retirados; renombrados sin describir |
| Cursor | fichero por SHA-256 en árbol de Merkle | árbol de hashes; caché de embeddings por fragmento | solo ramas del árbol cuyo hash difiere | sin concepto de renombrado: baja más alta, barata por la caché |
| Zoekt | diff árbol contra árbol entre commit indexado y actual | commit por rama en los metadatos del índice | ficheros cambiados; lápidas en fragmentos antiguos | lápidas; construcción completa si el delta falla |
| Nx (`nx-set-shas`) | diff desde la última ejecución correcta | historial de CI | proyectos afectados entre base y actual (`nx affected`) | no aplica |
| LLM Wiki (Karpathy) | una fuente nueva | `index.md` y `log.md` solo-anexable | la decide el modelo guiado por el índice | no contempla fuentes que cambian |

## Lecturas de la tabla

- **El estado es pequeño en todas.** Un SHA o una tabla ruta → hash, más un mapa inverso de fuente a artefacto derivado. El mapa inverso es lo que permite propagar y retirar.
- **La propagación está acotada.** Nadie recalcula en cascada sin límite.
- **Borrados y renombrados son el punto flojo.** Las opciones vistas: marcar y dejar decidir a una persona, redirigir, o tratar el renombrado como baja más alta.
- **Todas tienen vuelta atrás a reconstrucción completa.**
- **Ninguna guarda el diff como fuente.** Lo usan para elegir qué releer. El [[puntero-delta|puntero delta]] ([puntero delta](../concepts/puntero-delta.md)) de esta wiki tampoco: guarda como fuente el commit y la orden que lo recalcula, porque en llm-wiki toda afirmación debe trazarse a una fuente raw.

## Pistas no ingeridas como fuente propia

- **Google Code Wiki** y **deepwiki-open**: regeneran todo tras cada cambio.
- **Continue.dev**: clave de caché por hash de contenido con etiquetas por rama.
- **atomicstrata/llm-wiki-compiler**: mapa de propiedad fuente → página y retirada de lo que una fuente deja de sostener.
- **Qoder Repo Wiki**: regenera solo las partes afectadas; límite de 10 000 líneas cambiadas por actualización.

## See Also

- [[checkpoint-ultimo-commit-ingerido|Checkpoint del último commit ingerido]] ([Checkpoint del último commit ingerido](../concepts/checkpoint-ultimo-commit-ingerido.md)) — detalle del estado y su validación
- [[compilacion-incremental-por-delta|Compilación incremental por delta]] ([Compilación incremental por delta](../concepts/compilacion-incremental-por-delta.md)) — reglas de propagación adoptadas aquí
- [[limites-del-diff-como-fuente|Límites del diff como fuente]] ([Límites del diff como fuente](../concepts/limites-del-diff-como-fuente.md)) — por qué todos conservan una reconstrucción completa
- [[ingesta-incremental-de-repos-git|Ingesta incremental de repos git]] ([Ingesta incremental de repos git](../topics/ingesta-incremental-de-repos-git.md)) — el diseño que resulta

## Sources

- [Skill git-wiki y spec REFRESH](../../raw/repos/2026-12-22-git-wiki-skill-last-commit.md) — filas git-wiki y REFRESH
- [RepoAgent](../../raw/papers/2026-12-22-repoagent-incremental-doc-update.md) — fila RepoAgent
- [Cursor](../../raw/articles/2026-12-22-cursor-secure-codebase-indexing.md) — fila Cursor y nota sobre Continue.dev
- [Zoekt](../../raw/repos/2026-12-22-sourcegraph-zoekt-delta-builds.md) — fila Zoekt
- [nx-set-shas](../../raw/repos/2026-12-22-nx-set-shas-last-successful-base.md) — fila Nx
- [LLM Wiki de Karpathy](../../raw/articles/2026-12-22-karpathy-llm-wiki-gist.md) — fila del patrón original
- [nvk/llm-wiki v1.0.0](../../raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md) — fila llm-wiki
- [Pistas de la investigación](../../raw/notes/2026-12-22-research-leads-not-ingested.md) — sistemas vistos de pasada y no ingeridos
