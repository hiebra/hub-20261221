# Batería de casos desde OpenSpec

Construir una batería de pruebas para agentes que programan, con changes reales
de OpenSpec, que se ejecute sin internet y con un modelo on-prem. Qué es un caso
y por qué: [batería de casos](../../../wiki/topics/bateria-de-casos-desde-openspec.md).

## Contenido

- `code/collect.sh` — busca en GitHub repositorios de JVM que usan OpenSpec.
- `code/rule.py` — comprueba en el historial qué changes cumplen la regla. Los
  clones van en `$CLONES`; necesita el historial completo.
- `code/check_cases.py` — ejecuta los tests de cada caso antes y después del cambio,
  sin red.
- `code/judge_names.py` — busca nombres que los tests exigen y la spec no da.
- `data/candidatos-jvm.tsv` — 141 repositorios con casos que traen código y tests.
- `data/causeway-casos.tsv` — los 21 casos de Apache Causeway y su resultado.
  `validado`: `si`, `incompleto` (comprueba solo una parte), `ajustar` (retocar
  los tests) o `derivar` (escribirlos desde la spec). `base` es el punto de
  partida del agente.
