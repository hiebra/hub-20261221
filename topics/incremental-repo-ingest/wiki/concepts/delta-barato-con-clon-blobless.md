---
title: "Delta barato con clon blobless"
category: concept
sources:
  - raw/repos/2026-12-22-git-source-diff-in-partial-clone.md
  - raw/articles/2026-12-22-git-diff-tree-and-diff-manual.md
  - raw/articles/2026-12-22-github-blog-partial-and-shallow-clone.md
  - raw/articles/2026-12-22-github-rest-compare-two-commits.md
  - raw/notes/2026-12-22-experiment-git-delta-manifest.md
created: 2026-12-22
updated: 2026-12-22
tags: [partial-clone, blobless-clone, git-diff-tree, rename-detection, github-api]
aliases: [clon sin blobs, blob:none, partial clone, diff sin contenido]
confidence: high
volatility: cold
summary: "Un clon con --filter=blob:none tiene todos los commits y árboles pero ningún fichero. Sobre él, git diff-tree en formato raw calcula qué rutas cambiaron entre dos commits, con sus blob SHA, sin descargar contenido. Solo bajan blobs los diffs con parche, las estadísticas y la detección de renombrados inexactos."
---

# Delta barato con clon blobless

> Para saber qué cambió entre dos commits no hace falta el contenido de ningún fichero: basta con comparar árboles, que ya llevan el SHA de cada blob. Un clon parcial sin blobs da acceso a toda la historia y a todos los árboles con una fracción del tamaño, y es la forma de tener el repositorio "por referencia".

## La orden

```bash
git diff-tree -r -M100% --no-commit-id --no-abbrev <base> <actual>
```

Cada línea de salida trae modo, blob SHA anterior, blob SHA nuevo, estado (`A`, `M`, `D`, `R`…) y ruta. Altas y bajas llevan un SHA de ceros en el lado ausente. Dos detalles del manual:

- `diff-tree` es fontanería y no detecta renombrados salvo que se pase `-M`.
- Los subárboles con el mismo SHA en ambos lados se saltan sin abrirlos. El coste crece con el número de directorios cambiados, no con el tamaño del repositorio.

`git ls-tree -r <commit>` da el listado completo ruta → blob SHA, también solo con árboles. Sirve para el baseline, pero no acepta exclusiones de ruta (`:!dir/`); un `diff-tree` contra el árbol vacío produce el mismo listado y sí las acepta.

## Qué operaciones descargan contenido

El código de git lo fija en una máscara de formatos y lo cubre con pruebas; el experimento de esta wiki dio los mismos resultados.

| Operación | Descarga blobs |
|---|---|
| `diff-tree --raw`, `--name-only`, `--name-status` | no |
| las mismas con `-M100%` (renombrados exactos) | no |
| `ls-tree -r` | no |
| `-M` con el umbral por defecto del 50 % | sí, los candidatos sin emparejar |
| `-p`, `--stat`, `--numstat`, `--shortstat` | sí, solo las rutas cambiadas |
| `-S`, `-G`, `--break-rewrites` | sí |
| `git show <commit>:<ruta>` | ese blob |

Cuando hay descarga, git agrupa todos los blobs necesarios en una sola negociación. Un fichero grande que no cambió no se descarga nunca.

Medido en el repositorio de prueba: clon blobless de 140 kB frente a 596 kB del original, y cero blobs tras calcular baseline y deltas.

## Forma del clon

| Forma | Contiene | Adecuada aquí |
|---|---|---|
| blobless, `--filter=blob:none` | commits y árboles | sí |
| treeless, `--filter=tree:0` | solo commits | no: cada diff baja árboles bajo demanda |
| superficial, `--depth=N` | historia truncada | no: el commit base puede faltar |

El artículo de GitHub sobre el tema recomienda el clon blobless para clones de larga vida y reserva el superficial para compilaciones que borran el repositorio al terminar. El filtro queda guardado en la configuración, de modo que los `git fetch` posteriores siguen trayendo solo commits y árboles. La contrapartida: cualquier lectura de contenido necesita el remoto en línea.

Si el repositorio ya está clonado en la máquina, se usa tal cual y no hace falta clon alguno.

## Sin clon: útil solo como sonda

- `git ls-remote <url> <ref>` devuelve el SHA de la punta en un viaje. Es la comprobación más barata de si hay algo nuevo.
- La API de comparación de GitHub devuelve los ficheros cambiados con su blob SHA, pero recorta la lista a 300 ficheros para toda la comparación y a 250 commits sin paginar, y no avisa del recorte. La de GitLab puede agotar el tiempo y por defecto compara desde el ancestro común. Ninguna vale como mecanismo único.

## See Also

- [[manifiesto-delta|Manifiesto delta]] ([Manifiesto delta](manifiesto-delta.md)) — el formato en que se guarda la salida de `diff-tree`
- [[checkpoint-ultimo-commit-ingerido|Checkpoint del último commit ingerido]] ([Checkpoint del último commit ingerido](checkpoint-ultimo-commit-ingerido.md)) — por qué un clon superficial rompe el commit base
- [[manifiesto-git-por-referencia|Manifiesto git por referencia]] ([Manifiesto git por referencia](manifiesto-git-por-referencia.md)) — lectura bajo demanda de un fichero citado
- [[limites-del-diff-como-fuente|Límites del diff como fuente]] ([Límites del diff como fuente](limites-del-diff-como-fuente.md)) — coste de no detectar renombrados inexactos

## Sources

- [Código y pruebas de git sobre clones parciales](../../raw/repos/2026-12-22-git-source-diff-in-partial-clone.md) — qué formatos de diff descargan blobs y el atajo por SHA de subárbol
- [git-diff-tree y git-diff](../../raw/articles/2026-12-22-git-diff-tree-and-diff-manual.md) — formato raw, `-M`, `ls-tree`, `ls-remote`
- [GitHub Blog: partial y shallow clone](../../raw/articles/2026-12-22-github-blog-partial-and-shallow-clone.md) — comparación de formas de clon
- [API de comparación de GitHub y GitLab](../../raw/articles/2026-12-22-github-rest-compare-two-commits.md) — límites de 300 ficheros y 250 commits
- [Experimento](../../raw/notes/2026-12-22-experiment-git-delta-manifest.md) — recuento de blobs por operación
