---
title: "Los 21 casos de Causeway, comprobados"
source: "session"
type: notes
ingested: 2026-12-26
tags: [causeway, validacion, juez, tests, sin-red]
summary: "En los 21 casos los tests distinguen antes y después, sin red. Pero solo en 5 juzgan bien a otra solución correcta; 1 comprueba solo una parte, 4 necesitan un retoque y 11 usan nombres que la spec no da."
---

# Los 21 casos de Causeway, comprobados

Ejecutado el 2026-12-26 con `output/projects/bateria-openspec/code/check_cases.py`.
Completa la [nota del primer caso](2026-12-26-causeway-primer-caso.md).

En los 21, los tests del change **pasan todos después** y **antes fallan o no
compilan**. Eso no basta: un test que no compila porque busca una clase
inventada por la solución original suspendería también a otra solución
correcta. Por eso se miró además si la spec da todo lo que los tests exigen.

| Resultado | Casos |
|---|---|
| Valen | 5 |
| Vale, pero comprueba solo una parte | 1 |
| Necesitan un retoque de los tests | 4 |
| Necesitan tests derivados de la spec | 11 |

## Valen

| Change | Ficheros de la solución | Tests antes | Tests después | Observación |
|---|---|---|---|---|
| `guard-service-selection-during-context-shutdown` | 1 | 1 fallan de 2 | 2 pasan | - |
| `reconcile-mixin-domain-event-isolation` | 6 | 4 fallan de 49 | 49 pasan | - |
| `reconcile-replay-import-idempotency` | 1 | 1 fallan de 3 | 3 pasan | Un test comprueba un identificador mal formado, que la spec no menciona; ya pasaba antes |
| `reconcile-command-yaml-strictness` | 1 | 1 fallan de 2 | 2 pasan | - |
| `reconcile-command-manager-page-limit` | 3 | no compila | 11 pasan | - |

En `reconcile-command-manager-page-limit` los tests no compilan antes porque
usan `MAX_LIMIT`, un nombre que la spec sí da.

## Vale, pero comprueba solo una parte

| Change | Ficheros de la solución | Tests antes | Tests después | Observación |
|---|---|---|---|---|
| `reconcile-collection-summary-view-config` | 2 | no compila | 2 pasan | Solo comprueba que existe la propiedad, no que desactive la vista |

## Necesitan un retoque

| Change | Ficheros de la solución | Tests antes | Tests después | Observación |
|---|---|---|---|---|
| `reconcile-command-reference-data` | 8 | no compila | 13 pasan | La spec pide un método estático que combine clasificadores, sin dar su nombre ni el orden de sus parámetros |
| `reconcile-replay-failure-continuation` | 2 | 5 fallan de 21 | 21 pasan | Exige el texto exacto del fallo sin prefijo, que la spec no fija |
| `reconcile-replayable-command-presentation` | 5 | no compila | 11 pasan | Exige que getTarget() devuelva un String; la spec dice «bookmark/object» |
| `reconcile-per-command-export` | 3 | no compila | 2 pasan | Exige los parámetros de act() y el mensaje «No command DTO to export.», que la spec no da |

## Necesitan tests derivados

La última columna da ejemplos de lo que los tests usan y la spec no nombra.

| Change | Ficheros de la solución | Tests antes | Tests después | Observación |
|---|---|---|---|---|
| `reconcile-command-recording-core-policy` | 14 | no compila | 14 pasan | CommandLogPauseState |
| `reconcile-command-result-metadata` | 2 | no compila | 17 pasan | CommandDtoUtils.toYamlExport y un método privado, setCommandResultIfEntity |
| `reconcile-recording-aware-publishing` | 5 | no compila | 26 pasan | EnabledByRecordingSupport, SafeEnabledByRecordingSupport |
| `reconcile-synthetic-command-navigation` | 24 | no compila | 10 pasan | SyntheticNavigationActionFactory y otras del paquete facets.actions.synthetic |
| `reconcile-command-replay-mapping` | 9 | no compila | 42 pasan | mappingFor, replayResultMapping y otros |
| `reconcile-persistent-replay-mapping` | 11 | no compila | 19 pasan | CommandReplayResultMappingRepositoryAbstract y otros |
| `reconcile-replayable-command-projection` | 13 | no compila | 19 pasan | findForegroundSinceTimestamp, ReplayableCommand_next y otros |
| `reconcile-command-export-reachability` | 6 | no compila | 22 pasan | validateKnownTargets, isExportRoot |
| `reconcile-command-export-import` | 6 | no compila | 29 pasan | CommandManager_exportSequence, CommandManager_importCommands |
| `reconcile-command-manager-workflows` | 7 | no compila | 19 pasan | CommandManager_excludeCommands, CommandManager_moveCommands y otros |
| `reconcile-command-background-gates` | 7 | no compila | 34 pasan | ReplayPendingBackgroundCommands, CommandManager_replayOrRetryNext y otros |

## Lo que se ve

- **Los que valen son pequeños.** Su solución toca entre 1 y 6 ficheros. De los
  11 que necesitan tests derivados, 9 tocan 6 o más.
- **El de 12 commits no era tan grande.** En `reconcile-command-reference-data`,
  el código del change es un solo commit, `cd50544b6385`; los demás son trabajo
  de otras personas que llegó entre medias. El punto de partida correcto es
  `d72bf3bd6c65`, no el commit de la spec. `rule.py` cuenta como del change todo
  el código que llega entre la spec y el archivo.

## Cómo se ejecutó

- Java 21 y Maven 3.9.12. Una primera ejecución con red llena el repositorio
  local de Maven; las que cuentan van con `mvn -o` dentro de un espacio de red
  propio y sin interfaces (`unshare -n`).
- La versión de antes es el padre del commit de código con los tests copiados
  encima, y se ejecuta módulo a módulo: así, uno que no compila no oculta a los
  demás.
- Cada ejecución tarda entre medio minuto y dos minutos.

## Tropiezo

`-Dtest=Clase` no ejecuta los tests de sus clases internas. En
`reconcile-mixin-domain-event-isolation` corrían 10 de 49 sin ningún aviso; hay
que añadir `Clase$*`. Se detectó comparando los tests ejecutados con las
anotaciones `@Test`; en los otros casos no faltaba ninguno.

## Límites

- `judge_names.py` compara nombres, pero no ve parámetros, tipos ni textos
  exactos. Los 10 casos sin nombres ausentes se leyeron a mano; los otros 11 no
  se leyeron enteros.
- Que un caso valga es un juicio sobre sus tests. No se ha probado con una
  segunda solución correcta.
- No se ha medido qué parte de los escenarios de cada spec cubren los tests.
