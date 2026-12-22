---
title: "Historial de cambios del código"
category: reference
sources:
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, historial, cambios, delta]
aliases: [changelog, historial de deltas, cambios entre commits]
summary: "Registro de los manifiestos delta compilados: rango de commits, ficheros afectados y una línea por cada cambio de comportamiento relevante, con los artículos del wiki que se revisaron."
---

# Historial de cambios del código

> Una entrada por cada manifiesto delta compilado en este wiki, de más reciente a más antiguo. Cada entrada indica el rango de commits, qué cambió en el código de producción y qué artículos se revisaron. El punto de partida es el baseline `a5026701f07b34efbba0bea3f50620328f87c429`.

## `a5026701f07b..1aeefcfa390f` (2026-12-22)

Un commit: `1aeefcf` — *Shorten default housekeeping period to 20s; reject minimumIdle greater than maximumPoolSize*. Dos ficheros modificados (M), ninguno añadido, renombrado ni borrado.

| Ruta | Cambio |
|------|--------|
| `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java` | El valor por defecto de `housekeepingPeriodMs` (propiedad de sistema `com.zaxxer.hikari.housekeeping.periodMs`) pasa de `SECONDS.toMillis(30)` a `SECONDS.toMillis(20)`: el HouseKeeper se ejecuta cada 20 s en vez de cada 30 s. |
| `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java` | En `validateNumerics()`, `minimumIdle > maximumPoolSize` deja de corregirse en silencio a `maximumPoolSize` y lanza `IllegalStateException("<poolName> - minimumIdle cannot be greater than maximumPoolSize")`. Un `minimumIdle` negativo (el valor por defecto, -1) sigue convirtiéndose en `maximumPoolSize`. |

Consecuencias que se derivan del periodo nuevo, porque dependen de `housekeepingPeriodMs`:

- Los valores modificables por JMX que propaga el HouseKeeper (`connectionTimeout`, `validationTimeout`, `leakDetectionThreshold`, `catalog`) tardan como máximo 20 s en aplicarse.
- Los umbrales de detección de saltos de reloj se calculan sobre el periodo: retroceso si `now + 128 ms < previous + 20 s`, avance si `now > previous + 30 s` (1,5 × periodo).
- La retirada por `idleTimeout` y el relleno con `fillPool(true)` se evalúan cada 20 s.

Consecuencia del cambio de validación: una configuración con `minimumIdle` mayor que `maximumPoolSize`, que antes arrancaba con un pool de tamaño fijo, ahora falla en `validate()`, es decir, en `new HikariDataSource(config)` o en el primer `getConnection()` del arranque perezoso. Los cambios en caliente por JMX siguen sin pasar por esta regla.

Artículos con afirmaciones corregidas:

- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — periodo por defecto
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — fila de `housekeeping.periodMs`, fila de `minimumIdle` y tabla de `validateNumerics()`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — paso de mantenimiento
- [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) — periodo del HouseKeeper y regla de `minimumIdle` en el arranque
- [[deteccion-de-fugas|Detección de fugas]] ([Detección de fugas](../concepts/deteccion-de-fugas.md)) — retardo del cambio en caliente del umbral
- [[arranque-y-fail-fast|Arranque del pool y fail-fast]] ([Arranque del pool y fail-fast](../concepts/arranque-y-fail-fast.md)) — `validate()` puede lanzar por `minimumIdle`

Otros doce artículos citan alguno de los dos ficheros para afirmaciones que el commit no toca; en ellos solo se actualizó el commit de la cita: `adquisicion-de-conexiones`, `apagado-del-pool`, `carga-de-propiedades`, `clocksource`, `concurrentbag`, `creacion-y-llenado-del-pool`, `evaluacion-de-excepciones-sql`, `integraciones-jndi-e-hibernate`, `metricas-y-health-checks`, `origen-de-datos-y-credenciales`, `suspension-del-pool` y `hikaricp-mapa-de-paquetes-y-clases`.

## See Also

- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — valores y reglas vigentes
- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — qué hace el HouseKeeper en cada ciclo
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general
- [[hikaricp-mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/hikaricp-mapa-de-paquetes-y-clases.md)) — dónde vive cada fichero

## Sources

- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; los dos ficheros se leyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
