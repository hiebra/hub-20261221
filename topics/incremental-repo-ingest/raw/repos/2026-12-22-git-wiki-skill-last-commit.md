---
title: "git-wiki skill (yysun/awesome-agent-world): last_commit checkpoint plus git diff --name-status"
source: "https://github.com/yysun/awesome-agent-world/blob/main/skills/git-wiki/SKILL.md"
type: repos
ingested: 2026-12-22
tags: [llm-wiki, checkpoint, git-diff, source-paths, stale-pages]
summary: "An agent skill that maintains a codebase wiki incrementally from a stored last_commit SHA and git diff --name-status -M, maps pages to files through source_paths frontmatter, marks pages stale instead of deleting them, and advances the checkpoint only after the whole diff is processed. A related gist adds per-repository state."
credibility: medium
fetched: 2026-12-22
---

# git-wiki skill: `last_commit` plus `git diff --name-status`

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Author: yysun. No date on the file; a secondary article about it is dated
2026-04-12 (https://softwareherald.com/llm-wiki-building-a-git-backed-incremental-codebase-knowledge-system/).
Primary specification of a working skill; no evaluation data.

- Update unit: `git diff --name-status -M <last_commit> HEAD`, wiki roots
  excluded. Current commit from `git rev-parse HEAD`.
- Bootstrap with no checkpoint: candidate set from `git ls-files` at HEAD.
- State: a single `last_commit` field in the frontmatter of the wiki root
  `index.md`, plus `updated_at`. "`last_commit` is the full git commit
  SHA at the time of the most recent full-repository ingest for the selected
  wiki root."
- Page-to-source mapping: each page carries `source_paths: []`. Pages whose
  `source_paths` changed since `last_commit` are updated or marked stale.
- Deletions: "Do not delete stale pages automatically — mark them and note the
  drift so the user can decide."
- Checkpoint rule: `last_commit` advances only when the complete changed-file
  set has been processed; a partial ingest leaves it unchanged.
- "If git metadata is unavailable, do not fall back to filesystem scanning."

## Related: an "llm-wiki" maintainer spec with REFRESH

https://gist.github.com/MihirModi1421/94b5c2299bf743c346590e322d709046
(last active 2026-07-12; a prompt spec with no results and one internal
inconsistency about no-git repositories).

- State in `wiki/repos.json` per repository: `init_sha`, `last_sha`,
  `structure_fingerprint`. Provenance is "per repo, never one global SHA."
- Unit: `git -C <path> diff --name-status <last_sha>..HEAD`.
- Log line records the range:
  `## [2026-06-23] refresh | repo-a | 4 files changed | sha ab12cd3 -> ef45gh6`.
- "The incremental `git diff` path is the common case. Full rebuild is the
  fallback, not the default." and "When code and an existing wiki claim
  disagree, the code wins".

Neither tool stores the diff as a source: both use it only to select files to
re-read at HEAD.
