---
title: "Batería de casos a partir de changes de OpenSpec"
category: topic
sources:
  - raw/notes/2026-12-26-decisiones-de-la-bateria.md
  - raw/notes/2026-12-26-busqueda-de-fuentes.md
  - raw/notes/2026-12-26-causeway-primer-caso.md
  - raw/notes/2026-12-26-causeway-21-casos-comprobados.md
created: 2026-12-26
updated: 2026-12-26
tags: [bateria, caso, openspec, juez, aislamiento, agentes-de-codigo]
aliases: [banco de pruebas de agentes, casos openspec]
confidence: medium
volatility: warm
summary: "Qué es un caso, qué changes sirven, cómo se juzgan y qué ve cada componente, para evaluar agentes de código con trabajo real y sin internet."
---

# Batería de casos a partir de changes de OpenSpec

> Un change archivado puede convertirse en una prueba para un agente: se le da la spec y el proyecto tal como estaba, y sus tests dicen si lo ha hecho. Pero solo sirve si la spec archivada es de verdad la que se encargó, y eso ocurre en una minoría de proyectos.

## Qué es un caso

| Pieza | De dónde sale |
|---|---|
| Encargo | La spec: propuesta, requisitos y diseño, tal como llegaron a la rama principal |
| Punto de partida | El proyecto justo antes de que llegara el código |
| Juez | Los tests del change |
| Referencia | El código original, para comparar; no es el único correcto |

## Qué changes sirven

En la rama principal se tienen que ver tres pasos separados, y la spec no puede
cambiar entre el primero y el último:

```text
1   la spec llega sola
2   llega el código
3   se archiva, sin código
```

- **Sin `update`,** porque una spec corregida lleva dentro lo aprendido en un
  intento anterior. Dársela a un agente desde el principio es pedirle otro
  trabajo, más fácil.
- **Sin otros changes abiertos a la vez,** para saber que el código es suyo.
- **Se comprueba, no se pregunta.** Que un proyecto declare la disciplina no
  significa que la cumpla. Ver [[disciplina-de-commit-en-sdd|Disciplina de commit en SDD]] ([Disciplina de commit en SDD](../concepts/disciplina-de-commit-en-sdd.md)).

## Cuándo es válido el juez

1. Sus tests **fallan antes** del cambio y **pasan con el código original**.
2. Solo exigen lo que ya existía o lo que la spec da: nombres, parámetros, tipos
   y textos. Si usan una clase inventada en la solución original, otra solución
   correcta no compilaría.
3. No necesitan red ni servicios externos.

Si no se cumple lo segundo, se pueden derivar tests de los escenarios
WHEN/THEN. Hay que escribirlos sin mirar la solución y pasarles la misma prueba.

**La segunda condición es la que falla.** En los 21 casos de Causeway los tests
distinguen antes y después, sin red, pero solo 5 valen tal cual. Otro comprueba
solo una parte, 4 necesitan un retoque y 11, tests derivados. Una comprobación
que se limite a «antes falla, después pasa» los habría dado todos por buenos.
Detalle: [los 21 casos](../../raw/notes/2026-12-26-causeway-21-casos-comprobados.md).

## Qué ve cada componente

| Se observa | Ve | No está |
|---|---|---|
| Programar desde una spec | La spec y el proyecto de antes | Tests del change, solución, otros changes, historial |
| Una ayuda, como una wiki o un buscador | Lo mismo, más la ayuda | Lo mismo |
| Comprobar el resultado | El código entregado y los tests | Qué agente lo hizo y con qué ayuda |

Lo que no debe verse no está en el entorno: no basta con pedir que se ignore.

## Límites que conviene recordar

- **Sesgo hacia lo fácil.** Descartar los `update` deja los cambios que salieron
  bien a la primera. Si todo sale resuelto, la batería no compara nada. La
  dificultad se busca por tamaño.
- **Exigir tests válidos lo acentúa.** En Causeway, los casos que valen tal cual
  tocan entre 1 y 6 ficheros; casi todos los grandes necesitan tests derivados.
- **El código entre la spec y el archivo puede ser de otros.** El punto de partida
  es el padre del primer commit del change, no el commit de la spec.
- **El riesgo contrario con un modelo on-prem pequeño:** que lo falle todo.
- **Fuga por entrenamiento.** Los proyectos son públicos. El aislamiento no
  impide que el modelo ya conozca la solución; ayudan los changes posteriores a
  su fecha de corte.
- **Aislar mide piezas, no la práctica.** Un agente real sí ve el historial y la
  documentación.

## See Also

- [[disciplina-de-commit-en-sdd|Disciplina de commit en SDD]] ([Disciplina de commit en SDD](../concepts/disciplina-de-commit-en-sdd.md)) — por qué hacen falta commits separados
- [Cómo medir si una wiki local ayuda a un LLM](../../../local-wiki-code-cache/wiki/topics/medir-si-una-wiki-ayuda-a-un-llm.md) — método de comparación y lista de comprobación, en otro topic

## Sources

- [Decisiones sobre la batería de casos](../../raw/notes/2026-12-26-decisiones-de-la-bateria.md)
- [Búsqueda de fuentes de casos: cifras](../../raw/notes/2026-12-26-busqueda-de-fuentes.md)
- [Primer caso comprobado: Apache Causeway](../../raw/notes/2026-12-26-causeway-primer-caso.md)
- [Los 21 casos de Causeway, comprobados](../../raw/notes/2026-12-26-causeway-21-casos-comprobados.md)
