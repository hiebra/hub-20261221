---
title: "Ingesta incremental de repos git"
category: topic
sources:
  - raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md
  - raw/notes/2026-12-23-experiment-git-delta-pointer.md
  - raw/notes/2026-12-22-experiment-git-delta-manifest.md
  - raw/repos/2026-12-22-git-source-diff-in-partial-clone.md
  - raw/articles/2026-12-22-git-gc-update-ref-merge-base-manual.md
  - raw/repos/2026-12-22-git-wiki-skill-last-commit.md
  - raw/papers/2026-12-22-repoagent-incremental-doc-update.md
  - raw/papers/2026-12-22-tan-outdated-code-element-references.md
  - raw/papers/2026-12-22-ou-lapata-hierarchical-merging.md
  - raw/articles/2026-12-22-github-rest-compare-two-commits.md
created: 2026-12-22
updated: 2026-12-23
tags: [incremental-ingest, llm-wiki, delta-manifest, checkpoint, by-reference]
aliases: [ingesta incremental de código, repo cambiante en la wiki, playbook de ingesta]
confidence: medium-high
volatility: warm
summary: "Respuesta a cómo ingerir en llm-wiki un repositorio de código que cambia continuamente, sin tags, sin copiar código y con compilación incremental: un puntero al commit la primera vez y un puntero delta por cada avance, que recalcula los cambios con git sin guardarlos, y compilación dirigida por las citas colección@commit:ruta. La ingesta está probada; la compilación sobre un repositorio real, no."
---

# Ingesta incremental de repos git

> La forma más barata encontrada tiene cuatro piezas: citar el código por commit y ruta en vez de copiarlo, guardar el último commit ingerido dentro de la propia fuente, registrar cada avance como un puntero delta inmutable, y dejar que ese delta seleccione qué artículos revisar leyendo el fichero actual. llm-wiki 1.0.0 aporta la primera pieza; las otras tres caben en un script de unas 100 líneas y unas reglas en la guía de tema, sin modificar el plugin.

## El problema

llm-wiki trata las fuentes como inmutables y compila de forma incremental las que son nuevas. Un repositorio de código no encaja: cambia sin parar, no tiene por qué publicar tags, y copiarlo a `raw/` duplicaría algo que git ya versiona mejor. Hace falta que cada avance del repositorio aparezca como una fuente nueva y pequeña.

## El diseño

**1. Por referencia.** La fuente raw fija un commit; las rutas y el contenido se quedan en git. Los artículos citan `colección@commit:ruta`. Ver [[manifiesto-git-por-referencia|Manifiesto git por referencia]] ([Manifiesto git por referencia](../concepts/manifiesto-git-por-referencia.md)).

**2. Checkpoint sin estado aparte.** El último commit ingerido es el `revision` del puntero más reciente de la colección. Antes de usarlo se comprueba que existe y si sigue siendo ancestro del actual. Ver [[checkpoint-ultimo-commit-ingerido|Checkpoint del último commit ingerido]] ([Checkpoint del último commit ingerido](../concepts/checkpoint-ultimo-commit-ingerido.md)).

**3. El diff como fuente.** Cada ejecución con cambios escribe un [[puntero-delta|puntero delta]] ([puntero delta](../concepts/puntero-delta.md)): el commit nuevo y la orden git que lista los cambios desde el anterior. El diff no se guarda porque se recalcula. La ingesta se puede limitar a directorios o ficheros concretos.

**4. Cálculo sin descargar contenido.** `git diff --name-status -M100%` sobre un clon `--filter=blob:none`, o sobre el checkout local si ya existe. Ver [[delta-barato-con-clon-blobless|Delta barato con clon blobless]] ([Delta barato con clon blobless](../concepts/delta-barato-con-clon-blobless.md)).

**5. Compilación dirigida.** El delta dice qué rutas cambiaron; una búsqueda de las citas dice qué artículos dependen de ellas; cada uno se revisa leyendo el fichero en el commit actual. Ver [[compilacion-incremental-por-delta|Compilación incremental por delta]] ([Compilación incremental por delta](../concepts/compilacion-incremental-por-delta.md)).

## Qué cuesta cada ejecución

| Paso | Coste |
|---|---|
| ¿hay algo nuevo? | un `git fetch` de commits y árboles |
| puntero delta | un fichero de alrededor de 1 kB; cero tokens de modelo |
| compilación | leer la lista de rutas cambiadas, más una lectura de fichero por ruta cambiada que algún artículo cite |
| comprobación de citas | una resolución de SHA por cita; cero tokens |

Nada de esto crece con el tamaño del repositorio.

## Alternativas descartadas

- **Solo `--manifest-only` en cada ejecución.** Funciona hoy sin código adicional, pero cada manifiesto lista el árbol entero y es el modelo quien tiene que comparar dos listados. No da renombrados ni contexto de commits.
- **Guardar la lista de rutas cambiadas.** Fue la primera versión de este diseño. Es redundante: se deriva de los dos commits.
- **Guardar el diff con hunks.** Copia código y da al modelo la entrada que peor interpreta.
- **Un `last_commit` mutable en un fichero.** Es lo que hacen otras herramientas. En llm-wiki dejaría las afirmaciones sin fuente raw que citar y un estado que puede desincronizarse.
- **API de comparación de la forja.** Recorta en 300 ficheros sin avisar.
- **Adaptador privado de llm-wiki.** Su registro es local a la máquina; no sobrevive a un contenedor efímero.
- **Registro de datasets.** Está pensado para datos tabulares consultados en su sitio, no para árboles de código.

## Qué está verificado y qué no

Verificado en esta wiki con un repositorio de prueba: generación de baseline y delta, ausencia de descargas de blobs, renombrados exactos, historia reescrita, commit base inexistente, clon superficial, fallo sin efectos, lint limpio y comprobación de citas.

Sin verificar:

- La compilación con estas reglas sobre un repositorio real y su calidad frente a recompilar todo.
- El comportamiento contra GitHub o GitLab, en particular si sirven por SHA un commit inalcanzable.
- Cuánto se degrada una wiki tras muchas rondas incrementales; no hay medida publicada.

Los riesgos conocidos y sus medidas están en [[limites-del-diff-como-fuente|Límites del diff como fuente]] ([Límites del diff como fuente](../concepts/limites-del-diff-como-fuente.md)).

## Puesta en práctica

El procedimiento paso a paso, el script y las reglas para la guía de tema están en el proyecto [`output/projects/git-delta-manifest/`](../../output/projects/git-delta-manifest/playbook-ingesta-incremental-repo-2026-12-22.md).

## See Also

- [[manifiesto-git-por-referencia|Manifiesto git por referencia]] ([Manifiesto git por referencia](../concepts/manifiesto-git-por-referencia.md)) — pieza 1
- [[checkpoint-ultimo-commit-ingerido|Checkpoint del último commit ingerido]] ([Checkpoint del último commit ingerido](../concepts/checkpoint-ultimo-commit-ingerido.md)) — pieza 2
- [[puntero-delta|Puntero delta]] ([Puntero delta](../concepts/puntero-delta.md)) — pieza 3
- [[delta-barato-con-clon-blobless|Delta barato con clon blobless]] ([Delta barato con clon blobless](../concepts/delta-barato-con-clon-blobless.md)) — pieza 4
- [[compilacion-incremental-por-delta|Compilación incremental por delta]] ([Compilación incremental por delta](../concepts/compilacion-incremental-por-delta.md)) — pieza 5
- [[limites-del-diff-como-fuente|Límites del diff como fuente]] ([Límites del diff como fuente](../concepts/limites-del-diff-como-fuente.md)) — riesgos
- [[sistemas-de-actualizacion-incremental|Sistemas de actualización incremental]] ([Sistemas de actualización incremental](../references/sistemas-de-actualizacion-incremental.md)) — estado del arte

## Sources

- [nvk/llm-wiki v1.0.0](../../raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md) — lo que el plugin ya ofrece y lo que le falta
- [Experimento con punteros](../../raw/notes/2026-12-23-experiment-git-delta-pointer.md) — comportamiento del script
- [Experimento inicial](../../raw/notes/2026-12-22-experiment-git-delta-manifest.md) — comportamiento de git
- [Código y pruebas de git](../../raw/repos/2026-12-22-git-source-diff-in-partial-clone.md) — cálculo del delta sin contenido
- [Manuales de git](../../raw/articles/2026-12-22-git-gc-update-ref-merge-base-manual.md) — validación del commit base
- [Skill git-wiki](../../raw/repos/2026-12-22-git-wiki-skill-last-commit.md) — alternativa con SHA mutable
- [RepoAgent](../../raw/papers/2026-12-22-repoagent-incremental-doc-update.md) — el cambio como disparador
- [Tan, Wagner y Treude](../../raw/papers/2026-12-22-tan-outdated-code-element-references.md) — necesidad de la comprobación de citas
- [Ou y Lapata](../../raw/papers/2026-12-22-ou-lapata-hierarchical-merging.md) — necesidad de releer la fuente
- [API de comparación de GitHub](../../raw/articles/2026-12-22-github-rest-compare-two-commits.md) — recorte de la lista de ficheros
