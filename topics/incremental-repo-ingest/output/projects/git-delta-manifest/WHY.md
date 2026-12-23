# Manifiestos delta de git para llm-wiki

Objetivo: ingerir en un topic wiki un repositorio de código que cambia
continuamente, sin depender de tags ni releases y sin copiar código al hub, de
modo que cada avance del repositorio sea una fuente raw nueva y pequeña que la
compilación incremental pueda procesar.

Por qué existe: llm-wiki 1.0.0 sabe fijar un repositorio por referencia
(`ingest-collection --manifest-only`), pero cada ejecución lista el árbol
entero y no guarda un "último commit ingerido". Este proyecto aporta lo que
falta sin modificar el plugin.

Contenido:

- `playbook-ingesta-incremental-repo-2026-12-22.md` — procedimiento, reglas
  para la guía de tema y límites conocidos.
- `code/git-delta-manifest.sh` — escribe un manifiesto baseline la primera vez
  y un manifiesto delta en las siguientes.
- `code/check-citations.sh` — lista las citas `colección@commit:ruta` de la
  wiki cuyo código ha cambiado, desaparecido o perdido su commit.

Estado a 2026-12-22: los dos scripts están probados contra un repositorio de
prueba local (ver `raw/notes/2026-12-22-experiment-git-delta-manifest.md`). No
se han probado contra una forja alojada ni se ha ejecutado la compilación
sobre un repositorio real.

Origen: investigación `/wiki:research` del 2026-12-22. Síntesis en
`wiki/topics/ingesta-incremental-de-repos-git.md`.
