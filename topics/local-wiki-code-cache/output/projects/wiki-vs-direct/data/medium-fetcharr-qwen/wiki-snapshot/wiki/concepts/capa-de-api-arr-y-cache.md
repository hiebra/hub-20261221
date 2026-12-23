---
title: "Capa de API *arr y caché (módulo Lib)"
category: concept
created: 2026-12-23
updated: 2026-12-23
tags: [fetcharr, lib, unirest, cache, http-client]
summary: "Cliente HTTP de me.egg82.arr: doble caché (ExpiringMap en memoria + JSON en CACHE_DIR), objetos Fetchable/Sendable con cacheTime por recurso, validación de versión y quirks por *arr."
sources:
  - "raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md"
volatility: warm
confidence: high
aliases: [AbstractArrAPI, ArrAPI, caché de fetcharr]
---

El módulo Lib (`me.egg82.arr`) encapsula el acceso HTTP a cada *arr con Unirest y dos niveles de caché sobre el mismo JSON. Núcleo: `fetcharr@ac8e4f8225a0c736460951544d8a485199cb19fd:Lib/src/main/java/me/egg82/arr/common/AbstractArrAPI.java`.

## Contratos de objeto

- `FetchableAPIObject` — recurso leído: `apiPath()`, `cacheTime()`, `lastFetched()`, `expiresIn()`, `expired()`, `node()`. `AbstractFetchableAPIObject` guarda `api`, el `JsonNode` crudo y la marca de descarga.
- `SendableAPIObject` — payload POST: `apiPath()` + `node()`; los comandos de búsqueda (`ArtistSearchCommand`, `SeriesSearchCommand`, `AuthorSearchCommand`, `MoviesSearchCommand`) construyen el JSON con `Map.of("name", "ArtistSearch"|…, "artistId"/"seriesId"/"authorId"/"movieIds", …)` hacia `/api/v1|v3/command`.
- `APIObject`/`AbstractAPIObject` — wrappers de resources (`ArtistResource`, etc.) construidos por reflexión vía `(ArrAPI, JSONObject)`. La flag `PROVIDE_RAW_API_OBJ` (default false) hace que **no se retenga el JSONObject original** — `obj()` devuelve `{}` — para ahorrar memoria.

Cada clase fetchable declara un `static final UNKNOWN` construido contra `NullArrAPI.INSTANCE` (singleton que devuelve `valid() = false`, `ArrType.UNKNOWN`, sin HTTP); `AbstractArrAPI` lo usa como plantilla de `apiPath()`/`cacheTime()` y como resultado para `id < 0`.

## Caché en dos niveles

`fetch(type, [id], params)` decide por `Tristate` (`USE_MEMORY_CACHE`, `USE_FILE_CACHE`, default `AUTO`):

1. **Memoria**: dos `ExpiringMap` (`net.jodah.expiringmap`, política `CREATED` + expiración variable) indexados por `(Class, params-URL-encoded)` y `(Class+id, params)`; la expiración se fija con `expiresIn()` del objeto devuelto. Activa cuando `USE_MEMORY_CACHE=TRUE`, o en AUTO si el caché de ficheros está deshabilitado o no es escribible.
2. **Fichero** (`CACHE_DIR/<tipo>-<id>/<Clase>/{base|<id>}[.<params>].json` + par `*.meta.json` con `lastFetched` vía `FetchableAPIObjectMeta`): consultado primero (`getCache`), escrito tras cada fetch real si `USE_FILE_CACHE=TRUE` o es AUTO y `isCacheWritable()` — test que escribe `{"writable": true}` en `CACHE_DIR/touch.json`.

La decisión AUTO de memoria exige `fileCache == AUTO && !cacheWritable`, o `fileCache == FALSE` con `memoryCache == AUTO`, o `memoryCache == TRUE` explícito. `invalidate()` solo limpia el nivel de memoria (el fichero queda hasta expirar su `cacheTime`).

`cacheTime()` usa dos constantes configurables: la mayoría de recursos (Series, Movie, Artist, Album, Track, Author, Book, BookFile, Command, Edition, Indexer, MetadataProfile, QualityProfile de Lidarr) = `SHORT_CACHE_TIME` (default 65 min); `Tag` y los `QualityProfile` de sonarr/radarr/whisparr/readarr = `LONG_CACHE_TIME` (default 6 h).

## HTTP y por-*arr

`get/put/post/delete` añaden `X-Api-Key`, `accept: application/json`; las respuestas no-2xx se loguean con el status y devuelven null. `valid()` pide `GET /api` y exige `current == version()` ("v1" lidarr/readarr, "v3" radarr/sonarr/whisparr). Constructors por reflexión cacheados en `ConcurrentMap`.

Quirks observados: (a) `ReadarrV1API.search(int…)` reutiliza el `ArtistSearchCommand` de **Lidarr** (import `me.egg82.arr.lidarr.v1.ArtistSearchCommand`), enviando `"name": "ArtistSearch"` con `"artistId"` — el `ReadarrUpdater` no lo usa (llama a `AuthorSearchCommand`), pero la ruta pública `ArrAPI.search` de Readarr queda afectada; (b) `AbstractArrAPI.equals` se compara solo por `baseUrl`; (c) los paquetes `schema/` por *arr duplican DTOs (p. ej. dos clases `WeightedMovie` distintas en radarr/whisparr) en vez de compartir.

## See Also

- [[mecanismo-de-actualizacion|Updater y UpdateManager]] ([Updater y UpdateManager](../concepts/mecanismo-de-actualizacion.md)) — el consumidor principal de `fetch`/`send`/`invalidate`.
- [[configuracion-de-fetcharr|Configuración de Fetcharr]] ([Configuración de Fetcharr](../references/configuracion-de-fetcharr.md)) — `CACHE_DIR`, `SHORT/LONG_CACHE_TIME`, `PROVIDE_RAW_API_OBJ`.
- [[weightedrandom-seleccion-ponderada|WeightedRandom: selección ponderada]] ([WeightedRandom: selección ponderada](../concepts/weightedrandom-seleccion-ponderada.md)) — de aquí sale el `lastSearchTime` que alimenta los pesos.
- [[fetcharr-arquitectura-y-flujo-principal|Fetcharr: arquitectura y flujo principal]] ([Fetcharr: arquitectura y flujo principal](../topics/fetcharr-arquitectura-y-flujo-principal.md)) — dónde encaja Lib.

## Sources

- [Baseline: fetcharr @ ac8e4f8225a0](<../../raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md>) — rutas de los archivos citados, leídos del working tree en ese commit.