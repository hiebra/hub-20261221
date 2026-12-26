---
title: "Búsqueda de fuentes de casos: cifras"
source: "session"
type: notes
ingested: 2026-12-26
tags: [busqueda, openspec, spec-kit, copilot, gsd, disciplina-de-commit]
summary: "Cifras de la búsqueda de proyectos con spec guardada antes que el código. En 1 123 repositorios de JVM con OpenSpec, 997 changes cumplen la regla y 563 traen código y tests; Apache Causeway aporta 21."
---

# Búsqueda de fuentes de casos: cifras

Medido entre el 2026-12-24 y el 2026-12-26 sobre clones sin contenido (`git
clone --bare --filter=blob:none`) y la API de búsqueda de GitHub.

## OpenSpec en proyectos de JVM

Regla, sobre la rama principal: la spec llega sin código, después llega código,
después se archiva sin código, y propuesta, requisitos y diseño no cambian desde
que empieza a llegar código.

| | Changes | Repositorios |
|---|---|---|
| Revisados | 34 725 | 1 123 |
| Cumplen la regla | 997 | — |
| Además, con código Java o Kotlin y tests | 563 | 141 |
| Además, sin otros changes abiertos a la vez | 140 | 60 |

Los que más aportan en la última fila: `apache/causeway` (21),
`open-enterprise-architecture/OEA` (14), `easydev991/Jetpack-MyWorkouts` (8) y
`nergal-perm/personal-site` (7). Los tres últimos no se han examinado. Lista
completa: `output/projects/bateria-openspec/data/candidatos-jvm.tsv`.

Con `update` y otro `apply` posterior hay 124 changes; con código y tests en
cada etapa, 35; además sin otros changes a la vez, 2.

## Otras fuentes medidas

- **`epam/ai-dial-core`:** en 50 de 81 pull requests, la propuesta o los
  requisitos cambiaron con el código ya empezado, o se escribieron después. En
  `main` no se ve, porque cada pull request se aplasta en un commit.
- **`JiLiZART/eldritch-horror-app` (TypeScript):** 120 de 146 changes cumplen la
  regla. Es de una sola persona, se hizo en unos cuatro días y no indica
  licencia.
- **Proyectos con el esquema `intent-driven`:** declararlo no implica cumplir.
  `larpconnect/larpconnect` no cumple en ninguno de sus 47 changes.
- **Spec Kit:** 17 de 438 features en 13 proyectos guardan la spec antes y no la
  cambian; 12 conservan el encargo de la persona y traen tests, 10 de ellas en
  `oryx-labs/oryxos`.
- **GSD:** hace los commits por sí mismo. En `amikos-tech/chromadb-java-client`,
  11 de 19 planes tienen el plan antes y commits etiquetados; varios guardan
  primero los tests que fallan.
- **Pull requests de Copilot fusionados en repositorios Java:** 42 984; con el
  encargo original en el cuerpo, 18 042; de ellos, sin comentarios ni
  revisiones, 8 700. Solo se leyeron un par de ejemplos.

## Límites

- La búsqueda de código de GitHub devuelve una parte de los repositorios.
- «Sin `update`» significa sin cambios en la spec. Una corrección hecha hablando
  con la IA no deja rastro.
- No se comprobó la calidad de los proyectos, ni que compilen, salvo un caso de
  Causeway.
