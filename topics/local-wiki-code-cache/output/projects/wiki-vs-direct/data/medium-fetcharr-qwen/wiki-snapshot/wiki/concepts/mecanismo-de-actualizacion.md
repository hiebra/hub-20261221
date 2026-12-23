---
title: "Updater y UpdateManager"
category: concept
created: 2026-12-23
updated: 2026-12-23
tags: [fetcharr, updater, scheduler, radarr, sonarr, lidarr, readarr, whisparr]
summary: "Mecanismo de actualización: tick de 30 s de UpdateManagerImpl, gating por searchInterval con meta.json persistente, y pipeline común de los cinco Updater por *arr."
sources:
  - "raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md"
  - "raw/repos/2026-12-23-fetcharr-0002-cdbd37418110.md"
volatility: warm
confidence: high
aliases: [UpdateManagerImpl, AbstractUpdater, updaters de fetcharr]
---

## UpdateManagerImpl

Contrato en `API/src/main/java/me/egg82/fetcharr/api/model/update/UpdateManager.java` (lista `PVector<Updater>`, `register`, `unregister`, `shutdown(waitMillis)`, `dryRun()`); implementación en el módulo App:

- Estado: `CopyOnWriteArrayList<Updater>` y un `ConcurrentHashMap<ObjectIntPair<ArrType>, Instant>` con la hora de última ejecución por instancia (`type` + `id`).
- El pool lo crea `FetcharrAPIImpl` con `Executors.newScheduledThreadPool(Math.max(4, availableProcessors()/2))` (`App/src/main/java/me/egg82/fetcharr/api/FetcharrAPIImpl.java`).
- `register()`/`unregister()` publican `UpdaterPreRegistrationEvent`/`UpdaterPreDeregistrationEvent` cancelables (un plugin puede vetar el alta), mutan la lista y publican los eventos *Post.
- `dryRun()` lee `DRY_RUN` en cada llamada vía `CommonConfigVars.getBool`.
- `shutdown(waitMillis)`: `pool.shutdown()` + `awaitTermination`; si no termina, `shutdownNow()`. `Main` pasa 10 000 ms.
- Bucle `run()`: se re-programa con `pool.schedule(this::run, 30, TimeUnit.SECONDS)`; para cada updater, la primera vez se obtiene `last` de un `UpdaterMeta` (JSON con clave `lastUpdate`, `App/src/main/java/me/egg82/fetcharr/file/UpdaterMeta.java`; fichero vacío o ilegible ⇒ `Instant.EPOCH`). Si `u.shouldRun(last)`, fija `current = Instant.now()` en memoria y, si `u.run()` devuelve true, actualiza `meta.json` en disco — solo si `USE_FILE_CACHE` está activo/escribible. Ruta: `CACHE_DIR/<tipo>-<id>/UpdateManagerImpl/meta.json` (nombre de clase = subcarpeta).

## AbstractUpdater y gating de intervalo

`shouldRun(previousRun)` compara `Duration.between(previousRun, now).getSeconds() >= searchInterval` en segundos (`App/src/main/java/me/egg82/fetcharr/api/model/update/AbstractUpdater.java`). `searchInterval()` no está cacheada: `UpdaterConfigImpl` la relee de las variables de entorno en cada llamada, igual que `searchAmount()`, `monitoredOnly()`, `missingStatus()`, `skipTags()` y `useCutoff()` (`App/src/main/java/me/egg82/fetcharr/api/model/update/UpdaterConfigImpl.java`). `run()` envuelve `doWork()` en try/catch: cualquier excepción se loguea y el tick no actualiza `lastUpdate` en disco, por lo que reintentará en el siguiente tick de 30 s. `equals`/`hashCode` se delegan a `config` — dos updaters de la misma instancia *arr se consideran el mismo.

## Pipeline común de `doWork()`

Los cinco updaters (`LidarrUpdater`, `RadarrUpdater`, `SonarrUpdater`, `ReadarrUpdater`, `WhisparrUpdater` en `App/src/main/java/me/egg82/fetcharr/api/model/update/`) comparten estructura:

1. Si `searchAmount <= 0`, loguea y devuelve **true** (config inválida; evita reintentos cada tick).
2. Descarga la lista completa del padre: `Movie` (`/api/v3/movie`), `Series` (`/api/v3/series`), `Artist` (`/api/v1/artist`), `Author` (`/api/v1/author`). `null` ⇒ loguea `returned bad result for <apiPath>` y devuelve **false**. Publica el evento `Fetch…` correspondiente.
3. Construye la lista `Weighted…`: en Radarr/Whisparr envuelve cada película directamente; en Lidarr/Sonarr/Readarr descarga además los hijos (`Album` por `artistId`, `Episode` por `seriesId`, `Book` por `authorId`) para calcular el `lastSearchTime` más reciente y publica el evento de subcolección. Un fallo aquí solo omite ese padre (loguea warn, `continue`).
4. Loop `while (attempts > 0 && resources.size() < searchAmount)` con `attempts = 100`: selecciona con `WeightedRandom.selectOne()` y aplica la cadena de filtros — veto de plugin (`SelectXEvent`), `MONITORED_ONLY`, `SKIP_TAGS` (desde `fetcharr@cdbd3741811058df6040cc6ab4cf25e65feb2dc9:App/src/main/java/me/egg82/fetcharr/api/model/update/lidarr/LidarrUpdater.java` el helper privado `hasAnyTag()` compara `label.equals(tag)` contra `label()` de `TagResource`: coincidencia exacta y **case-sensitive** — hasta `ac8e4f8225a0` era `equalsIgnoreCase` —; las mismas cinco líneas cambian en radarr/sonarr/readarr/whisparr; etiquetas resueltas vía `api.fetch(Tag.class, id)`), `MISSING_STATUS` (MISSING exige files ausentes; UPGRADE exige tenerlos; ver criterios por *arr abajo) y `USE_CUTOFF` (`qualityCutoffNotMet()`). Cada descarte publica el evento *Skip con su `SelectionCancellationReason` y admite el override por plugin. Tras los filtros, `UpdateXEvent` (cancelable) decide si se encola.
5. Items encolados: `arrApi.invalidate(...)` para forzar refresco del caché del padre (y de Track/Episode/Book/BookFile donde aplica); si `dryRun`, loguea "Would update…" y no envía nada.
6. Búsqueda: `PreSearchEvent` (los plugins pueden podar la lista vía `resources(list)`); por cada resource se envía el comando y se exige `result.id() >= 0` para contar el éxito; luego `PostSearchEvent` con resources y `CommandResource`s. `random.clear()` y `return true`.

### Diferencias por *arr

| | Radarr | Whisparr | Sonarr | Lidarr | Readarr |
|---|---|---|---|---|---|
| Comando | `MoviesSearchCommand` batch (`movieIds`) | `MoviesSearchCommand` batch | `SeriesSearchCommand` ×1 por serie | `ArtistSearchCommand` ×1 por artista | `AuthorSearchCommand` ×1 por autor |
| Criterio missing | `resource.hasFile()` | `resource.hasFile()` | algún `Episode` con `monitored() && !hasFile()` | algún `TrackResource` sin `hasFile()` | `BookStatisticsResource.bookFileCount() <= 0` (o stats nulos) |
| Criterio cutoff | `movieFile != null && !qualityCutoffNotMet()` | igual que Radarr | episodeFile nulo o no-met en episodios monitored | `trackFile == null || qualityCutoffNotMet()` en cualquier track | fetch extra de `BookFile` y `qualityCutoffNotMet()` |

Detalles: Radarr/Whisparr envían **un solo** `POST /api/v3/command` con todas las ids y publican un `PostSearchEvent` unitario; Lidarr/Sonarr/Readarr envían un comando por resource. El legado `UpdaterConfig.missingOnly()` sigue presente (`@Deprecated(since = "2.1.1")`): si `MISSING_STATUS == ALL` pero `MISSING_ONLY=true`, se fuerza `MISSING` temporalmente en los cinco updaters (comentario `TODO: Temp - remove in a future version`).

## See Also

- [[fetcharr-arquitectura-y-flujo-principal|Fetcharr: arquitectura y flujo principal]] ([Fetcharr: arquitectura y flujo principal](../topics/fetcharr-arquitectura-y-flujo-principal.md)) — el bucle en el contexto del arranque.
- [[sistema-de-eventos|Sistema de eventos]] ([Sistema de eventos](../concepts/sistema-de-eventos.md)) — eventos que publica cada paso del pipeline.
- [[weightedrandom-seleccion-ponderada|WeightedRandom: selección ponderada]] ([WeightedRandom: selección ponderada](../concepts/weightedrandom-seleccion-ponderada.md)) — el paso 4 de selección.
- [[capa-de-api-arr-y-cache|Capa de API *arr y caché]] ([Capa de API *arr y caché](../concepts/capa-de-api-arr-y-cache.md)) — `fetch`, `send` e `invalidate` que usan los updaters.
- [[configuracion-de-fetcharr|Configuración de Fetcharr]] ([Configuración de Fetcharr](../references/configuracion-de-fetcharr.md)) — claves que alimentan `UpdaterConfigImpl`.
- [[fetcharr-historial-de-cambios|Historial de cambios de fetcharr]] ([Historial de cambios de fetcharr](../references/fetcharr-historial-de-cambios.md)) — delta cdbd374 que cambió el matching de skip tags.

## Sources

- [Baseline: fetcharr @ ac8e4f8225a0](<../../raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md>) — rutas de los archivos citados, leídos del working tree en ese commit.
- [Delta: fetcharr @ ac8e4f8225a0..cdbd37418110](<../../raw/repos/2026-12-23-fetcharr-0002-cdbd37418110.md>) — rutas M de los cinco updaters; afirmación de skip tags revisada en la revisión `cdbd3741811058df6040cc6ab4cf25e65feb2dc9`.
