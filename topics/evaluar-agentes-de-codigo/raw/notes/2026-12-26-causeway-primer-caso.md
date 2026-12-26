---
title: "Primer caso comprobado: Apache Causeway"
source: "session"
type: notes
ingested: 2026-12-26
tags: [causeway, maven, test, validacion, sin-red]
summary: "El change guard-service-selection-during-context-shutdown vale como caso: su test falla antes del cambio con el error que describe la spec y pasa después. La ejecución de antes se hizo sin conexión."
---

# Primer caso comprobado: Apache Causeway

Ejecutado el 2026-12-26.

| Elemento | Valor |
|---|---|
| Proyecto | `apache/causeway`, rama principal, versión 4.0.0-SNAPSHOT, Apache-2.0 |
| Change | `guard-service-selection-during-context-shutdown` |
| Commit con la spec | `b70959c20bfa` |
| Commit con el código | `563b73de1f91` |
| Diferencia | `ServiceRegistryDefault.java` y un test nuevo, `ServiceRegistryDefaultTest` (módulo `core/mmtest`), además de anotaciones de la spec |
| Entorno | Java 21, Maven 3.9.12 |

## Resultado

| Versión | Tests | Detalle |
|---|---|---|
| Padre del commit de código, con el test nuevo | 1 de 2 | `selectReturnsEmptyWhenSpringContextHolderIsUnavailable`: `NullPointerException`, `iocContainer` es null |
| Commit de código | 2 de 2 | — |

El otro test pasa también antes: comprueba que no se rompe lo que funcionaba. La
spec tiene 4 escenarios.

## Cómo se ejecutó

1. Extraer cada versión con `git archive` y copiar el test nuevo en la de antes.
2. Instalar primero el módulo auxiliar, que no está publicado:
   `mvn -f supplemental-model/pom.xml install`.
3. `mvn -pl core/mmtest -am test -Dtest=ServiceRegistryDefaultTest -Dsurefire.failIfNoSpecifiedTests=false`.

La versión de antes se ejecutó con `-o`, sin conexión. El repositorio local de
Maven ocupó 111 MB y cada ejecución tardó menos de un minuto.

## Tropiezos

- El proyecto rechaza Maven 3.9.11: pide 3.9.12 o posterior.
- El espejo `https://maven-central.storage-download.googleapis.com/maven2/`
  evitó los errores 429 de Maven Central.
- Traer un commit con `git fetch --depth` a un clon completo recorta su
  historial: el filtro pasó de 21 casos a 8 hasta deshacerlo con
  `git fetch --unshallow`.

## Sobre los 21 casos de Causeway

Todos traen tests, 236 nuevos en total, y sus specs suman 370 escenarios. Casi
todos se llaman `reconcile-…`: por los nombres y las propuestas leídas, trasladan
a la versión 4 la función de grabar y repetir comandos. Hay poca variedad. Los
commits vistos son de una misma persona.
