---
title: "Detección de fugas"
category: concept
sources:
  - raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md
  - raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md
created: 2026-12-22
updated: 2026-12-22
confidence: medium-high
volatility: warm
tags: [hikaricp, leak-detection, connection-leak, diagnostico]
aliases: [leakDetectionThreshold, ProxyLeakTask, ProxyLeakTaskFactory, connection leak]
summary: "Con leakDetectionThreshold > 0, cada préstamo programa un ProxyLeakTask que, si la conexión no se devuelve a tiempo, registra un aviso con la traza de pila del punto donde se pidió. Es solo diagnóstico: no cierra ni recupera la conexión."
---

# Detección de fugas

> La detección de fugas es un temporizador por préstamo. Al entregar una conexión se captura la traza de pila del hilo que la pidió; si pasan `leakDetectionThreshold` milisegundos sin que se devuelva, se escribe un aviso con esa traza. La conexión **no** se cierra ni se recupera: el mecanismo solo informa.

## Piezas

- **`ProxyLeakTaskFactory`** — guarda el umbral y el ejecutor de mantenimiento. `schedule(poolEntry)` devuelve `ProxyLeakTask.NO_LEAK` cuando el umbral es `0`, y en otro caso crea y programa una tarea nueva. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyLeakTaskFactory.java`
- **`ProxyLeakTask`** — `Runnable` que al construirse crea `new Exception("Apparent connection leak detected")` (capturando la pila), y guarda el nombre del hilo y el `toString()` de la conexión. `schedule()` la programa una sola vez con `executorService.schedule(this, leakDetectionThreshold, MILLISECONDS)`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyLeakTask.java`
- **`NO_LEAK`** — instancia compartida cuyos `schedule()`, `run()` y `cancel()` están vacíos; evita comprobaciones de `null` y el coste de capturar la pila cuando la función está desactivada.

## Ciclo de vida

1. `HikariPool.getConnection()` llama a `leakTaskFactory.schedule(poolEntry)` y pasa la tarea al `ProxyConnection`. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`
2. Si vence el plazo, `run()`:
   - marca `isLeaked = true`;
   - recorta los **5 primeros** marcos de la traza (los internos del pool), de modo que empiece en el código de la aplicación;
   - registra el aviso `Connection leak detection triggered for <conexión> on thread <hilo>, stack trace follows` con la excepción.
3. `cancel()` cancela el futuro y, si ya se había informado de la fuga, registra a nivel *info*: `Previously reported leaked connection <conexión> on thread <hilo> was returned to the pool (unleaked)`.

`cancel()` se invoca desde `ProxyConnection.close()`, desde `checkException()` y `closeStatements()` cuando la conexión se da por rota, y desde `HikariPool.evictConnection()`. `hikaricp@a5026701f07b34efbba0bea3f50620328f87c429:src/main/java/com/zaxxer/hikari/pool/ProxyConnection.java`

## Umbral y validación

- Valor por defecto: `0` (desactivado).
- En `HikariConfig.validate()`: si el umbral es `> 0` y es **menor de 2000 ms**, o es **mayor que `maxLifetime`** (con `maxLifetime > 0`), se registra un aviso y se desactiva (se pone a `0`). `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/HikariConfig.java`
- Es modificable en caliente por `HikariConfigMXBean.setLeakDetectionThreshold()`: el HouseKeeper llama a `leakTaskFactory.updateLeakDetectionThreshold()` en cada ciclo, así que el cambio tarda hasta 20 s (el periodo por defecto del HouseKeeper) en aplicarse y solo afecta a préstamos posteriores. El *setter* no valida el valor en ese camino.

## Coste

Las tareas se programan en el ejecutor de mantenimiento, creado con `setRemoveOnCancelPolicy(true)`, por lo que las tareas canceladas se eliminan de la cola en el acto. Con la función activada, cada préstamo construye una excepción con su traza de pila. `hikaricp@1aeefcfa390fe3bf94ab73a55888f34693a1d67d:src/main/java/com/zaxxer/hikari/pool/HikariPool.java`

## See Also

- [[adquisicion-de-conexiones|Adquisición de conexiones]] ([Adquisición de conexiones](../concepts/adquisicion-de-conexiones.md)) — dónde se programa la tarea
- [[proxies-jdbc|Proxies JDBC y restauración de estado]] ([Proxies JDBC y restauración de estado](../concepts/proxies-jdbc.md)) — dónde se cancela
- [[evaluacion-de-excepciones-sql|Evaluación de excepciones SQL]] ([Evaluación de excepciones SQL](../concepts/evaluacion-de-excepciones-sql.md)) — cancelación al expulsar una conexión rota
- [[jmx-y-cambios-en-caliente|JMX y cambios en caliente]] ([JMX y cambios en caliente](../concepts/jmx-y-cambios-en-caliente.md)) — cambio del umbral en ejecución
- [[hikaricp-configuracion|Configuración de HikariCP]] ([Configuración de HikariCP](../references/hikaricp-configuracion.md)) — `leakDetectionThreshold`
- [[hikaricp-arquitectura|Arquitectura de HikariCP]] ([Arquitectura de HikariCP](../topics/hikaricp-arquitectura.md)) — visión general

## Sources

- [Collection: hikaricp @ a5026701f07b (baseline)](../../raw/repos/2026-12-22-hikaricp-0001-a5026701f07b.md) — manifiesto baseline; el código citado se leyó en el commit `a5026701f07b34efbba0bea3f50620328f87c429`.
- [Collection: hikaricp @ 1aeefcfa390f (delta)](../../raw/repos/2026-12-22-hikaricp-0002-1aeefcfa390f.md) — manifiesto delta `a5026701f07b..1aeefcfa390f`; `HikariConfig.java` y `pool/HikariPool.java` se releyeron en el commit `1aeefcfa390fe3bf94ab73a55888f34693a1d67d`.
