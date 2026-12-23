---
title: "Mapa de paquetes y clases de Fetcharr"
category: reference
created: 2026-12-23
updated: 2026-12-23
tags: [fetcharr, estructura, paquetes, referencia]
summary: "Mapa estructural del repo en el baseline: 418 ficheros en API/App/Lib/Webhook, paquetes con sus clases y papeles, incluidas las tablas de DTOs por *arr."
sources:
  - "raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md"
volatility: warm
confidence: high
aliases: [estructura de fetcharr, paquete mapa fetcharr]
---

Inventario del baseline `fetcharr@ac8e4f8225a0c736460951544d8a485199cb19fd` (418 rutas bajo `API/src`, `App/src`, `Lib/src`, `Webhook/src`; todo `src/main`, sin tests en el manifiesto). Los counts por paquete salen del propio manifiesto; los papeles, del código leído.

## API — contratos (63 ficheros, paquete raíz `me.egg82.fetcharr.api`)

| Paquete | Contenido |
|---|---|
| `api` (2) | `FetcharrAPI`, `FetcharrAPIProvider` |
| `api.plugin` (3) | `Plugin`, `PluginContext`, `PluginDescriptor` |
| `api.event` (3) | `AbstractCancellableEvent`, `AbstractEvent`, `FetcharrEvent` |
| `api.event.type` (1) | `Cancellable` |
| `api.event.update` (8) | `APISearchEvent` (dep.), `AbstractCancellableUpdaterEvent`, `AbstractUpdaterEvent`, `SelectionCancellationReason`, `UpdaterPre/PostRegistrationEvent`, `UpdaterPre/PostDeregistrationEvent` |
| `api.event.update.{lidarr,radarr,readarr,sonarr,whisparr}` (39) | por arr: `…Fetch*Event`, `…Select*Event`, `…Skip*SelectionEvent`, `…Update*Event`, `…PreSearchEvent`, `…PostSearchEvent` (+`LidarrSearchEvent`, `RadarrSearchEvent`, `SonarrSearchEvent`, `WhisparrSearchEvent` dep.; readarr sin SearchEvent; lidarr/sonarr con fetch doble: FetchArtist/FetchAlbums/FetchTracks, FetchSeries/FetchEpisodes; readarr FetchAuthor/FetchBooks/FetchBookFiles) |
| `api.model.plugin` (2) | `EnabledPlugin`, `PluginManager` |
| `api.model.registry` (1) | `Registry` |
| `api.model.update` (4) | `MissingStatus`, `Updater`, `UpdaterConfig`, `UpdateManager` |

## App — implementación (38 ficheros, `me.egg82.fetcharr`)

| Paquete | Contenido |
|---|---|
| raíz (1) | `Main` (static init de logging + arranque + 5×setup*arr + shutdown hook) |
| `api` (3) | `APIRegistrationUtil` (reflexión sobre el provider), `EventExceptionHandlerImpl`, `FetcharrAPIImpl` |
| `api.model.plugin` (9) | `EnabledPluginImpl`, `ExportResolver` (interfaz vacía), `PluginClassLoader`, `PluginClassLoaderPolicy`, `PluginClassLoaderResolver`, `PluginLoadException`, `PluginManagerImpl`, `PluginManifest`, `PluginManifestEntry` |
| `api.plugin` (2) | `PluginContextImpl`, `PluginDescriptorImpl` |
| `api.model.registry` (2) | `RegistryEntry`, `RegistryImpl` |
| `api.model.update` (13) | `AbstractUpdater`, `UpdateManagerImpl`, `UpdaterConfigImpl` + por arr `LidarrUpdater`/`WeightedArtist`, `RadarrUpdater`/`WeightedMovie`, `ReadarrUpdater`/`WeightedAuthor`, `SonarrUpdater`/`WeightedSeries`, `WhisparrUpdater`/`WeightedMovie` |
| `config` (5) | `ArrConfigVars`, `CommonConfigVars`, `LogConfigVars`, `LogMode`, `PluginConfigVars` |
| `file` (1) | `UpdaterMeta` |
| `util` (2) | `Weighted`, `WeightedRandom` |

## Lib — clientes *arr (299 ficheros, `me.egg82.arr`)

| Paquete | Count | Contenido |
|---|---|---|
| `arr.common` | 10 | `ArrAPI`, `AbstractArrAPI`, `ArrType`, `NullArrAPI`, `APIObject`, `AbstractAPIObject`, `FetchableAPIObject`, `AbstractFetchableAPIObject`, `SendableAPIObject`, `AbstractSendableAPIObject` |
| `arr.config` | 3 | `APIConfigVars`, `CacheConfigVars`, `Tristate` |
| `arr.file` | 2 | `FetchableAPIObjectMeta`, `JSONFile` |
| `arr.parse` | 12 | `Boolean/Duration/File/Instant/Number/Object/Resolution/String/TimeValue` parsers + 4 excepciones de formato |
| `arr.unit` | 2 | `ResolutionValue`, `TimeValue` |
| `arr.lidarr` + `v1` + `v1.schema` | 1+11+55 | `LidarrV1API`; `Album`, `Artist`, `ArtistSearchCommand`, `Command`, `DownloadClient`, `Indexer`, `MetadataProfile`, `QualityProfile`, `ReleaseProfile`, `Tag`, `Track`; 55 resources (`ArtistResource`, `AlbumResource`, `TrackResource`, `CommandResource`, `TrackFileResource`, enums `AlbumAddType`, `CommandPriority/Result/Status/Trigger`, `MonitorTypes`, `Quality*`, `PrimaryAlbumType`, `SecondaryAlbumType`, `ReleaseStatus`, …) |
| `arr.radarr` + `v3` + `v3.schema` | 1+5+37 | `RadarrV3API`; `Command`, `Movie`, `MoviesSearchCommand`, `QualityProfile`, `Tag`; 37 resources (`MovieResource`, `MovieFileResource`, `CommandResource`, `QualityProfileResource`, enums `AddMovieMethod`, `Command*`, `Language`, `QualitySource`, `SourceType`, `Modifier`, `RatingType`, …) |
| `arr.readarr` + `v1` + `v1.schema` | 1+10+62 | `ReadarrV1API`; `Author`, `AuthorSearchCommand`, `Book`, `BookFile`, `Command`, `Edition`, `MetadataProfile`, `QualityProfile`, `Series`, `Tag`; 62 resources (pattern lazy-loaded `AuthorLazyLoaded`, `BookFileListLazyLoaded`, `SeriesBookLinkResource`, `EditionResource`, `IndexerFlags`, …) |
| `arr.sonarr` + `v3` + `v3.schema` | 1+6+37 | `SonarrV3API`; `Command`, `Episode`, `QualityProfile`, `Series`, `SeriesSearchCommand`, `Tag`; 37 resources (`SeriesResource`, `EpisodeResource`, `EpisodeFileResource`, `SeasonResource`, `SeasonStatisticsResource`, enums `SeriesType`, `SeriesStatusType`, `ReleaseType`, …) |
| `arr.whisparr` + `v3` + `v3.schema` | 1+5+37 | `WhisparrV3API`; espejo de radarr/v3 (`Movie`, `MoviesSearchCommand`, …) |

## Webhook — plugin (18 ficheros, `me.egg82.fwebhook`)

| Paquete | Contenido |
|---|---|
| raíz (1) | `Webhook` (Plugin) |
| `api` (2) | `WebhookAPI`, `WebhookAPIProvider` |
| `api.webhook` (4) | `WebhookDestination`, `WebhookPayload`, `WebhookPayloadMethod`, `WebhookTransform` |
| `internal.api` (2) | `APIRegistrationUtil`, `WebhookAPIImpl` |
| `internal.api.webhook` (7) | `AbstractWebhookDestination`, `AbstractWebhookTransform`, `DiscordWebhookDestination`, `DiscordWebhookTransform`, `NotifiarrWebhookDestination`, `NotifiarrWebhookTransform`, `WebhookPayloadImpl` |
| `resources` (2) | `config.yaml` (default del plugin), `plugin.yaml` (`id: webhook`, exports `me.egg82.fwebhook.api`) |

## See Also

- [[fetcharr-arquitectura-y-flujo-principal|Fetcharr: arquitectura y flujo principal]] ([Fetcharr: arquitectura y flujo principal](../topics/fetcharr-arquitectura-y-flujo-principal.md)) — narrativa del sistema que este mapa indexa.
- [[configuracion-de-fetcharr|Configuración de Fetcharr]] ([Configuración de Fetcharr](../references/configuracion-de-fetcharr.md)) — clases `*ConfigVars` del mapa en detalle.

## Sources

- [Baseline: fetcharr @ ac8e4f8225a0](<../../raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md>) — el manifiesto es la fuente de rutas/counts; el contenido de clases se verificó leyendo el working tree en ese commit.