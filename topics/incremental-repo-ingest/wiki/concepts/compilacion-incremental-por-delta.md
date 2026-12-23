---
title: "Compilación incremental por delta"
category: concept
sources:
  - raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md
  - raw/papers/2026-12-22-repoagent-incremental-doc-update.md
  - raw/repos/2026-12-22-git-wiki-skill-last-commit.md
  - raw/papers/2026-12-22-ou-lapata-hierarchical-merging.md
  - raw/articles/2026-12-22-karpathy-llm-wiki-gist.md
  - raw/notes/2026-12-23-experiment-git-delta-pointer.md
  - raw/notes/2026-12-22-experiment-git-delta-manifest.md
created: 2026-12-22
updated: 2026-12-23
tags: [incremental-compile, llm-wiki, propagation, re-grounding, topic-guide]
aliases: [compile incremental, compilación dirigida por diff]
confidence: medium
volatility: warm
summary: "Cómo compilar en llm-wiki a partir de un puntero delta: el delta selecciona qué artículos revisar, las citas colección@commit:ruta hacen de índice inverso, y cada artículo afectado se reescribe leyendo el fichero actual, no el diff. Las reglas se dan al compilador en la guía de tema, sin modificar el plugin. El paso de compilación no se ha probado sobre un repositorio real."
---

# Compilación incremental por delta

> Una vez que el avance del repositorio es una fuente raw, la compilación incremental de llm-wiki la recoge como cualquier otra. Lo que hay que decidir es qué hace el compilador con ella. La respuesta que mejor sostienen las fuentes: el delta dice dónde mirar, y lo que se escribe sale de leer el código actual.

## Lo que el plugin ya hace

- Compila por defecto solo las fuentes con `ingested` posterior a `Last compiled`; `/wiki:compile --source <ruta>` compila exactamente una.
- Antes de planificar lee entera la guía de tema (`schema.md`). Sus secciones `Source Conventions` y `Compile Guidance` son entrada de planificación propia del tema.
- Los artículos existentes se editan por secciones, no se reescriben enteros, y la fuente nueva se añade a `sources:`.

Por eso no hay que tocar el plugin: basta con escribir en la guía de tema cómo se procesa un puntero delta.

## El delta selecciona, el código actual manda

Los sistemas que actualizan documentación generada por LLM usan el cambio como disparador y releen el estado actual:

- RepoAgent detecta los objetos cambiados con un hook de pre-commit y regenera solo su documentación y la de los objetos cuyo conjunto de referencias cambió.
- La skill git-wiki usa `git diff --name-status` para elegir ficheros y marca como obsoletas las páginas afectadas.

Hay además un argumento de calidad. Parchear un artículo a partir del artículo anterior y un resumen del cambio, vuelta tras vuelta, es fusión recursiva de resúmenes, y ese proceso amplifica las alucinaciones. El remedio probado en la literatura es volver a meter la fuente en cada paso. Aquí eso significa leer `git show <actual>:<ruta>` al revisar un artículo.

## Índice inverso gratis

Hace falta saber qué artículos dependen de cada ruta. Otras herramientas mantienen un mapa aparte: `source_paths` en el frontmatter (git-wiki) o un grafo de referencias persistido (RepoAgent). En llm-wiki las citas `<colección>@<commit>:<ruta>` ya están en el cuerpo de los artículos, así que una búsqueda de texto da el mapa:

```bash
grep -rl "<colección>@[0-9a-f]*:<ruta>" wiki/
```

El script `check-citations.sh` del proyecto hace esa búsqueda para todas las citas y clasifica cada una comparando blob SHA: `current`, `stale`, `gone` o `lost`.

## Reglas por tipo de cambio

El compilador ejecuta la orden `git diff --name-status` que trae el puntero y procesa cada línea:

| Estado | Qué hace el compilador |
|---|---|
| `M` | localiza los artículos que citan la ruta, lee el fichero actual, revisa las afirmaciones y cambia el commit de la cita |
| `R100` | actualiza ruta y commit en las citas; el contenido es idéntico, no relee nada |
| `D` | retira o marca las afirmaciones; si el artículo se queda sin citas de código, lo señala para revisión humana en lugar de borrarlo |
| `A` | decide si encaja en un artículo existente del mismo módulo o merece uno nuevo; si no, solo lo anota |

Una línea `D` junto a una `A` en el mismo directorio puede ser un renombrado con edición, que el delta no empareja.

Dos reglas más:

- Los artículos que no citan ninguna ruta cambiada no se tocan.
- Cada delta se anota en un artículo de referencia de historial de cambios que lo cita en `sources:`. Así todo delta tiene dueño, cosa que lint no vigila porque exime a los punteros de la cobertura.

## Hasta dónde propagar

RepoAgent propaga un solo salto y de forma asimétrica: actualiza un objeto si cambia él o cambia quién lo referencia, pero no cuando cambia algo que él usa. Lo justifica con que los cambios locales no suelen afectar a otro código, y asume el hueco de documentación desfasada que eso deja. En una wiki de conceptos el equivalente prudente es revisar los artículos que citan la ruta y sus "See Also" directos solo si la afirmación revisada cambió de sentido.

## Coste

El trabajo del modelo es proporcional a las rutas cambiadas que alguien cita, no al tamaño del repositorio ni al del delta. Un delta de 400 ficheros de los que la wiki cita 6 cuesta 6 lecturas.

## Lo que no está probado

El prototipo cubre la ingesta y la comprobación de citas. La compilación guiada por estas reglas no se ha ejecutado sobre un repositorio real, y ninguna fuente compara la calidad de la actualización incremental con la de una regeneración completa.

## See Also

- [[puntero-delta|Puntero delta]] ([Puntero delta](puntero-delta.md)) — la fuente que dispara esta compilación
- [[limites-del-diff-como-fuente|Límites del diff como fuente]] ([Límites del diff como fuente](limites-del-diff-como-fuente.md)) — por qué hace falta releer y reconciliar
- [[sistemas-de-actualizacion-incremental|Sistemas de actualización incremental]] ([Sistemas de actualización incremental](../references/sistemas-de-actualizacion-incremental.md)) — reglas de propagación de otras herramientas
- [[ingesta-incremental-de-repos-git|Ingesta incremental de repos git]] ([Ingesta incremental de repos git](../topics/ingesta-incremental-de-repos-git.md)) — el procedimiento completo

## Sources

- [nvk/llm-wiki v1.0.0](../../raw/repos/2026-12-22-nvk-llm-wiki-git-manifest-only.md) — reglas de compilación incremental, guía de tema y exención de lint
- [RepoAgent](../../raw/papers/2026-12-22-repoagent-incremental-doc-update.md) — disparadores y propagación acotada
- [Skill git-wiki](../../raw/repos/2026-12-22-git-wiki-skill-last-commit.md) — mapa `source_paths` y páginas obsoletas en vez de borradas
- [Ou y Lapata; GraphRAG 1.0](../../raw/papers/2026-12-22-ou-lapata-hierarchical-merging.md) — la fusión recursiva amplifica errores; volver a la fuente los reduce
- [LLM Wiki de Karpathy](../../raw/articles/2026-12-22-karpathy-llm-wiki-gist.md) — propagación guiada por el índice y lint periódico
- [Experimento](../../raw/notes/2026-12-22-experiment-git-delta-manifest.md) — prueba de `check-citations.sh`
- [Experimento con punteros](../../raw/notes/2026-12-23-experiment-git-delta-pointer.md) — las órdenes del puntero y la falta de git entre las herramientas preaprobadas de compile
