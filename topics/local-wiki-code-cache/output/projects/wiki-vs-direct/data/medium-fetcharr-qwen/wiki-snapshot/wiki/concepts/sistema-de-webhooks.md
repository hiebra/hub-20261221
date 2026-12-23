---
title: "Plugin Webhook (Discord/Notifiarr)"
category: concept
created: 2026-12-23
updated: 2026-12-23
tags: [fetcharr, plugin, webhook, discord, notifiarr]
summary: "Plugin incluido Webhook: suscripción global a FetcharrEvent, destinos discord/notifiarr con enabled por defecto false, transforms a embeds/payloads con truncado a 1024."
sources:
  - "raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md"
volatility: warm
confidence: high
aliases: [fwebhook, WebhookAPI, plugin webhook de fetcharr]
---

El módulo Webhook (`me.egg82.fwebhook`) es un plugin compilado en el propio repo que reenvía ciertos eventos de Fetcharr a Discord o Notifiarr. Entrada: `fetcharr@ac8e4f8225a0c736460951544d8a485199cb19fd:Webhook/src/main/java/me/egg82/fwebhook/Webhook.java` (clase `Webhook implements Plugin`, descriptor en `Webhook/src/main/resources/plugin.yaml`).

## Arranque del plugin

En `init(context)`: crea `WebhookAPIImpl` (mapa `ConcurrentHashMap<String, WebhookDestination>` con `register` = `putIfAbsent` por `id`), lo publica por reflexión en su `WebhookAPIProvider` **y** en `FetcharrAPIProvider.instance().registry().register(this, WebhookAPI.class, api)`. Luego carga `config.yaml` desde su `configDir()`; si no existe (o está vacío), lo copia del recurso empaquetado `/config.yaml` (conversión byte→char 1:1 del recurso, buffer 250). Recorre `webhooks:` (mapa id→config) y para `type: discord|notifiarr` (case-insensitive) instancia el par `Transform` + `Destination`; finally se suscribe a `FetcharrEvent.class` con `EventConfig.of(Integer.MAX_VALUE, false, false)`. `start()`/`stop()` solo mueven un flag `volatile started`: **con `started = false` los eventos se ignoran** — nada se notifica antes de `start()`.

## Manejo de eventos

`fetcharrEvent` resuelve la API a usar — primero `registry().getFirst(WebhookAPI.class)` "para ser cortés si otro plugin tomó el control", fallback al propio provider — e itera destinos: `accepts(event)` y `handle(event)` por destino, con exceptions capturadas por destino (un webhook roto no interrumpe a los demás).

`accepts` exige `enabled: true` (default **false** en ambos destinos) más lo que acepte el transform. Cada transform acepta exactamente 15 clases de evento (3 familias × 5 *arrs): `*PostSearchEvent` (clave config `events.search`, default true), `*Update*Event` (`events.update`, default false) y `*Skip*SelectionEvent` (`events.skip`, default false). El campo `url` del destino Discord es la webhook completa (`https://discord.com/api/webhooks/...`); `NotifiarrWebhookDestination` usa `url` con default `https://notifiarr.com/api/v1/notification/passthrough/` y el transform de Notifiarr envía la clave de API como **path** del payload (`WebhookPayloadImpl(apiKey, …)`) bajo `api-key`.

## Payloads

- **Discord**: POST `{"username": "Fetcharr", "embeds": [{title: "Search requested"|"Queued for update"|"Skipped item", description, fields}]}` con campos `App` (nombre del `ArrType`), `Count`/`Item`, `Items` (lista de títulos separada por `\n`) y en skips `Reason` vía `mapReason` ("Skipped by plugin", "Unmonitored", "Missing", "Not missing", "Quality cutoff met", "Skip tag found", default "Unknown").
- **Notifiarr**: POST `{"notification": {"name": "Fetcharr"}, "discord": {"ping": {"pingUser": ping.user-id|0, "pingRole": ping.role-id|0}, "text": {...embed equivalente...}, "ids": {"channel": channel-id}}}`; `channel-id` default `123456789012345678`.
- Ambos truncen la lista de items a 1024 chars con el helper `AbstractWebhookTransform.truncate(text, "..\nAnd more", 1024)`, evitando partir surrogate pairs; si `truncationNote >= maxLen` lanza `IllegalArgumentException`.
- `handleInternal` ejecuta el verbo HTTP según `WebhookPayloadMethod` (GET/POST/PUT/PATCH/DELETE — el enum documenta GET y PUT/PATCH en destinos vía el switch de `AbstractWebhookDestination`), con `Content-Type` default `application/json`.

## See Also

- [[sistema-de-eventos|Sistema de eventos]] ([Sistema de eventos](../concepts/sistema-de-eventos.md)) — los eventos que consume.
- [[sistema-de-plugins|Sistema de plugins]] ([Sistema de plugins](../concepts/sistema-de-plugins.md)) — cómo se carga y publica su API.
- [[configuracion-de-fetcharr|Configuración de Fetcharr]] ([Configuración de Fetcharr](../references/configuracion-de-fetcharr.md)) — claves de su config.yaml.
- [[fetcharr-arquitectura-y-flujo-principal|Fetcharr: arquitectura y flujo principal]] ([Fetcharr: arquitectura y flujo principal](../topics/fetcharr-arquitectura-y-flujo-principal.md)) — módulo Webhook en el sistema.

## Sources

- [Baseline: fetcharr @ ac8e4f8225a0](<../../raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md>) — rutas de los archivos citados, leídos del working tree en ese commit.