---
title: "Decisiones sobre la batería de casos"
source: "session"
type: notes
ingested: 2026-12-26
tags: [decision, caso, openspec, aislamiento, on-prem]
summary: "Lo que decidió el usuario sobre la batería, con su porqué y las alternativas descartadas: casos de OpenSpec, sin update, juzgados con tests, en un entorno sin internet con un modelo on-prem."
---

# Decisiones sobre la batería de casos

Decisiones tomadas en conversación entre el 2026-12-24 y el 2026-12-26.

## Objetivo

Construir una batería de pruebas de desarrollo con agentes, en Java con
preferencia, que se ejecuta **sin internet y con un modelo on-prem**. Cada
componente observado ve lo mínimo que necesita en cada experimento.

## Decisiones

1. **El encargo de un `apply` es la spec más el working tree de ese momento.**
   Lo formuló el usuario. Solo vale si no hubo un `update` después.
2. **Se descarta todo change con un `update` intermedio.** El usuario llegó a
   ello paso a paso: sin el código del primer `apply`, el primer encargo no
   tiene con qué compararse y el segundo no tiene punto de partida. Dar la spec
   corregida desde el principio es otro trabajo, más fácil, porque ya incluye lo
   aprendido. Primero se aceptaban los que guardaron el código intermedio;
   después se simplificó descartando todos.
3. **Se usa la disciplina de git tal como está definida, sin ampliarla.** No se
   exige que el `apply` se haga en `main` ni que el proyecto declare el esquema
   `intent-driven`: se comprueba en el historial.
4. **Se renuncia a que el encargo sea de una persona.** Chocaba con poder
   juzgarlo con claridad, y se eligió lo segundo.
5. **El juez son tests.** Los que llegaron con el código o, si no bastan,
   derivados de los escenarios de la spec.
6. **No se añaden los changes con `update` aunque existan los commits de cada
   `apply`.** Hay demasiado pocos (ver las cifras de la nota de fuentes).

## Descartado, y por qué

- **Pull requests de Copilot como fuente.** Guardan el encargo de la persona y
  hay miles, pero un encargo abierto es difícil de juzgar.
- **Spec Kit.** Guarda a la vez el encargo de la persona y la spec, pero casi
  todos los proyectos meten spec y código en el mismo commit.
- **Capturar encargos propios mientras se trabaja.** Se propuso; el usuario
  prefirió buscar proyectos existentes.
- **Encadenar changes de un mismo proyecto.** Innecesario: si cada caso parte de
  su commit real, los cambios intermedios ya están en el código.
