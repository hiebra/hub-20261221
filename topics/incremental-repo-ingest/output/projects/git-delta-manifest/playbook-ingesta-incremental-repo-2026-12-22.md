---
title: "Playbook: ingerir un repositorio git cambiante por referencia y compilar por delta"
type: report
sources:
  - wiki/topics/ingesta-incremental-de-repos-git.md
  - wiki/concepts/manifiesto-git-por-referencia.md
  - wiki/concepts/puntero-delta.md
  - wiki/concepts/checkpoint-ultimo-commit-ingerido.md
  - wiki/concepts/delta-barato-con-clon-blobless.md
  - wiki/concepts/compilacion-incremental-por-delta.md
  - wiki/concepts/limites-del-diff-como-fuente.md
  - wiki/references/sistemas-de-actualizacion-incremental.md
generated: 2026-12-22
updated: 2026-12-23
project: git-delta-manifest
---

# Playbook: ingerir un repositorio git cambiante por referencia y compilar por delta

## La pregunta

Cómo ingerir de forma eficiente un repositorio de código cambiante en una wiki
llm-wiki, sin depender de tags ni releases, de modo que la compilación sea
incremental: hay un último commit ingerido y el diff con el commit actual es
una fuente nueva. Con el mínimo esfuerzo y sin copiar, solo por referencia.

## Respuesta corta

Se puede, con lo que el plugin ya trae más un script pequeño:

1. La primera vez se escribe un **puntero baseline**: el commit fijado.
2. Cada vez siguiente se escribe un **puntero delta**: el commit
   nuevo y la orden git que lista lo que cambió desde el puntero anterior. Esa
   es la "nueva fuente". El diff no se guarda: se recalcula.
3. El **último commit ingerido** es el `revision` del puntero más reciente.
   No hay fichero de estado.
4. Se compila con `/wiki:compile --source <delta>`. El delta dice qué artículos
   revisar; lo que se escribe sale de leer el fichero en el commit actual.

El código nunca entra en el hub. Calcular el delta no descarga ningún fichero
y no gasta tokens.

## Hallazgos por sub-pregunta

**¿Dónde guardar el último commit ingerido?** En el estado propio del
consumidor, como SHA completo, y avanzarlo solo cuando la ejecución termina
bien. Aquí vive en el frontmatter del último puntero. Antes de usarlo se
comprueba que existe (`git cat-file -e`) y si es ancestro del actual
(`git merge-base --is-ancestor`).

**¿Cuál es el delta más barato?**
`git diff --name-status -M100% <base> <actual>`. Da estado y ruta leyendo solo
árboles. En un clon
`--filter=blob:none` no descarga nada; lo confirman las pruebas de git y el
experimento de esta wiki.

**¿Cómo citar sin copiar?** `colección@commit:ruta`. Se lee con
`git show commit:ruta`.

**¿Cómo lo hacen otros?** Guardan un SHA y usan `git diff --name-status` para
elegir qué releer, o comparan hashes de contenido. Todos mantienen un mapa
inverso de fuente a página y una vuelta atrás a reconstrucción completa.
Ninguno guarda el diff como fuente.

**¿Dónde falla?** El diff no explica el porqué; no señala qué artículos
dependen de lo cambiado; las referencias a código renombrado o borrado caducan
sin avisar; parchear sobre parcheado acumula error. Las medidas están en los
pasos 3 a 5.

## Procedimiento

En lo que sigue, `HUB` es la ruta del hub, `TEMA` el topic wiki donde se
documenta el repositorio y `COL` el nombre corto de la colección. Los scripts
están en `code/`, junto a este fichero.

### 1. Baseline, una sola vez

Con el repositorio ya clonado en la máquina (en una sesión en la nube, añadido
junto al hub). En este modo el script no hace `fetch`; se trae lo nuevo antes:

```bash
git -C ../mi-proyecto fetch origin
```

```bash
bash code/git-delta-manifest.sh "$HUB/topics/TEMA" COL ../mi-proyecto origin/main
```

Con solo la URL, el script crea un espejo sin blobs en
`~/.cache/llm-wiki/mirrors/COL.git`:

```bash
bash code/git-delta-manifest.sh "$HUB/topics/TEMA" COL https://github.com/owner/repo
```

Para limitar la ingesta a directorios o ficheros concretos, se añaden al final,
después de la referencia:

```bash
bash code/git-delta-manifest.sh "$HUB/topics/TEMA" COL ../mi-proyecto origin/main src/core/ docs/api.md ':!src/core/gen/'
```

El filtro queda guardado en el puntero: en las siguientes ejecuciones no hay
que repetirlo. Pasar otro distinto crea un baseline nuevo, y `.` vuelve al
repositorio entero.

El script imprime la ruta del puntero creado en `raw/repos/`.

Después, la primera compilación normal: `/wiki:compile --wiki TEMA`. Aquí sí
hay que leer código, tanto como artículos se quieran escribir.

### 2. Cada vez que se quiera poner la wiki al día

La misma orden. Hay tres resultados posibles:

| Resultado | Significado |
|---|---|
| no imprime nada | no hay cambios en las rutas elegidas |
| imprime un `…-NNNN-<sha>.md` con `manifest_kind: delta` | hay cambios; es la fuente nueva |
| imprime un puntero `baseline` con nota `rebaseline` | el commit base ya no existe, o cambió el filtro de rutas |

### 3. Compilar el delta

```text
/wiki:compile --source raw/repos/<el-delta>.md --wiki TEMA
```

El compilador ejecuta las órdenes git que trae el puntero, así que necesita
acceso al checkout o al espejo. `/wiki:compile` no trae git preaprobado: puede
pedir permiso la primera vez.

Conviene usar `--source` siempre. La compilación incremental por defecto
compara fechas con resolución de un día y puede saltarse un delta ingerido el
mismo día que la última compilación.

### 4. Reglas para la guía de tema

Pegar en `schema.md` del topic wiki `TEMA`. El compilador lee ese fichero
entero antes de planificar.

```markdown
## Source Conventions

- El código de COL no se copia a raw/. Se cita en el cuerpo de los artículos
  como `COL@<commit completo>:<ruta>` y se lee con `git show <commit>:<ruta>`.
- El repositorio de COL está en <ruta del checkout o del espejo>.
- Los punteros de raw/repos/ no listan rutas: llevan la orden git que las lista.
  Ejecutarla en el repositorio. La base de un delta es el `revision` del puntero
  que indica `supersedes`.

## Compile Guidance

Al compilar un puntero delta:

- Ejecutar sus órdenes `git diff --name-status` y `git log`.
- Para cada ruta, buscar los artículos que citan esa ruta
  (`grep -rl "COL@[0-9a-f]*:<ruta>" wiki/`). Los demás artículos no se tocan.
- Estado M: leer el fichero en `revision`, revisar las afirmaciones y cambiar el
  commit de la cita. Usar `git diff <base> <revision> -- <ruta>` solo
  para orientarse; lo que se escribe sale del fichero actual.
- Estado R100: actualizar ruta y commit en las citas; no releer.
- Estado D: retirar o marcar las afirmaciones. Si un artículo se queda sin citas
  de código, señalarlo para revisión humana; no borrarlo.
- Estado A: añadirla a un artículo existente del mismo módulo si encaja, o
  proponer uno nuevo; si no, solo anotarla. Una D y una A en el mismo
  directorio pueden ser un renombrado con edición.
- Añadir el puntero a `sources:` de cada artículo modificado.
- Anotar cada delta en wiki/references/COL-historial-de-cambios.md, con el
  rango de commits y una línea por cambio relevante, citando el delta en
  `sources:`.

Al compilar un puntero baseline que tiene `supersedes`:

- No reescribir la wiki. Listar sus rutas y comparar con las citas: tratar como
  A las rutas sin citar, como M las citas cuyo fichero cambió y como D las que
  ya no están en la lista.
```

### 5. Comprobación de citas

```bash
bash code/check-citations.sh "$HUB/topics/TEMA" COL ../mi-proyecto origin/main
```

Lista cada cita como `current`, `stale`, `gone` o `lost` y sale con estado 1
si alguna no está al día. Sirve para dos cosas: antes de compilar, como lista
de trabajo; después, para confirmar que no quedó nada atrás. No lee ningún
fichero.

### 6. Mantenimiento ocasional

- **Baseline nuevo** cada cierto número de deltas (al cambiar los filtros de
  ruta es automático): `BASELINE=1 bash code/git-delta-manifest.sh …`.
- **`/wiki:lint`** tras compilar. Lint no avisa de un delta sin compilar,
  porque exime a los punteros de la cobertura; el artículo de historial de
  cambios cumple esa función.

## Si no se quiere usar el script

`/wiki:ingest-collection <repo> --adapter git --manifest-only --revision HEAD --include '<patrones>'`
en cada puesta al día. Cada ejecución escribe un manifiesto completo y la
compilación tiene que comparar dos listados. Funciona, pero el coste crece con
el tamaño del repositorio y no hay renombrados ni contexto de commits.

## Cosas a tener en cuenta en sesiones en la nube

- El checkpoint es un fichero en `raw/repos/` del hub. Solo existe para
  sesiones futuras cuando la rama de la sesión se fusiona en `main`. Si no se
  fusiona, la siguiente sesión parte del checkpoint anterior y el delta sale
  más grande, sin pérdida.
- Conviene fusionar la rama de cada sesión antes de la siguiente puesta al
  día. Si dos ramas sin fusionar crean punteros con el mismo `seq`, el
  orden entre ellos queda ambiguo.
- Con un checkout local, pasar `origin/main` como referencia y no `HEAD`,
  que en una sesión apunta a la rama de trabajo. Con una URL, el valor por
  defecto `HEAD` ya es la rama principal del remoto.
- El espejo sin blobs no sobrevive al contenedor. Recrearlo cuesta solo
  commits y árboles.

## Límites conocidos

- La compilación con estas reglas no se ha ejecutado sobre un repositorio
  real.
- No se ha probado contra GitHub ni GitLab. Queda por comprobar si sirven por
  SHA un commit que dejó de ser alcanzable tras un force-push; si no, el
  resultado es un baseline nuevo.
- Los renombrados con edición aparecen como borrado más alta.
- Un cambio de comportamiento en código que un artículo no cita no marca nada.
- Submódulos, LFS y repositorios SHA-256 no se han probado.

## Tesis que se podrían comprobar

1. Compilar desde un puntero delta más la lectura del fichero actual
   produce artículos tan correctos como una recompilación completa con menos
   de una quinta parte de los tokens.
2. Las citas `colección@commit:ruta` bastan como índice inverso: señalan al
   menos nueve de cada diez artículos que una persona marcaría como afectados
   por un cambio.
3. GitHub sirve por SHA los commits que quedaron inalcanzables tras un
   force-push durante al menos 30 días.

## Fuentes

Artículos de la wiki listados en el frontmatter. Las fuentes primarias están
en `raw/` y se citan desde cada artículo.
