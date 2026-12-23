---
title: "Lessons Learned: cómo medir si una wiki local ayuda a un LLM con cambios reales"
type: notes
source: session
ingested: 2026-12-23
tags: [lessons-learned, experimento, wiki-local, metodo, aislamiento, opencode, coste]
lesson_kind: lessons-learned
lesson_count: 6
category: notes
confidence: high
summary: "Seis lecciones de método: medir con cambios reales y no con preguntas; comprobar en las trazas que la wiki se consulta; sumar el gasto de los subagentes; vigilar el límite de OpenCode Go desde antes de empezar; aislar disco y red de cada ejecución; validar los tests que hacen de juez."
---

# Lessons Learned: cómo medir si una wiki local ayuda a un LLM con cambios reales

> Extraídas de la sesión del 2026-12-23. 6 lecciones sobre el diseño y la
> ejecución del protocolo de cambios reales del proyecto `wiki-vs-direct`.

## Lesson 1: Preguntar sobre el código no mide el trabajo sobre el código

**Category**: correction
**Context**: Tres rondas (HikariCP, mybatis-3, fetcharr) compararon `/wiki:query` con preguntas directas.
**Symptom**: El usuario señaló que la batería debía incluir sobre todo altas, bajas y modificaciones, además de consultas, y ser representativa y realista.
**Root cause**: El protocolo siguió al pie de la letra el `/wiki:query` del enunciado y perdió de vista lo que afirma la tesis: facilitar el trabajo de un LLM sobre un proyecto.
**Fix**: Reproducir cambios reales de un proyecto que use OpenSpec o similar. El enunciado sale de la spec, el juez son los tests del propio commit y la wiki se indica en el system prompt, sin imponer un comando.
**Rule**: Antes de medir, comprobar que la tarea de la prueba es la misma actividad de la que habla la tesis.

## Lesson 2: Tener la wiki delante no significa que el modelo la use

**Category**: gotcha
**Context**: Primeras ejecuciones de la condición con wiki (OpenCode, `qwen3.8-flash`).
**Symptom**: El modelo hizo `ls .wiki` y fue directo al código. Las dos condiciones habrían medido casi lo mismo.
**Root cause**: La indicación era débil: usar la skill `wiki-manager` «when you need to understand the project».
**Fix**: Pedir que la consulte antes de explorar el código, también a los subagentes. Se revisaron las primeras trazas, se descartó lo ejecutado y se empezó de cero antes de ver ningún resultado.
**Rule**: En una comparación con y sin una ayuda, verificar en las trazas que la ayuda se usa antes de lanzar la serie, y registrar cuántas veces se usa en cada ejecución.

## Lesson 3: El flujo de eventos de OpenCode no incluye el gasto de los subagentes

**Category**: gotcha
**Context**: Medir coste y tokens con `opencode run --format json`.
**Symptom**: Una ejecución parecía parada tras un paso y 0,0016 USD; un subagente `explore` llevaba 20 mensajes y 0,03 USD.
**Root cause**: El flujo solo emite los eventos de la sesión principal. Los subagentes son sesiones hijas, con `parent_id`, en `opencode.db`.
**Fix**: Sumar coste, tokens y herramientas de todas las sesiones de la base de datos de cada ejecución (`code/sdd/collect.py`).
**Rule**: Tomar el consumo de la fuente que registra todas las sesiones, y contrastarla con el flujo de eventos antes de comparar costes.

## Lesson 4: Con el límite de OpenCode Go agotado, las llamadas pueden seguir y cobrarse aparte

**Category**: correction
**Context**: Varias horas de ejecuciones en paralelo con OpenCode Go.
**Symptom**: La ventana de 5 horas estaba al 100 % y las ejecuciones seguían respondiendo sin ningún error. Lo sospechó el usuario, no la vigilancia de la prueba.
**Root cause**: Según la documentación de Go, con «Use balance» activado el exceso se paga del saldo de la cuenta. No se pudo ver si lo estaba, y nada consultaba el consumo.
**Fix**: `https://opencode.ai/zen/go/v1/usage` devuelve, con la misma clave, el estado de las ventanas de 5 horas, semanal y mensual. `code/sdd/allowance.sh` lo consulta antes de cada ejecución y cada minuto mientras corre; si se agota, avisa y corta la ejecución.
**Rule**: Consultar el límite de uso desde antes de la primera ejecución, avisar al usuario en el momento en que se alcance y no seguir sin su permiso, porque puede haber un cobro extra.

## Lesson 5: Aislar una ejecución es aislar también la red y la configuración

**Category**: pattern
**Context**: Evitar que el modelo encuentre la wiki, las specs o la solución original.
**Symptom**: En una ronda anterior, un control sin wiki exploró la carpeta de `llm-wiki` porque OpenCode anuncia los directorios externos permitidos. En esta, el proyecto es público y la solución está en GitHub.
**Root cause**: Borrar `.wiki/` y las specs de la copia de trabajo no quita las demás vías: configuración del agente, historial de git, otras copias en el disco y red.
**Fix**: Una configuración sin `llm-wiki` para la condición sin wiki, un repositorio de un solo commit, espacios de nombres propios de disco y red, y un filtro que solo deja pasar `opencode.ai` (`code/sdd/sandbox.sh`). El filtro se abre y se cierra con cada ejecución: uno compartido llegó a su tiempo máximo de dos horas y cortó tres ejecuciones y una actualización de la wiki.
**Rule**: Enumerar todas las vías por las que se puede llegar a la respuesta, cerrarlas y comprobarlo desde dentro; lo que una ejecución necesita debe vivir lo mismo que ella.

## Lesson 6: Los tests que hacen de juez también se validan

**Category**: pattern
**Context**: Usar como juez los tests que el proyecto añadió en el mismo commit del cambio.
**Symptom**: Algunos tests unitarios del commit usan clases internas nuevas, como `FieldSelection`; una solución correcta con otros nombres no compilaría con ellos.
**Root cause**: Esos tests comprueban una implementación concreta, no el comportamiento que pide el enunciado.
**Fix**: Usar solo las clases que prueban la API y ejecutarlas dos veces antes de empezar: deben fallar sin el cambio y pasar con el original. Las 8 tareas lo cumplieron.
**Rule**: Un juez es válido si falla sin el cambio, pasa con la solución de referencia y no depende de nombres internos que el enunciado no da.
