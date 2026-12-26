---
title: "Terminar la primera pasada de cambios reales sobre ai-dial-core"
kind: task
status: proposed
priority: p3
created: 2026-12-23
updated: 2026-12-24
last_checked: 2026-12-24
next_action: "En pausa. Al retomarla, decidir antes si se prueban cambios difíciles en lugar de completar T5 a T8."
sources:
  - raw/notes/2026-12-23-experimento-cambios-reales-dial-core-parcial.md
  - raw/notes/2026-12-23-ll-medir-wiki-local-con-cambios-reales.md
tags: [experimento, cambios-reales, ai-dial-core, opencode, qmd]
confidence: high
summary: "Quedan 11 de 24 ejecuciones y dos actualizaciones de la wiki. Incluye cómo rehacer el entorno en otra máquina y cómo continuar con lo guardado."
---

# Terminar la primera pasada de cambios reales sobre ai-dial-core

## Why Track This

Es la prueba de la tesis con trabajo real y está a medias. Los
[resultados parciales](../../raw/notes/2026-12-23-experimento-cambios-reales-dial-core-parcial.md)
no permiten concluir nada. Antes de seguir conviene leer las
[guía para medirlo](../../wiki/topics/medir-si-una-wiki-ayuda-a-un-llm.md)
y el [protocolo](../../output/projects/wiki-vs-direct/WHY.md).

## Current State

**En pausa desde el 2026-12-24, por decisión del usuario.** Completar la pasada
aportaría poco: en cambios sencillos todo sale resuelto y la wiki cuesta casi lo
mismo que no tenerla. Lo que queda por saber es si ayuda en cambios difíciles,
que tocan muchas partes del proyecto. Si se retoma, conviene probar tres o
cuatro de esos, cercanos al commit base de T6 para que poner la wiki al día sea
barato, y enseñárselos al usuario antes de gastar. Si tampoco hay diferencia,
cerrar la tesis para este caso.

Estado de la pasada al parar:

- Hecho: T1 a T4 en `plain`, `wiki` y `qmd`, y T5 en `wiki`.
- Falta: T5 en `plain` y `qmd`; T6, T7 y T8 en las tres condiciones; la wiki
  para T7 y T8; los índices de `qmd` de T5 a T8.
- Lo que falta puede costar unos 2,8 USD a precio de lista. La sesión anterior
  agotó la ventana de 5 horas de OpenCode Go con unos 5,2 USD.

## Next Action

Si se decide completar la pasada tal como estaba:

1. Consultar el límite con `allowance.sh`. No usar el saldo de la cuenta sin
   permiso, y avisar al usuario en el momento en que se alcance un límite.
2. Rehacer el entorno y recuperar lo guardado (abajo).
3. `build_wikis.sh T7 T8` y después `index_qmd.sh T5 T6 T7 T8`.
4. T5: `run_task.sh T5 plain 1` y `run_task.sh T5 qmd 1`, y juzgar cada una con
   `judge.sh T5 $X/runs/T5-<condición>-1/judge $X/runs/T5-<condición>-1/result.patch`.
   `run_suite.sh` repetiría también la condición `wiki`.
5. `run_suite.sh 1 3 T6 T7 T8`: una repetición, tres ejecuciones a la vez.
6. `collect.py $X $X/runs.csv`, unir las filas a las guardadas, escribir una nota
   nueva en `raw/notes/` con la pasada completa y actualizar la tesis. La nota
   parcial no se modifica: las fuentes de `raw/` son inmutables.
7. Presentar los resultados al usuario antes de repetir la pasada o ampliarla.

## Notes

### Rehacer el entorno

Los scripts están en `output/projects/wiki-vs-direct/code/sdd/`. Dan por hecho
un entorno montado, que no se conserva. Hace falta ser root (usan espacios de
nombres), Java 21, Node y Python, y que el entorno tenga puesta la credencial de
`opencode.ai`. Variables que esperan:

| Variable | Valor |
|---|---|
| `S` | Directorio de trabajo |
| `X` | `$S/sddexp` |
| `C` | El directorio de los scripts |
| `UP` | Clon de `epam/ai-dial-core` |
| `HUBT` | `topics/` del hub |
| `UPSTREAM` | `host:puerto` de `$HTTPS_PROXY` |
| `OPENCODE_API_KEY` | `dummy`; el proxy pone la real |
| `OPENCODE_DISABLE_CLAUDE_CODE`, `OPENCODE_DISABLE_AUTOUPDATE` | `1` |

Piezas:

- **Clon:** `GIT_LFS_SKIP_SMUDGE=1 git clone --shallow-since=2026-10-20 https://github.com/epam/ai-dial-core`.
  El `gradle-wrapper.jar` queda como puntero de LFS; no se usa.
- **Gradle:** 9.9.1 y 8.10.2 de `services.gradle.org`, en `$S/tools/`. T1 a T5
  usan 8.10.2 con Java 21; T6 a T8, 9.9.1 con Java 25, que Gradle descarga solo.
  `$S/tools/bin/gradle` elige la versión y trabaja sin red;
  `gradle-wrapper-script.sh` es una copia con rutas absolutas que hay que
  cambiar.
- **OpenCode:** `npm i opencode-ai@1.19.6` en `$S/oc`.
- **qmd:** `npm i @tobilu/qmd@2.9.0` en `$S/qmd` y `qmd pull` con
  `XDG_CACHE_HOME=$S/qmdcache` (2,2 GB de modelos). `$S/tools/bin/qmd` lo llama
  con `INDEX_PATH=/tmp/x/qmd/index.sqlite`, `XDG_CACHE_HOME=$S/qmdcache` y
  `XDG_CONFIG_HOME=/tmp/x/qmd/conf`.
- **llm-wiki para OpenCode:** `llm-wiki-install.mjs` y `llm-wiki-1.0.0.tar.gz`
  de la release v1.0.0 de `hiebra/llm-wiki`, instalados en
  `$S/ochome/config/opencode`. El directorio de `--project` no debe contener el
  destino: si lo contiene, el instalador escribe rutas relativas.
- **Configuraciones:** `make_configs.py $S/ochome/config $X/conf`.
- **Caché de dependencias:** en `$S/gh` (`GRADLE_USER_HOME`). Las pruebas corren
  sin red, así que antes hay que compilar y ejecutar una clase de tests con red
  en los commits base de T1, T5 y T8, preparados con `prep.py`. Incluir también
  `:server:checkstyleMain` y `:server:checkstyleTest`. Para usar la red,
  `GRADLE_NET=` vacío.

Problemas ya vistos:

- Maven Central responde 429. Cambiar a `repo1.maven.org` no ayuda e invalida
  la caché. Funcionó repetir con
  `-Dorg.gradle.internal.repository.max.retries=8`,
  `-Dorg.gradle.internal.repository.initial.backoff=1500` y pausas de 15 s.
- `--tests` va justo detrás de `:server:test`, y Gradle 8 no admite
  `--max-workers` dos veces.
- Un proceso en segundo plano se corta como máximo a las dos horas.

### Recuperar lo guardado

- **Tareas:** `make_tasks.py $UP $X/tasks` y encima los ficheros de
  `output/projects/wiki-vs-direct/data/sdd-dial-core-tasks/`, que añaden qué
  tests hacen de juez.
- **Paquete:** `output/projects/wiki-vs-direct/sdd-dial-core-parcial-2026-12-23.tar.gz`.
  Extraer `validate/` y `wikis/` en `$X`. Dejar `runs/` y `runs.csv` fuera de
  `$X/runs`: no llevan la base de datos de OpenCode y `collect.py` fallaría.
- **Wiki en curso:** `make_wiki_repo.sh`; después clonar en `$X/wikibuild/tree` la
  etiqueta `base-T6`, dejarla en la rama `main`, copiar `$X/wikis/T6` como
  `.wiki` y añadir `.wiki/` a `.git/info/exclude`.

Estos pasos salen de lo que se hizo en la sesión original. No se ha probado a
seguirlos desde cero con esta nota.
