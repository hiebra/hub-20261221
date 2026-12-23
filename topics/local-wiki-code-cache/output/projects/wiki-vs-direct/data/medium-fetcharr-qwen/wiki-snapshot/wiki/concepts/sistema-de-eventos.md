---
title: "Sistema de eventos de Fetcharr"
category: concept
created: 2026-12-23
updated: 2026-12-23
tags: [fetcharr, eventos, event-bus, plugins]
summary: "Jerarquía FetcharrEvent, eventos cancelables del ciclo de actualización (pre/post registro, selección, skip, búsqueda) y patrón de doble-cancelación para plugins."
sources:
  - "raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md"
volatility: warm
confidence: medium-high
aliases: [FetcharrEvent, eventos de fetcharr]
---

Todo el punto de extensión de runtime de Fetcharr pasa por un event bus: cada decisión del ciclo de actualización se publica como un evento y los plugins pueden escucharlo o cancelarlo. El bus es la librería externa `com.sasorio.event` (`SimpleEventBus`/`SimpleEventRegistry` tipados a `FetcharrEvent`, creados en `fetcharr@ac8e4f8225a0c736460951544d8a485199cb19fd:App/src/main/java/me/egg82/fetcharr/api/FetcharrAPIImpl.java`); las semánticas de suscripción (orden, prioridades) pertenecen a esa librería, no a este repo.

## Jerarquía base (módulo API)

- `FetcharrEvent` — superinterfaz: expone `api()` y `eventType()` (`API/src/main/java/me/egg82/fetcharr/api/event/FetcharrEvent.java`).
- `AbstractEvent` — guarda la referencia a `FetcharrAPI` y cachea `getClass()` como `eventType()`.
- `AbstractCancellableEvent` — añade un `AtomicBoolean` de estado; `Cancellable` extiende `com.sasorio.event.Cancellable` con helpers `cancelled()`, `isCancelled()`, `isNotCancelled()` y `cancellationState()` (`API/src/main/java/me/egg82/fetcharr/api/event/type/Cancellable.java`).
- `AbstractUpdaterEvent` / `AbstractCancellableUpdaterEvent` — añaden el campo `updater()`; casi todos los eventos del ciclo heredan de la variante cancelable.

Los suscriptores reciben excepciones aisladas: `EventExceptionHandlerImpl` loguea `Exception in event bus for event {} at subscriber {}` sin tumbar el bus (`App/src/main/java/me/egg82/fetcharr/api/EventExceptionHandlerImpl.java`).

## Eventos del ciclo de actualización

Por instacia de *arr hay un paquete gemelo (`event/update/{lidarr,radarr,readarr,sonarr,whisparr}`) con el mismo vocabulario (`API/src/main/java/me/egg82/fetcharr/api/event/update/`):

| Evento | Cancelable | Carga | Momento |
|---|---|---|---|
| `UpdaterPreRegistrationEvent` / `UpdaterPostRegistrationEvent` | pre: sí | updater | alta de un `Updater` en `UpdateManagerImpl.register()` |
| `UpdaterPreDeregistrationEvent` / `UpdaterPostDeregistrationEvent` | pre: sí | updater | baja (`unregister()`) |
| `LidarrFetchArtistEvent`, `SonarrFetchSeriesEvent`, `RadarrFetchMovieEvent`, etc. | no | colección completa | tras descargar la lista de padres |
| `LidarrFetchAlbumsEvent`, `LidarrFetchTracksEvent`, `SonarrFetchEpisodesEvent`, `ReadarrFetchBooksEvent`, `ReadarrFetchBookFilesEvent` | no | subcolección + padre | durante el envoltorio ponderado o los filtros |
| `LidarrSelectArtistEvent`, `RadarrSelectMovieEvent`, `SonarrSelectSeriesEvent`, `ReadarrSelectAuthorEvent`, `WhisparrSelectMovieEvent` | sí | item | al azar por `WeightedRandom` |
| `LidarrSkipArtistSelectionEvent` (+radarr/sonarr/readarr/whisparr) | sí | item + `SelectionCancellationReason` | cada descarte |
| `LidarrUpdateArtistEvent`, `RadarrUpdateMovieEvent`, ... | sí | item | justo antes de encolar la búsqueda |
| `LidarrPreSearchEvent` | sí | lista de resources mutable (`resources()`/`resources(list)`) | antes de enviar comandos |
| `LidarrPostSearchEvent` | no | resources aceptados + `CommandResource` | tras el envío |

Deprecados y aún en el árbol: `APISearchEvent` (`@Deprecated(since = "2.1.0")`) y los `LidarrSearchEvent`/`RadarrSearchEvent`/`SonarrSearchEvent`/`WhisparrSearchEvent`, que ningún updater publica ya.

## `SelectionCancellationReason`

Enum en `API/src/main/java/me/egg82/fetcharr/api/event/update/SelectionCancellationReason.java`: `UNKNOWN`, `PLUGIN`, `UNMONITORED`, `MISSING`, `NOT_MISSING`, `QUALITY_CUTOFF_MET`, `SKIP_TAG_FOUND`. Lo rellena el updater según el filtro que descartó el item; el plugin Webhook lo traduce a texto legible.

## Patrón de doble-cancelación

Cuando un filtro interno decide saltar un item (p. ej. `UNMONITORED`), el updater no descarta en seco: publica el evento *Skip correspondiente y, **si un plugin cancela ese evento, el item continúa hacia la búsqueda** (`LidarrUpdater.java`, `RadarrUpdater.java`). El mismo patrón actúa sobre el rechazo de un plugin al `SelectXEvent`: se publica `SkipXSelectionEvent(…, PLUGIN, …)` y su cancelación anula el veto. En cambio, la cancelación de `UpdateXEvent` o `PreSearchEvent` es definitiva: el item o el lote se abandonan sin segundo intento.

## Registro de listeners

No hay anotaciones propias: los plugins se suscriben vía `api.events().subscribe(...)` y leen/postean el bus por `FetcharrAPI.events()`/`bus()` (`API/src/main/java/me/egg82/fetcharr/api/FetcharrAPI.java`). El plugin Webhook se suscribe a `FetcharrEvent.class` con `EventConfig.of(Integer.MAX_VALUE, false, false)` (`Webhook/src/main/java/me/egg82/fwebhook/Webhook.java`).

## See Also

- [[fetcharr-arquitectura-y-flujo-principal|Fetcharr: arquitectura y flujo principal]] ([Fetcharr: arquitectura y flujo principal](../topics/fetcharr-arquitectura-y-flujo-principal.md)) — dónde encaja el bus en el sistema.
- [[mecanismo-de-actualizacion|Updater y UpdateManager]] ([Updater y UpdateManager](../concepts/mecanismo-de-actualizacion.md)) — los publicadores de estos eventos.
- [[sistema-de-webhooks|Plugin Webhook (Discord/Notifiarr)]] ([Plugin Webhook (Discord/Notifiarr)](../concepts/sistema-de-webhooks.md)) — consumidor principal de los eventos.
- [[sistema-de-plugins|Sistema de plugins]] ([Sistema de plugins](../concepts/sistema-de-plugins.md)) — quién puede suscribirse y cancelar.

## Sources

- [Baseline: fetcharr @ ac8e4f8225a0](<../../raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md>) — rutas de los archivos citados, leídos del working tree en ese commit.
