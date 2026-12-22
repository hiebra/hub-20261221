---
title: "ClockSource"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, clocksource, tiempo, nanotime]
aliases: [currentTime, elapsedMillis, NanosecondClockSource, MillisecondClockSource]
summary: "Abstracción de tiempo interna de HikariCP: métodos estáticos (currentTime, elapsedMillis, plusMillis…) sobre una implementación elegida al cargar la clase: System.currentTimeMillis() en Mac OS X y System.nanoTime() en el resto. Las marcas de tiempo son opacas y solo comparables entre sí."
---

# ClockSource

> Todo el código del pool mide el tiempo a través de `ClockSource` en lugar de llamar directamente a `System.nanoTime()` o `currentTimeMillis()`. La interfaz ofrece métodos estáticos que delegan en una instancia única `CLOCK`, elegida una vez según el sistema operativo. Las marcas que devuelve `currentTime()` están en la unidad nativa del reloj elegido, así que **no son milisegundos** ni fechas: solo sirven para restarlas o sumarles intervalos con los métodos de la propia interfaz. Implementación en `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/ClockSource.java`.

## Selección de la implementación

`ClockSource.CLOCK = Factory.create()`:

| `os.name` | Implementación | Fuente | Unidad nativa |
|-----------|----------------|--------|---------------|
| `"Mac OS X"` | `MillisecondClockSource` | `System.currentTimeMillis()` | `MILLISECONDS` |
| cualquier otro | `NanosecondClockSource` | `System.nanoTime()` | `NANOSECONDS` |

Consecuencia práctica: en macOS el reloj del pool es `System.currentTimeMillis()`, el reloj de pared, sensible a ajustes de hora; en el resto de plataformas es `System.nanoTime()`.

## API estática

| Método | Devuelve |
|--------|----------|
| `currentTime()` | Marca de tiempo actual en unidad nativa |
| `toMillis(time)`, `toNanos(time)` | Conversión de una marca o intervalo nativo |
| `elapsedMillis(start)`, `elapsedMillis(start, end)` | Milisegundos transcurridos |
| `elapsedNanos(start)`, `elapsedNanos(start, end)` | Nanosegundos transcurridos |
| `plusMillis(time, millis)` | Marca nativa desplazada |
| `getSourceTimeUnit()` | `TimeUnit` nativa |
| `elapsedDisplayString(start, end)` | Intervalo legible |

Cada método estático tiene un equivalente de instancia con sufijo `0` (`currentTime0()`, `elapsedMillis0()`, …) que implementan las dos clases.

`elapsedDisplayString0()` descompone el intervalo de mayor a menor unidad (`d`, `h`, `m`, `s`, `ms`, `µs`, `ns`), omite las que valen 0 y antepone `-` si es negativo; por ejemplo `1m30s`.

## Dónde se usa

- `PoolEntry.lastAccessed` y `lastBorrowed` son marcas nativas; de ellas salen `idleTimeout`, la ventana de 500 ms sin validación y la métrica de tiempo de uso. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/PoolEntry.java`
- `HikariPool.getConnection()` mide el timeout con `elapsedMillis(startTime)`, y el HouseKeeper detecta saltos de reloj con `plusMillis()`. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`
- `ConcurrentBag.borrow()` descuenta la espera con `elapsedNanos()`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/util/ConcurrentBag.java`
- `PoolStats` usa `currentTime()` y `plusMillis()` para su caché de 1 s. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/metrics/PoolStats.java`

Con `MillisecondClockSource`, `elapsedNanos()` tiene resolución de milisegundo (`MILLISECONDS.toNanos(diferencia)`), lo que afecta a la precisión de la métrica de tiempo de adquisición en macOS.

## See Also

- [[housekeeper-y-retirada-de-conexiones|HouseKeeper y retirada de conexiones]] ([HouseKeeper y retirada de conexiones](../concepts/housekeeper-y-retirada-de-conexiones.md)) — detección de saltos de reloj
- [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)) — medida del timeout
- [[metricas-y-health-checks|Métricas y health checks]] ([Métricas y health checks](../concepts/metricas-y-health-checks.md)) — tiempos publicados
- [[fastlist|FastList]] ([FastList](../concepts/fastlist.md)) — la otra utilidad de bajo nivel
- [[hikaricp-mapa-de-paquetes-y-clases|Mapa de paquetes y clases]] ([Mapa de paquetes y clases](../references/hikaricp-mapa-de-paquetes-y-clases.md)) — paquete `util`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
