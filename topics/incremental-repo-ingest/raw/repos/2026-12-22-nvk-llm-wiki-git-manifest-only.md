---
title: "nvk/llm-wiki v1.0.0: Git collection ingest, --manifest-only and incremental compile rules"
source: "https://github.com/nvk/llm-wiki"
type: repos
ingested: 2026-12-22
tags: [llm-wiki, manifest-only, git-adapter, incremental-compile, provenance]
summary: "What the llm-wiki plugin (v1.0.0) already specifies for ingesting a Git repository by reference: the --manifest-only/--revision mode, the Path | Blob SHA manifest, the citation form <collection>@<commit>:<path>, raw immutability, and how incremental compile and lint treat manifests. Read from the installed plugin and cross-checked against the upstream master docs."
credibility: high
fetched: 2026-12-22
---

# nvk/llm-wiki v1.0.0: Git collection ingest, `--manifest-only` and incremental compile rules

Primary documentation of the target tool. Read directly from the plugin
installed in this session (`plugin.json` version 1.0.0; files
`commands/ingest-collection.md`, `commands/compile.md`,
`skills/wiki-manager/references/{ingestion,compilation,refresh,linting,wiki-structure,adapters,datasets}.md`,
`scripts/llm-wiki`) and cross-checked by a research agent against upstream
`master` (`claude-plugin/skills/wiki-manager/references/ingestion.md`,
`AGENTS.md`, README). The README changelog for v1.0.0 lists "pinned Git
manifest-only ingestion".

## Git adapter, default mode

- `/wiki:ingest-collection <repo>` with the `git` adapter: `git clone --depth 1`
  (or a local path), `git rev-parse HEAD`,
  `git ls-tree -r --format='%(objectname) %(path)' HEAD`.
- Writes one manifest to `raw/repos/` (tags `collection`, `collection-manifest`,
  `git`) plus one child raw source per file under `raw/articles/`, with the
  full upstream text in the body. Child frontmatter: `collection`,
  `upstream_id` (repo-relative path), `upstream_type: git-file`, `revision`
  (commit SHA), `sha` (blob SHA), `canonical_url`.
- Candidate files are text-like docs only: `.md`, `.mediawiki`, `.wiki`,
  `.rst`, `.txt`, `.adoc`. Scripts, binaries, vendored dependencies and test
  vectors are excluded by default. The adapter is written for document
  repositories (BIPs), not for source code.
- Dedup key: `collection` + `upstream_id` + `revision`/`sha`. "If the upstream
  item changed, write a new immutable raw source; do not overwrite the old one."

## `--manifest-only` and `--revision <ref>` (Git only)

- `--manifest-only`: "Pin the selected files as path/blob-SHA rows in one
  immutable manifest and write no child raw copies." It "keeps Git-owned file
  bodies in Git instead of duplicating them under `raw/articles/`".
- `--revision <ref>`: resolve `<ref>^{commit}` to a full SHA instead of
  assuming `HEAD`.
- Requires "a local repository or … a full clone (never `--depth 1`) so the
  selected revision is actually available while validating it".
- Commands: `git -C <repo> rev-parse '<ref>^{commit}'` and
  `git -C <repo> ls-tree -r --full-tree --format='%(objectname) %(path)' <commit>`.
- Manifest body is a `| Path | Blob SHA |` table; frontmatter carries
  `manifest_only: true`.
- "A compiled article cites the manifest in `sources:` and may use
  `<collection>@<commit>:<path>` for claim-level locations."
- "A later revision gets a new dated manifest; never edit the prior manifest."

What is **not** specified: any delta or `--since` mode, a manifest-to-manifest
diff, a stored "last ingested commit", a line-range convention, or handling of
rewritten history. Every run of `--manifest-only` produces a full listing.

## Incremental compile

- Default compile is incremental: "Only process sources ingested since the last
  compilation date (from master `_index.md`). Compare source `ingested` dates
  against `Last compiled`." Granularity is a calendar date.
- `/wiki:compile --source <path>` compiles exactly one raw source.
- Step 0 of every compile reads the topic guide `schema.md` in full; its
  `## Compile Guidance` and `## Source Conventions` sections are topic-local
  planning input. It cannot redefine categories, directories or required
  frontmatter.
- Updated articles are edited in place ("Integrate new information … using
  Edit (not full rewrite)"), the new source is appended to `sources:`.

## Lint and manifests

- Raw sources tagged `collection-manifest` are exempt from the orphan-source
  warning and from the coverage check (C4b, C6); `scripts/llm-wiki`
  `check_coverage` skips them. Consequence: lint will not report a manifest
  that was never compiled.
- A raw source whose scalar `source:` is a local path must resolve to an
  existing file or directory (C4b). URLs are not checked.
- The deterministic checker accepted extra frontmatter keys on a manifest
  (`base_revision`, `manifest_kind`, `seq`, `supersedes`) with no finding; see
  the experiment note in this wiki.

## Related by-reference mechanisms in the same plugin

- **Refresh** (`references/refresh.md`): a changed upstream source becomes a new
  raw file with `supersedes: <old raw path>`; the article keeps both paths in
  `sources:`; "Recompile only the affected claims". No automatic
  recompilation, and `verified` is human-only.
- **Dataset registry** (`references/datasets.md`): "The registry stores
  manifests, schema notes, small samples, profiles, query recipes, and
  provenance. The actual dataset stays external." Aimed at row-like data
  queried in place, not at source trees.
- **Private adapters** (`references/adapters.md`): explicitly registered local
  executables with a machine-local registry at `~/.config/llm-wiki/adapters.json`.
  Separate from `ingest-collection --adapter`.
