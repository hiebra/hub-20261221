---
title: "LLM Wiki idea file (Andrej Karpathy gist)"
source: "https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f"
type: articles
ingested: 2026-12-22
tags: [llm-wiki, immutable-sources, append-only-log, karpathy]
summary: "The origin of the LLM wiki pattern: immutable raw sources, an LLM-owned wiki kept current by incremental ingest, a schema file, an index and an append-only log. It assumes sources are only ever added and says nothing about sources that change, diffs, deletions or citation by reference."
credibility: high
fetched: 2026-12-22
---

# LLM Wiki idea file (Andrej Karpathy)

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Created 2026-04-04. Found independently by two research agents. An idea file,
not an implementation.

- Three layers: raw sources ("These are immutable — the LLM reads from them
  but never modifies them."), the wiki (LLM-owned markdown that it
  "incrementally builds and maintains"), and the schema (CLAUDE.md or
  AGENTS.md defining conventions and workflows).
- Operations: ingest ("A single source might touch 10-15 wiki pages."), query
  with citations, lint (contradictions, stale claims superseded by newer
  sources, orphans, missing cross-references).
- State: `index.md`, a catalogue updated on every ingest, and `log.md`, an
  append-only record with entries like `## [2026-04-02] ingest | Article Title`.
- "The knowledge is compiled once and then _kept current_, not re-derived on
  every query."
- Propagation is left to the LLM, guided by the index. There is no dependency
  graph. Staleness is handled by periodic lint, not at ingest time.
- "The wiki is just a git repo of markdown files."

Not covered: mutable sources, diffs, deletions, renames, citation formats,
large sources, reference versus copy.
