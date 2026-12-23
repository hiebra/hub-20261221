---
title: "Configuración de Fetcharr (referencia)"
category: reference
created: 2026-12-23
updated: 2026-12-23
tags: [fetcharr, config, env, referencia]
summary: "Referencia de configuración por variables de entorno: CommonConfigVars, ArrConfigVars por instancia, logging, plugins, caché y config.yaml del plugin Webhook, con defaults exactos."
sources:
  - "raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md"
  - "raw/repos/2026-12-23-fetcharr-0002-cdbd37418110.md"
volatility: warm
confidence: high
aliases: [variables de entorno de fetcharr, env vars fetcharr]
---

Toda la configuración de Fetcharr se lee de variables de entorno (no hay fichero de config de la app); las clases enumeradas definen nombre, tipo y default, y se releen en cada consulta. Fuente: `fetcharr@cdbd3741811058df6040cc6ab4cf25e65feb2dc9:App/src/main/java/me/egg82/fetcharr/config/` y `fetcharr@ac8e4f8225a0c736460951544d8a485199cb19fd:Lib/src/main/java/me/egg82/arr/config/`.

## CommonConfigVars (nivel global)

| Variable | Tipo | Default | Uso |
|---|---|---|---|
| `PROXY_HOST` | String | `null` | proxy Unirest (activa con `PROXY_PORT > 0`) |
| `PROXY_PORT` | int | `80` | idem |
| `CONNECT_TIMEOUT` | int (ms) | `2500` | Unirest connectTimeout |
| `REQUEST_TIMEOUT` | int (ms) | `120000` | Unirest requestTimeout |
| `CONNECT_TTL` | int (ms) | `300000` | Unirest connectionTTL |
| `VERIFY_CERTS` | bool | `true` | `verifySsl` + hostname verification |
| `CONFIG_DIR` | File | `/app/config` | manifiestos de plugins, config de plugins |
| `SSL_PATH` | File | `/etc/ssl/certs/ca-bundle.crt` | bundle X.509 adicional; si no carga, warn y sigue |
| `SEARCH_AMOUNT` | int | `3` | items buscados por tanda (era `5` hasta `ac8e4f8225a0`) |
| `SEARCH_INTERVAL` | TimeValue | `1h` | frecuencia por instancia |
| `MONITORED_ONLY` | bool | `true` | solo items monitored |
| `MISSING_ONLY` | bool | `false` | **deprecated 2.1.1** — fuerza `MISSING_STATUS=MISSING` si estaba ALL |
| `MISSING_STATUS` | MissingStatus | `ALL` | ver enum abajo |
| `SKIP_TAGS` | String[] | `[]` | split por `,`; desde `cdbd37418110` la comparación con las etiquetas del *arr es exacta (case-sensitive) |
| `USE_CUTOFF` | bool | `false` | respetar quality cutoff |
| `DRY_RUN` | bool | `false` | simular sin enviar comandos |

## ArrConfigVars (por instancia `{ARR}_{ID}_*`)

Misma semántica con prefijo por tipo (`RADARR`, `SONARR`, `LIDARR`, `READARR`, `WHISPARR`) y `id` 0..99: `{ARR}_{ID}_URL`, `{ARR}_{ID}_API_KEY` (default null — sin ambos no se registra; con uno solo warn), `{ARR}_{ID}_SEARCH_AMOUNT`, `_SEARCH_INTERVAL`, `_MONITORED_ONLY`, `_MISSING_ONLY`, `_MISSING_STATUS`, `_SKIP_TAGS`, `_USE_CUTOFF`. El default de cada una es **el valor común resuelto**, así que `SEARCH_AMOUNT=2` global baja el default de todas las instancias. La URL se normaliza: `strip()` + quitar `/` finales.

## Logging (`LogConfigVars` / `LogMode`)

- `LOG_MODE` — default `INFO`; alias parsing: `TRACE` (trace/tracing), `DEBUG` (debug/debugging/debugger), `INFO` (info/information/informational), `WARN` (warn/warning), `ERROR` (err/error/crit/critical).
- `LOG_DIR` — default `/app/logs`; path inválido → default (el parser evita usar loggers: se ejecuta en el static initializer de `Main`).
- tinylog resultante: consola al nivel elegido (stream `err@WARN`) + fichero rolling a nivel `trace`, ficheros `fetcharr-{date}-{count}.log` con symlink `fetcharr-latest.log`, políticas `daily, size: 25mb`, `convert: gzip`, `backups: 30`, `writingthread: true`.

## Plugins (`PluginConfigVars`) y caché (`CacheConfigVars`, `APIConfigVars`)

| Variable | Tipo | Default |
|---|---|---|
| `PLUGIN_DIR` | File (mkdirs forzado) | `/app/plugins` |
| `USE_FILE_CACHE` | Tristate | `AUTO` |
| `USE_MEMORY_CACHE` | Tristate | `AUTO` |
| `CACHE_DIR` | File (mkdirs forzado) | `/app/cache` |
| `SHORT_CACHE_TIME` | TimeValue | `65m` |
| `LONG_CACHE_TIME` | TimeValue | `6h` |
| `PROVIDE_RAW_API_OBJ` | bool | `false` |

`Tristate.parse`: alias `auto/automatic/automated/automation`; lo demás se delega a `BooleanParser` (doble parse true/false para detectar fallo → default).

## Plugin Webhook (`Webhook/src/main/resources/config.yaml`, copiado a `CONFIG_DIR/plugin/webhook/config.yaml`)

```yaml
webhooks:
  <id>:
    enabled: false        # default en el código
    type: discord | notifiarr
    url: <webhook o passthrough URL>
    api-key: <solo notifiarr>
    channel-id: <long, default 123456789012345678>
    events: { search: true, update: false, skip: false }
    ping: { user-id: 0, role-id: 0 }   # solo notifiarr
```

## Enums y parsers de apoyo

- `MissingStatus.parse` (case-insensitive): `ALL` ← all/everything; `MISSING` ← missing/missingonly/missing-only/missing_only; `UPGRADE` ← upgrade/nonmissing/non-missing/non_missing/notmissing/not-missing/not_missing.
- `BooleanParser`: true/yes, false/no; si no, entero: >0 true, 0 false; otro valor → default + warn (`BooleanFormatException` como traza).
- `TimeValueParser`: regex `^(\d+)\s*(\w+)$` con unidades de `ns`/`nanos` hasta `d`/`days` (ver `TimeValueParser.java`); overflow a `Long.MAX_VALUE` ms → null + warn.
- `DurationParser`: `d:h:m[:s]` posicional, ISO-8601 (`Duration.parse`) o entero=minutos; `parseTimeSpan` para TimeSpan C# `[-][d.]hh:mm:ss[.fffffff]`.
- `InstantParser`: ISO instant, fallback fecha local al start of day. `FileParser`: `new File(v).toPath()` como validación. `ResolutionParser`: `WxH` → `ResolutionValue`. `NumberParser`/`StringParser`/`ObjectParser` (reflexión `(ArrAPI, JSONObject)` para sub-objetos).

## See Also

- [[mecanismo-de-actualizacion|Updater y UpdateManager]] ([Updater y UpdateManager](../concepts/mecanismo-de-actualizacion.md)) — dónde se consumen SEARCH_AMOUNT/SEARCH_INTERVAL/DRY_RUN.
- [[capa-de-api-arr-y-cache|Capa de API *arr y caché]] ([Capa de API *arr y caché](../concepts/capa-de-api-arr-y-cache.md)) — semántica de USE_FILE_CACHE/USE_MEMORY_CACHE y caché times.
- [[sistema-de-plugins|Sistema de plugins]] ([Sistema de plugins](../concepts/sistema-de-plugins.md)) — PLUGIN_DIR y manifiestos remotos.
- [[sistema-de-webhooks|Plugin Webhook (Discord/Notifiarr)]] ([Plugin Webhook (Discord/Notifiarr)](../concepts/sistema-de-webhooks.md)) — destinatario de su config.yaml.
- [[fetcharr-arquitectura-y-flujo-principal|Fetcharr: arquitectura y flujo principal]] ([Fetcharr: arquitectura y flujo principal](../topics/fetcharr-arquitectura-y-flujo-principal.md)) — flujo de arranque que aplica estos defaults.
- [[mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/mapa-de-paquetes-y-clases.md)) — clases de config por paquete.
- [[fetcharr-historial-de-cambios|Historial de cambios de fetcharr]] ([Historial de cambios de fetcharr](../references/fetcharr-historial-de-cambios.md)) — delta cdbd374 que bajó el default de `SEARCH_AMOUNT`.

## Sources

- [Baseline: fetcharr @ ac8e4f8225a0](<../../raw/repos/2026-12-23-fetcharr-0001-ac8e4f8225a0.md>) — rutas de los archivos citados, leídos del working tree en ese commit.
- [Delta: fetcharr @ ac8e4f8225a0..cdbd37418110](<../../raw/repos/2026-12-23-fetcharr-0002-cdbd37418110.md>) — ruta M de `CommonConfigVars.java`; defaults revisados en la revisión `cdbd3741811058df6040cc6ab4cf25e65feb2dc9`.