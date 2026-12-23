#!/usr/bin/env bash
# setup-wiki.sh — give a project checkout a local .wiki/ ready for a first compile.
#   setup-wiki.sh <project-dir> <collection> <title> [ref]
# Creates the init --local structure by hand, adds the by-reference rules and
# (SRC_DIRS overrides the ingested paths, for multi-module projects)
# the baseline/delta compile guidance to schema.md, and writes the baseline
# manifest of src/ at [ref] (default main). .wiki/ is ignored via .git/info/exclude.
set -euo pipefail
proj=$1 coll=$2 title=$3 ref=${4:-main}
hub=$(cd "$(dirname "$0")/../../../../.." && pwd)            # .../topics
ingest=$hub/incremental-repo-ingest
lint=$(echo ~/.claude/plugins/synced/*/wiki/scripts/llm-wiki)
today=$(date -u +%F)
cd "$proj"; echo ".wiki/" >> .git/info/exclude
W=.wiki
mkdir -p $W/inbox/.processed $W/raw/{articles,papers,repos,notes,data} $W/wiki/{concepts,topics,references,theses} $W/output
cp -r "$ingest/.obsidian" $W/
desc="Wiki local del proyecto: caché del código fuente de $title, ingerido por referencia desde este mismo repositorio."
cat > $W/config.md <<EOT
---
title: "$title (código fuente)"
description: "$desc"
created: $today
freshness_threshold: 70
---

# Wiki Configuration

## Scope

El código de este repositorio (\`src/\`): arquitectura, mecanismos, configuración
y comportamiento, tal como están en el último commit ingerido.

## Conventions

- Idioma de los artículos: español; identificadores, comandos y flags en su
  forma original.
- El código no se copia a \`raw/\`: se cita como \`$coll@<commit>:<ruta>\`.
EOT
printf '# Wiki Activity Log\n\n## [%s] init | Wiki initialized\n' "$today" > $W/log.md
cat > $W/_index.md <<EOT
---
title: "$title (código fuente)"
summary: "$desc"
updated: $today
---

# $title (código fuente)

> $desc

Last updated: $today

## Statistics

- Sources: 1 raw documents
- Articles: 0 compiled wiki articles
- Outputs: 0 generated artifacts
- Last compiled: never
- Last lint: $today

## Quick Navigation

- [All Sources](raw/_index.md)
- [Concepts](wiki/concepts/_index.md)
- [Topics](wiki/topics/_index.md)
- [References](wiki/references/_index.md)
- [Outputs](output/_index.md)

## Recent Changes

- $today: Wiki creada; manifiesto baseline de $coll ingerido.
EOT
sed -e "s/Ingesta incremental de repositorios de código Topic Guide/$title (código fuente) Topic Guide/" "$ingest/schema.md" > $W/schema.md
COLL=$coll python3 - <<'PY'
import os, pathlib
c = os.environ['COLL']
p = pathlib.Path('.wiki/schema.md'); t = p.read_text()
src = f'''- El código de {c} no se copia a raw/. Se cita en el cuerpo de los artículos
  como `{c}@<commit completo>:<ruta>` y se lee con `git show <commit>:<ruta>`
  o directamente del fichero cuando el commit es el actual.
- Los manifiestos de raw/repos/ con `manifest_kind: delta` listan las rutas que
  cambiaron entre `base_revision` y `revision`.
'''
a = "- Use dataset manifests for large, mutable, binary, remote, or query-oriented data.\n"
assert a in t; t = t.replace(a, a + src)
guide = f'''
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
- Citar cada afirmación como `{c}@<commit>:<ruta>`.

Al compilar un manifiesto delta:

- Para cada fila, buscar los artículos que citan esa ruta
  (`grep -rl "{c}@[0-9a-f]*:<ruta>" wiki/`). Los demás artículos no se tocan.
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
- Anotar cada delta en wiki/references/{c}-historial-de-cambios.md, con el
  rango de commits y una línea por cambio relevante, citando el delta en
  `sources:`.
'''
a = "- In advisory mode, compilation explains deliberate deviations; in strict mode, it requests confirmation before writing them.\n"
assert a in t; t = t.replace(a, a + guide)
p.write_text(t)
PY
bash "$ingest/output/projects/git-delta-manifest/code/git-delta-manifest.sh" $W "$coll" . "$ref" ${SRC_DIRS:-src/}
"$lint" lint --fix $W | tail -3
