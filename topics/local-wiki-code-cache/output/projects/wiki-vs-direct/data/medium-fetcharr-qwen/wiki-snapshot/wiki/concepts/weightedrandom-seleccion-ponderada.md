---
title: "WeightedRandom: selección ponderada de items"
category: concept
created: 2026-12-23
updated: 2026-12-23
tags: [fetcharr, weighted-random, heuristica, scheduler]
summary: "Algoritmo de selección estocástica ponderada de WeightedRandom: fórmula con dos factores exponenciales (168 h de deterioro, 72 h de recuperación) y wrappers Weighted por *arr."
sources:
  - "raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md"
volatility: warm
confidence: high
aliases: [WeightedRandom, Weighted, selección ponderada fetcharr]
---

Fetcharr no recorre sus bibliotecas en orden: elige cada item a buscar con un muestreo aleatorio ponderado que favorece a los items más abandonados y penaliza temporalmente a los recién seleccionados. La implementación está en `fetcharr@ac8e4f8225a0c736460951544d8a485199cb19fd:App/src/main/java/me/egg82/fetcharr/util/WeightedRandom.java`.

## Contrato `Weighted`

Interfaz de tres métodos (`App/src/main/java/me/egg82/fetcharr/util/Weighted.java`): `lastUpdated()`, `lastSelected()` y `lastSelectedNow()`. Los wrappers por *arr la implementan en `api/model/update/{arr}/Weighted*.java`:

- `WeightedArtist`/`WeightedAuthor`/`WeightedSeries` — `lastUpdated()` es el máximo de `lastSearchTime()` entre los álbumes/libros/episodios descargados en el paso 3 del updater (`Instant.EPOCH` si ninguno tiene); `lastSelected` arranca en `Instant.EPOCH` por ejecución (la lista se reconstruye cada `doWork()` y `random.clear()` la cierra).
- `WeightedMovie` (radarr y whisparr) — `lastUpdated()` delega directo a `resource.lastSearchTime()`.

## La fórmula

`selectOne()` (`SecureRandom.nextLong(totalWeight)` + scan de pesos acumulados) asigna a cada objeto:

```
updatedFactor  = 1 + 4 · (1 − exp(−hoursSinceUpdated / (24·7)))
selectedFactor = 0.05 + 0.95 · (1 − exp(−hoursSinceSelected / (24·3)))
weight = round(updatedFactor · selectedFactor · 1000), mínimo 1
```

Constantes explícitas en el código: `updatedTauHours = 168` (1 semana; ~63 % del boost a ese plazo), `maxUpdatedBoost = 4.0` (factor total tiende a 5.0), `selectedTauHours = 72` (3 días de recuperación), `minSelectedRecovery = 0.05` (recién seleccionado queda "possible but unlikely"). Un `totalWeight <= 0` devuelve null. El comentario del autor marca la función como "Math is hard, so ChatGPT'd this bit".

Consecuencia práctica: un item buscado hace una semana pesa ~5× más que uno recién buscado (cuyo peso colapsa a ~0.05×), por lo que cada tick de 30 s tiende a rotar entre los elementos más estancados sin dejar de dar una oportunidad pequeña a los recientes. Nota de origen: los comentarios del código citan las cuatro constantes como decisión de tuning del autor, no derivadas de ningún estándar *arr.

## Integración con los updaters

Cada `doWork()` construye su `List<Weighted…>` y la inyecta con `updateList()`; dentro del loop de selección, tras elegir un objeto, `selectOne()` llama `lastSelectedNow()` (penaliza reelecciones dentro de la misma tanda de `searchAmount`). El wrapper no sabe de filtros: los motivos de descarte viven en el [[sistema-de-eventos|pipeline de eventos]] ([pipeline de eventos](../concepts/sistema-de-eventos.md)) que envuelve la llamada.

## See Also

- [[mecanismo-de-actualizacion|Updater y UpdateManager]] ([Updater y UpdateManager](../concepts/mecanismo-de-actualizacion.md)) — consumidor del algoritmo en el paso de selección.
- [[fetcharr-arquitectura-y-flujo-principal|Fetcharr: arquitectura y flujo principal]] ([Fetcharr: arquitectura y flujo principal](../topics/fetcharr-arquitectura-y-flujo-principal.md)) — el bucle donde se aplica.
- [[capa-de-api-arr-y-cache|Capa de API *arr y caché]] ([Capa de API *arr y caché](../concepts/capa-de-api-arr-y-cache.md)) — de dónde sale `lastSearchTime` y por qué se invalida tras seleccionar.

## Sources

- [Baseline: fetcharr @ ac8e4f8225a0](<../../raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md>) — rutas de los archivos citados, leídos del working tree en ese commit.