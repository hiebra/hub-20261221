---
title: "Fetcharr: arquitectura y flujo principal"
category: topic
created: 2026-12-23
updated: 2026-12-23
tags: [fetcharr, arquitectura, java, self-hosted, *arr]
summary: "Arquitectura de módulos de Fetcharr (API, App, Lib, Webhook) y flujo principal: arranque, registro de plugins, alta de instancias *arr y bucle de actualización cada 30 s."
sources:
  - "raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md"
volatility: warm
confidence: high
aliases: [Fetcharr arquitectura, Fetcharr architecture]
---

Fetcharr es una aplicación Java que lanza búsquedas (*search*) periódicas contra instancias de *arr (Radarr, Sonarr, Lidarr, Readarr, Whisparr) para mantener sus bibliotecas actualizadas, con un sistema de plugins propio basado en eventos. Este artículo describe la organización en módulos y el flujo de ejecución de principio a fin en el commit ingerido.

## Módulos

El baseline lista cuatro árboles `src/main` bajo el pathspec `API/src App/src Lib/src Webhook/src` (`fetcharr@ac8e4f8225a0c736460951544d8a485199cb19fd:` ver manifiesto, campo `pathspec`):

- **API** — contratos públicos para plugins: interfaz `FetcharrAPI`, jerarquía de eventos, interfaces `Updater`/`UpdateManager`/`UpdaterConfig`, `PluginManager` y `Registry`. El código de implementación no vive aquí.
- **App** — la aplicación: `Main` como entrada, implementaciones (`FetcharrAPIImpl`, `UpdateManagerImpl`, `PluginManagerImpl`, `RegistryImpl`), los `Updater` por *arr, clases de configuración por variables de entorno y utilidades (`WeightedRandom`, `JSONFile` de apoyo).
- **Lib** (`me.egg82.arr`) — cliente HTTP de cada *arr: `AbstractArrAPI` con doble capa de caché, objetos `FetchableAPIObject`/`SendableAPIObject` por recurso y parsers de valores.
- **Webhook** (`me.egg82.fwebhook`) — plugin incluido en el repo que convierte eventos de Fetcharr en peticiones a Discord o Notifiarr.

El detalle class-by-class está en [[mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/mapa-de-paquetes-y-clases.md)).

## Arranque (`Main.main`)

1. Un bloque `static` configura tinylog antes que nada: directorio de logs desde `LOG_DIR`, un writer de consola (nivel según `LOG_MODE`, formato `HH:mm:ss.SSS`, `err@WARN`) y un writer "rolling file" con políticas `daily, size: 25mb`, compresión gzip y 30 backups (`fetcharr@ac8e4f8225a0c736460951544d8a485199cb19fd:App/src/main/java/me/egg82/fetcharr/Main.java`).
2. Se decide y anuncia qué caché se usará (disco/memoria, ver [[capa-de-api-arr-y-cache|Capa de API *arr y caché]] ([Capa de API *arr y caché](../concepts/capa-de-api-arr-y-cache.md))) y se configura Unirest: proxy, timeouts, TLS y `retryAfter(true)`.
3. `Thread.sleep(3_000)` y luego `APIRegistrationUtil.register(new FetcharrAPIImpl())`, que invoca por reflexión (con `setAccessible(true)`) los métodos privados `register`/`deregister` de `FetcharrAPIProvider` para publicar el singleton (`.../App/src/main/java/me/egg82/fetcharr/api/APIRegistrationUtil.java`).
4. `pluginManager().init()` y `start()` se ejecutan después de cargar todos los plugins "para que puedan verse entre ellos" (`.../App/src/main/java/me/egg82/fetcharr/Main.java`). La carga en sí ocurre en el constructor de `PluginManagerImpl`; ver [[sistema-de-plugins|Sistema de plugins]] ([Sistema de plugins](../concepts/sistema-de-plugins.md)).
5. Bucle `for (int i = 0; i < 100; i++)` que llama a `setupRadarr(i)`, `setupSonarr(i)`, `setupLidarr(i)`, `setupReadarr(i)` y `setupWhisparr(i)`: cada `setup*` lee `{ARR}_{ID}_URL` y `{ARR}_{ID}_API_KEY`; si ambos son nulos, omite la instancia; si falta solo uno, avisa y omite; normaliza la URL (`strip()` y quitar `/` finales); construye la API (`RadarrV3API`, `SonarrV3API`, `LidarrV1API`, `ReadarrV1API`, `WhisparrV3API`); si `arrApi.valid()` falla, loguea "adding anyway" igualmente; y registra el `Updater` correspondiente, que puede ser cancelado por plugins vía `UpdaterPreRegistrationEvent`.
6. Un shutdown hook hace `pluginManager().shutdown()`, `APIRegistrationUtil.deregister()`, `updateManager().shutdown(10_000L)` y `Unirest.shutDown()`; el hilo principal duerme en ciclos de 5 s mientras `running` sea true.

## Flujo de actualización

`UpdateManagerImpl` se auto-programa en un `ScheduledExecutorService` de `max(4, availableProcessors()/2)` hilos con un tick cada **30 segundos**. En cada tick, para cada `Updater` registrado comprueba `shouldRun(last)` contra la fecha de última ejecución (persistida en `meta.json`) y, si toca, ejecuta `run()`. Cada iteración selecciona items con [[weightedrandom-seleccion-ponderada|WeightedRandom]] ([WeightedRandom](../concepts/weightedrandom-seleccion-ponderada.md)), los filtra publicando eventos cancelables ([[sistema-de-eventos|Sistema de eventos]] ([Sistema de eventos](../concepts/sistema-de-eventos.md))) y termina enviando comandos de búsqueda vía [[capa-de-api-arr-y-cache|la capa de API]] ([la capa de API](../concepts/capa-de-api-arr-y-cache.md)). El mecanismo completo está en [[mecanismo-de-actualizacion|Updater y UpdateManager]] ([Updater y UpdateManager](../concepts/mecanismo-de-actualizacion.md)).

Los parámetros que gobiernan el flujo (`SEARCH_AMOUNT`, `SEARCH_INTERVAL`, `MISSING_STATUS`, `DRY_RUN`, etc.) están tabulados en [[configuracion-de-fetcharr|Configuración de Fetcharr]] ([Configuración de Fetcharr](../references/configuracion-de-fetcharr.md)).

## See Also

- [[mecanismo-de-actualizacion|Updater y UpdateManager]] ([Updater y UpdateManager](../concepts/mecanismo-de-actualizacion.md)) — el bucle de actualización en detalle.
- [[sistema-de-eventos|Sistema de eventos]] ([Sistema de eventos](../concepts/sistema-de-eventos.md)) — bus y contratos que instrumentan el flujo.
- [[weightedrandom-seleccion-ponderada|WeightedRandom: selección ponderada]] ([WeightedRandom: selección ponderada](../concepts/weightedrandom-seleccion-ponderada.md)) — cómo se eligen los items a buscar.
- [[sistema-de-plugins|Sistema de plugins]] ([Sistema de plugins](../concepts/sistema-de-plugins.md)) — carga, classloaders y registry.
- [[capa-de-api-arr-y-cache|Capa de API *arr y caché]] ([Capa de API *arr y caché](../concepts/capa-de-api-arr-y-cache.md)) — cliente HTTP y persistencia en `CACHE_DIR`.
- [[sistema-de-webhooks|Plugin Webhook (Discord/Notifiarr)]] ([Plugin Webhook (Discord/Notifiarr)](../concepts/sistema-de-webhooks.md)) — salida de eventos a servicios externos.
- [[configuracion-de-fetcharr|Configuración de Fetcharr]] ([Configuración de Fetcharr](../references/configuracion-de-fetcharr.md)) — variables de entorno y valores por defecto.
- [[mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/mapa-de-paquetes-y-clases.md)) — inventario estructural del repo.

## Sources

- [Baseline: fetcharr @ ac8e4f8225a0](<../../raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md>) — manifiesto del que proceden las rutas citadas; el código se leyó del working tree en ese commit.
