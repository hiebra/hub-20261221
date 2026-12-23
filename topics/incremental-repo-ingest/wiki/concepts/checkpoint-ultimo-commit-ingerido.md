---
title: "Checkpoint del último commit ingerido"
category: concept
sources:
  - raw/articles/2026-12-22-git-gc-update-ref-merge-base-manual.md
  - raw/repos/2026-12-22-nx-set-shas-last-successful-base.md
  - raw/repos/2026-12-22-sourcegraph-zoekt-delta-builds.md
  - raw/repos/2026-12-22-git-wiki-skill-last-commit.md
  - raw/articles/2026-12-22-github-docs-permalinks-and-unreachable-commits.md
  - raw/notes/2026-12-22-experiment-git-delta-manifest.md
created: 2026-12-22
updated: 2026-12-23
tags: [checkpoint, history-rewrite, git-merge-base, git-gc, fallback-ladder]
aliases: [last ingested commit, watermark, cursor de ingesta, commit base]
confidence: high
volatility: cold
summary: "Cómo registrar el último commit ingerido de un repositorio sin tags y seguir siendo correcto cuando la historia se reescribe: guardar el SHA completo en el estado propio, validar existencia y ascendencia en cada ejecución, comparar árbol contra árbol y caer a un baseline nuevo si el commit ya no existe."
---

# Checkpoint del último commit ingerido

> El checkpoint es el SHA del commit hasta el que la wiki ya refleja el repositorio. No necesita tags ni releases: es un valor que guarda el consumidor. Lo delicado no es guardarlo sino comprobar, antes de usarlo, que el commit sigue existiendo y qué relación tiene con el commit actual.

## Dónde guardarlo

Los sistemas incrementales maduros guardan el cursor en su propio estado, no en el repositorio:

- Zoekt, el indexador de búsqueda de código de Sourcegraph, lo guarda por rama en los metadatos de su índice.
- Nx lo deduce del historial de ejecuciones de CI.
- La skill git-wiki lo guarda en el frontmatter de `index.md` como `last_commit`.

En esta wiki el cursor es el `revision` del último [[puntero-delta|puntero delta]] ([puntero delta](puntero-delta.md)), con lo que no hay un valor mutable aparte.

Dos reglas se repiten en esas herramientas:

- **Último correcto, no último visto.** Nx usa el commit de la última ejecución que terminó bien, para que los cambios de ejecuciones fallidas se acumulen en la siguiente. git-wiki avanza `last_commit` solo cuando se ha procesado el conjunto completo de ficheros cambiados.
- **SHA completo.** Cuarenta caracteres hexadecimales, nunca un nombre de rama.

## Validación en tres vías

Antes de calcular un delta hay tres situaciones posibles, y git las distingue con códigos de salida:

| Comprobación | Resultado | Situación | Acción |
|---|---|---|---|
| `git cat-file -e <base>^{commit}` | falla | el commit ya no está | baseline nuevo |
| `git merge-base --is-ancestor <base> <actual>` | 0 | avance normal | delta |
| mismo comando | 1 | historia reescrita o cambio de rama; el commit existe | delta, marcado |

El manual advierte de que `--is-ancestor` devuelve 1 para "no es ancestro" y otro valor distinto de cero para errores, así que no vale tratar cualquier fallo como reescritura.

## El delta no depende de la ascendencia

`git diff A B` compara dos extremos cualesquiera. Mientras el commit base exista, el delta árbol contra árbol es el cambio neto exacto de contenido aunque haya habido rebase, squash o amend. Zoekt se apoya en esto y no hace comprobación de ascendencia alguna. La forma de tres puntos (`A...B`) parte del ancestro común y perdería lo que la reescritura eliminó, así que no sirve aquí.

En el experimento, tras un `commit --amend` sobre el commit base, `--is-ancestor` devolvió 1 y `git diff-tree <base> <actual>` siguió dando el delta correcto.

## Cuándo desaparece el commit base

Un commit que deja de ser alcanzable se poda pasado un tiempo: por defecto, las entradas del reflog inalcanzables caducan a los 30 días y `git gc` elimina objetos sueltos con más de dos semanas. Hay tres defensas:

- **Fijarlo con una referencia propia.** `git gc` conserva todo lo que cuelgue de `refs/*`. `git update-ref refs/wiki/ingested/<colección> <sha>` lo protege sin crear tags. Las notas de git no protegen el objeto.
- **Pedirlo al remoto.** GitHub dice que normalmente no elimina datos inalcanzables. Si se puede descargar por SHA un commit inalcanzable no está verificado.
- **No usar clones superficiales.** Con `--depth` el commit base puede quedar fuera del límite y las consultas de ascendencia dejan de ser fiables.

## Escalera de reserva

Nx documenta una escalera explícita cuando el cursor no vale: SHA de reserva, padre de la punta y, al final, diff contra el árbol vacío, que equivale a reprocesarlo todo. Además expone una señal (`noPreviousBuild`) para que el modo degradado no pase desapercibido. Zoekt cae a una construcción completa ante cualquier error del camino delta y también cuando cambian las opciones del índice o se acumulan demasiados deltas.

De ahí salen dos condiciones de invalidación que un diseño basado solo en commits olvida: cambiar los filtros de rutas y encadenar muchos deltas sin un baseline intermedio. El script de esta wiki cubre la primera: guarda el filtro en el puntero y, si cambia, empieza un baseline.

## See Also

- [[puntero-delta|Puntero delta]] ([Puntero delta](puntero-delta.md)) — donde vive el checkpoint en esta wiki
- [[manifiesto-git-por-referencia|Manifiesto git por referencia]] ([Manifiesto git por referencia](manifiesto-git-por-referencia.md)) — las citas dependen de que el commit siga existiendo
- [[delta-barato-con-clon-blobless|Delta barato con clon blobless]] ([Delta barato con clon blobless](delta-barato-con-clon-blobless.md)) — forma de clon que conserva toda la historia
- [[sistemas-de-actualizacion-incremental|Sistemas de actualización incremental]] ([Sistemas de actualización incremental](../references/sistemas-de-actualizacion-incremental.md)) — comparación del estado que guarda cada herramienta

## Sources

- [Manuales de git: merge-base, gc, update-ref, cat-file](../../raw/articles/2026-12-22-git-gc-update-ref-merge-base-manual.md) — códigos de salida, plazos de poda y protección mediante referencias
- [nx-set-shas](../../raw/repos/2026-12-22-nx-set-shas-last-successful-base.md) — "último correcto" y escalera de reserva
- [Zoekt](../../raw/repos/2026-12-22-sourcegraph-zoekt-delta-builds.md) — cursor en el estado propio y vuelta a construcción completa
- [Skill git-wiki](../../raw/repos/2026-12-22-git-wiki-skill-last-commit.md) — regla de avance del checkpoint
- [GitHub Docs](../../raw/articles/2026-12-22-github-docs-permalinks-and-unreachable-commits.md) — retención de commits inalcanzables
- [Experimento](../../raw/notes/2026-12-22-experiment-git-delta-manifest.md) — comportamiento tras amend y con commit base inexistente
