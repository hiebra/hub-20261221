---
title: "Historial de cambios de fetcharr (deltas)"
category: reference
sources:
  - "raw/repos/2026-12-23-fetcharr-0002-cdbd37418110.md"
created: 2026-12-23
updated: 2026-12-23
tags: [fetcharr, historial, changelog, referencia]
confidence: high
volatility: warm
aliases: [changelog de fetcharr, registro de deltas fetcharr]
summary: "Registro de los deltas de git ingeridos sobre el baseline de fetcharr: rango de commits, una línea por cambio relevante con citas fetcharr@ y los artículos del wiki afectados."
---

> Registro acumulativo de los manifiestos delta ingeridos en `raw/repos/` frente al baseline `ac8e4f8225a0c736460951544d8a485199cb19fd`. Cada entrada documenta el rango de commits, los cambios relevantes del código citado como `fetcharr@<commit>:<ruta>` y qué artículos del wiki se modificaron al compilarlo. Las filas `A/M/R/D` del manifiesto se reflejan aquí en orden cronológico.

## cdbd3741811058df6040cc6ab4cf25e65feb2dc9 (2026-12-23)

- Rango: `ac8e4f8225a0c736460951544d8a485199cb19fd..cdbd3741811058df6040cc6ab4cf25e65feb2dc9` — 1 commit: *"Lower the default search amount and match skip tags case-sensitively"*.
- Manifiesto delta: `raw/repos/2026-12-23-fetcharr-0002-cdbd37418110.md` (6 rutas, todas `M`; sin altas, bajas ni renombrados, así que el mapa de paquetes no cambia).

| Cambio | Detalle | Cita | Artículos afectados |
|---|---|---|---|
| `SEARCH_AMOUNT` pasa de default 5 a 3 | El enum redefine `SEARCH_AMOUNT(Integer.class, 3)`; al ser el fallback de `{ARR}_{ID}_SEARCH_AMOUNT`, baja también el default de las 100 instancias por tipo. | `fetcharr@cdbd3741811058df6040cc6ab4cf25e65feb2dc9:App/src/main/java/me/egg82/fetcharr/config/CommonConfigVars.java` | [Configuración de Fetcharr](configuracion-de-fetcharr.md) |
| Matching de skip tags ahora case-sensitive | El helper `hasAnyTag()` de cada updater cambia `label.equalsIgnoreCase(n)` por `label.equals(n)` al comparar contra `TagResource.label()`: un tag configurado como `skip-me` ya no coincide con la etiqueta `Skip-Me` del *arr. Los cinco updaters reciben la misma línea; el flujo de eventos (publicación del *Skip y override por plugin) no se toca. | `fetcharr@cdbd3741811058df6040cc6ab4cf25e65feb2dc9:App/src/main/java/me/egg82/fetcharr/api/model/update/lidarr/LidarrUpdater.java` (y `radarr/RadarrUpdater.java`, `readarr/ReadarrUpdater.java`, `sonarr/SonarrUpdater.java`, `whisparr/WhisparrUpdater.java` en el mismo paquete) | [Updater y UpdateManager](../concepts/mecanismo-de-actualizacion.md) |

## Cómo registrar el próximo delta

Añadir una sección por manifiesto delta con su rango, una fila por cambio relevante con la cita `fetcharr@<revision>:<ruta>`, y enlazar desde aquí los artículos actualizados; luego incluir el manifiesto en `sources:` de esta referencia y de cada artículo modificado (regla de `schema.md § Compile Guidance`).

## See Also

- [[mecanismo-de-actualizacion|Updater y UpdateManager]] ([Updater y UpdateManager](../concepts/mecanismo-de-actualizacion.md)) — artículo del pipeline afectado por el cambio de skip tags.
- [[configuracion-de-fetcharr|Configuración de Fetcharr]] ([Configuración de Fetcharr](configuracion-de-fetcharr.md)) — referencia de defaults afectada por el cambio de `SEARCH_AMOUNT`.

## Sources

- [Delta: fetcharr @ ac8e4f8225a0..cdbd37418110](../../raw/repos/2026-12-23-fetcharr-0002-cdbd37418110.md) — manifiesto con el rango, el mensaje de commit, las rutas M y sus blob SHAs.
