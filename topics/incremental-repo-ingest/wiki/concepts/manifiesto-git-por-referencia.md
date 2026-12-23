---
title: "Manifiesto git por referencia"
category: concept
sources:
  - raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md
  - raw/articles/2026-12-22-swhid-specification-v1-1.md
  - raw/articles/2026-12-22-github-docs-permalinks-and-unreachable-commits.md
  - raw/notes/2026-12-22-experiment-git-delta-manifest.md
created: 2026-12-22
updated: 2026-12-23
tags: [manifest-only, blob-sha, citation-format, llm-wiki, swhid]
aliases: [manifest-only, manifiesto de colección git, cita por referencia]
confidence: high
volatility: warm
summary: "Un manifiesto git por referencia es una fuente raw que lista rutas y blob SHA de un commit sin copiar el contenido. llm-wiki 1.0.0 lo ofrece con --manifest-only; los artículos citan el código como colección@commit:ruta y la cita se verifica con git."
---

# Manifiesto git por referencia

> Un manifiesto por referencia es un fichero en `raw/repos/` que fija un commit de un repositorio y enumera, para cada ruta seleccionada, su blob SHA. El código no entra en la wiki: se queda en git y se lee bajo demanda. Es el mecanismo que llm-wiki 1.0.0 ya trae para ingerir un repositorio "sin copiar".

## Qué ofrece llm-wiki

`/wiki:ingest-collection <repo> --adapter git --manifest-only [--revision <ref>]` resuelve `<ref>` a un SHA completo de commit y escribe un único manifiesto inmutable con una tabla `| Path | Blob SHA |` y `manifest_only: true` en el frontmatter. No crea ficheros hijo en `raw/articles/`. La documentación del plugin lo resume así: fija rutas y blob SHA "sin copiar los cuerpos hijo".

Tres reglas del plugin condicionan cualquier diseño que se apoye en él:

- **Cita.** Un artículo compilado cita el manifiesto en `sources:` y puede localizar cada afirmación como `<colección>@<commit>:<ruta>`.
- **Inmutabilidad.** Una revisión posterior produce un manifiesto nuevo con fecha; el anterior no se edita nunca.
- **Clon completo.** El modo exige un repositorio local o un clon completo, no `--depth 1`, para poder validar la revisión pedida.

Hay dos huecos. El adaptador git está pensado para repositorios de documentos: por defecto solo considera `.md`, `.rst`, `.txt` y similares, y excluye scripts, así que para código hay que pasar `--include`. Y cada ejecución lista el árbol entero: no existe modo delta ni se guarda un "último commit ingerido". De eso se ocupa el [[puntero-delta|puntero delta]] ([puntero delta](puntero-delta.md)).

## Por qué el blob SHA basta como identidad

Git es un almacén direccionado por contenido. El identificador de un blob depende solo de los bytes del fichero, no de su nombre ni del commit que lo contiene. La misma versión de un fichero tiene el mismo blob SHA en todos los commits, ramas y renombrados.

Una cita completa tiene, por tanto, tres partes con papeles distintos:

| Parte | Papel | Puede caducar |
|---|---|---|
| blob SHA | identidad verificable del contenido | no |
| commit | instantánea que da contexto y fecha | sí, si la historia se reescribe y el commit se poda |
| ruta | localizador dentro del commit | sí, si el fichero se renombra |

La especificación SWHID formaliza la misma separación: `swh:1:cnt:<hash>` es idéntico al blob SHA de git, y los calificadores `anchor` (commit), `path` y `lines` son contexto que puede quedar obsoleto sin invalidar la identidad. De ahí sale una regla práctica: un rango de líneas solo tiene sentido ligado a un blob concreto, nunca a una rama.

## Verificar una cita sin tener el código

En el experimento de esta wiki, `git rev-parse <commit>:<ruta>` sobre un clon sin blobs devolvió exactamente el SHA anotado en el manifiesto. Como ese SHA se obtiene del commit, el [[puntero-delta|puntero delta]] ([puntero delta](puntero-delta.md)) prescinde de la tabla. Las tres operaciones útiles son:

- `git rev-parse <commit>:<ruta>` devuelve el blob SHA y solo lee árboles.
- `git show <commit>:<ruta>` devuelve el contenido; en un clon sin blobs descarga ese único blob.
- La URL `https://github.com/<owner>/<repo>/blob/<commit>/<ruta>#L10-L20` es el equivalente web.

## El punto débil: commits inalcanzables

La cita deja de resolverse si el commit desaparece. GitHub afirma que normalmente no elimina datos inalcanzables y documenta cómo recuperar un commit tras un force-push, pero es una política y no una garantía. En un clon local un commit sin referencias sí acaba podado; el artículo sobre el [[checkpoint-ultimo-commit-ingerido|checkpoint]] ([checkpoint](checkpoint-ultimo-commit-ingerido.md)) explica cómo protegerlo.

## See Also

- [[puntero-delta|Puntero delta]] ([Puntero delta](puntero-delta.md)) — versión mínima usada aquí: fija el commit y no guarda el listado
- [[delta-barato-con-clon-blobless|Delta barato con clon blobless]] ([Delta barato con clon blobless](delta-barato-con-clon-blobless.md)) — cómo tener el repositorio accesible sin descargar su contenido
- [[ingesta-incremental-de-repos-git|Ingesta incremental de repos git]] ([Ingesta incremental de repos git](../topics/ingesta-incremental-de-repos-git.md)) — el procedimiento completo

## Sources

- [nvk/llm-wiki v1.0.0](../../raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md) — definición de `--manifest-only`, forma de cita y reglas de inmutabilidad
- [SWHID v1.1](../../raw/articles/2026-12-22-swhid-specification-v1-1.md) — identidad por hash frente a localizadores; base de Pro Git sobre objetos
- [GitHub Docs: permalinks](../../raw/articles/2026-12-22-github-docs-permalinks-and-unreachable-commits.md) — URL fijada al commit y destino de los commits tras un force-push
- [Experimento](../../raw/notes/2026-12-22-experiment-git-delta-manifest.md) — verificación de una cita contra un clon sin blobs
