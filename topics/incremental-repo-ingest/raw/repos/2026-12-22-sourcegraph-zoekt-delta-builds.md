---
title: "sourcegraph/zoekt gitindex: delta builds and fallback to a normal build"
source: "https://raw.githubusercontent.com/sourcegraph/zoekt/main/gitindex/index.go"
type: repos
ingested: 2026-12-22
tags: [checkpoint, delta-build, code-search-index, fallback-ladder]
summary: "Zoekt, the code-search indexer behind Sourcegraph, stores the indexed commit per branch in its own index metadata, diffs the old and new trees to index only changed files, and falls back to a full build on any delta error, configuration change or accumulation of delta shards."
credibility: medium
fetched: 2026-12-22
---

# sourcegraph/zoekt gitindex: delta builds

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

API docs: https://pkg.go.dev/github.com/sourcegraph/zoekt/gitindex. The
strings below were extracted by the fetch summariser, not read line by line.

- The indexed commit per branch is stored inside the index shard metadata.
  Nothing is stored in the git repository and no tags are used.
- With `-delta` (`BuildOptions.IsDelta`), `prepareDeltaBuild` reads the
  previously indexed commits, resolves previous and current commit to trees
  and diffs the two trees. Only changed files are indexed; removed or changed
  paths are tombstoned in older shards.
- There is no ancestry check. Because it diffs trees, rewritten history needs
  no special handling while the old commit object is present.
- The delta path is an optimisation that may fail for any reason: "delta
  build failed, falling back to normal build". Triggers include: no existing
  shards; the stored commit cannot be resolved; the branch set changed
  ("branch set must be the same for delta shards"); index options changed;
  submodules or an ignore-file change; too many accumulated delta shards
  (`DeltaShardNumberFallbackThreshold`).
- A separate `Incremental` option skips all work when the shard is already
  up to date with the repository refs.
