---
title: "Cómo medir si una wiki local ayuda a un LLM"
category: topic
sources:
  - raw/notes/2026-12-23-ll-medir-wiki-local-con-cambios-reales.md
created: 2026-12-23
updated: 2026-12-23
tags: [experimento, metodo, wiki-local, aislamiento, coste, agentes-de-codigo]
aliases: [medir una wiki local, experimento con y sin wiki]
confidence: medium
volatility: warm
summary: "Guía para comparar un LLM con y sin wiki local sobre un proyecto de código: medir trabajo real, asegurar que la wiki se usa, cerrar las vías a la respuesta, validar el juez y contar todo el gasto."
---

# Cómo medir si una wiki local ayuda a un LLM

> Comparar un LLM con y sin wiki parece sencillo: la misma tarea dos veces y se mira cuál sale mejor. La comparación solo vale si la tarea es trabajo real, la wiki se usa de verdad, la respuesta no llega por otra vía, el juez es válido y se cuenta todo el gasto. Cada una de esas condiciones falló, o estuvo a punto de fallar, en los experimentos de este topic.

La experiencia es de un solo equipo, con dos agentes (Claude Code y OpenCode) y pocos proyectos. Los principios son generales; los detalles de herramientas pueden cambiar.

## Antes de empezar

**Medir la actividad de la que habla la tesis.** Si se afirma que la wiki facilita el trabajo sobre un proyecto, la prueba tiene que ser trabajo: altas, bajas y modificaciones, además de consultas. Una batería de preguntas mide otra cosa. Una buena fuente de tareas realistas son los cambios de un proyecto que use specs (OpenSpec o similar): la spec da el enunciado y el commit da los tests.

**Validar el juez.** Los tests del propio commit sirven como juez si cumplen tres condiciones:

- fallan sin el cambio;
- pasan con la solución original;
- no dependen de nombres internos que el enunciado no menciona. Un test unitario sobre una clase nueva rechazaría una solución correcta con otros nombres, así que conviene quedarse con los que prueban la API.

**Cerrar todas las vías a la respuesta.** Borrar la wiki y las specs de la copia de trabajo no basta. Quedan la configuración del agente, que puede anunciar otras carpetas, el historial de git, otras copias en el disco y la red, si el proyecto es público. El aislamiento se comprueba desde dentro, intentando llegar a la respuesta.

## Al lanzar

**Comprobar en las trazas que la wiki se usa.** Tenerla delante no significa que el modelo la consulte: con una indicación débil la listó y fue directo al código. Si no se mira, las dos condiciones miden casi lo mismo y el empate parece un resultado. Hay que revisar las primeras ejecuciones antes de lanzar la serie. Si se cambia la indicación, se empieza de cero y antes de ver resultados.

**Vigilar el límite de uso.** Puede que nada falle al agotarlo: en OpenCode Go las llamadas siguen si la cuenta permite pagar el exceso con su saldo. El límite se consulta antes de la primera ejecución y durante todas, se avisa al alcanzarlo y no se sigue sin permiso de quien paga.

**Que lo que necesita una ejecución dure lo mismo que ella.** Un servicio compartido que se cae a mitad de la serie estropea varias ejecuciones a la vez.

## Al medir

**Contar todo el gasto.** El flujo de eventos de un agente puede mostrar solo la sesión principal. En OpenCode, lo que gastan los subagentes está en su base de datos y no en el flujo. Conviene contrastar las dos fuentes antes de comparar costes.

**Registrar cuántas veces se consulta la wiki en cada ejecución,** para distinguir «la wiki no ayuda» de «la wiki no se usó».

## Lista de comprobación

| Pregunta | Si la respuesta es no |
|---|---|
| ¿La tarea es la actividad de la que habla la tesis? | Se mide otra cosa |
| ¿El juez falla sin el cambio y pasa con el original? | El acierto no significa nada |
| ¿Se ha intentado, sin éxito, llegar a la respuesta desde dentro? | El modelo puede copiarla |
| ¿Las trazas muestran que consulta la wiki? | Las dos condiciones son la misma |
| ¿El coste incluye los subagentes? | La comparación de costes es falsa |
| ¿Hay aviso y corte al llegar al límite de uso? | Puede haber un cobro inesperado |

## See Also

- [[wiki-local-como-cache-del-codigo|Tesis: wiki local como caché del código]] ([Tesis: wiki local como caché del código](../theses/wiki-local-como-cache-del-codigo.md)) — la tesis que se pone a prueba con este método

## Sources

- [Lessons Learned: cómo medir si una wiki local ayuda a un LLM con cambios reales](../../raw/notes/2026-12-23-ll-medir-wiki-local-con-cambios-reales.md)
