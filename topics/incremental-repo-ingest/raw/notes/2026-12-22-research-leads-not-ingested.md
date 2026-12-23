---
title: "Research leads reviewed but not ingested as sources (2026-12-22)"
source: "session"
type: notes
ingested: 2026-12-22
tags: [research-leads, prior-art, incremental-update]
summary: "Short notes from the research agents on systems and papers that were looked at during the 2026-12-22 research round but not ingested as full sources, with their URLs and the reason. Low-confidence pointers for follow-up, not evidence."
credibility: low
---

# Research leads reviewed but not ingested as sources

One-line findings as reported by the research agents, read through a
summarising fetch. Treat as pointers, not as verified claims.

## Incremental documentation and wiki tools

- **Google Code Wiki** — https://developers.googleblog.com/en/introducing-code-wiki-accelerating-your-code-understanding/
  (2025-11-13): "Code Wiki scans the full codebase and regenerates the
  documentation after each change." No incremental mechanism disclosed.
- **deepwiki-open (AsyncFuncAI)** — per secondary write-ups only: one JSON
  cache per repository and language; "Refresh Wiki" regenerates everything.
- **atomicstrata/llm-wiki-compiler** — https://github.com/atomicstrata/llm-wiki-compiler
  (v1.7.0): change detection by content hash, no git; `.llmwiki/state.json`
  holds source hashes and which sources contributed to which pages; "Changed
  sources withdraw what they no longer support."; pages can be fresh, stale,
  orphaned or unverified. Unknown author; README only.
- **Qoder / Lingma Repo Wiki** — https://help.aliyun.com/en/lingma/qoder-cn/user-guide/repo-wiki:
  wiki stored in the repository; Update will "regenerate only the affected
  parts"; needs git; limits of 10,000 files and under 10,000 changed lines per
  update.
- **Continue.dev** — https://github.com/continuedev/continue/blob/main/core/indexing/README.md:
  content-hash `cacheKey`, branch tags, compute / addTag / delete / removeTag
  plan. Its `@Codebase` feature is marked deprecated.
- **CocoIndex** — https://raw.githubusercontent.com/cocoindex-io/cocoindex/HEAD/README.md:
  memoised per-file functions "cached by hash(input) + hash(code)", so a
  changed transform also invalidates results. Promotional; thin on mechanism.
- **rustc dev guide, incremental compilation** — https://rustc-dev-guide.rust-lang.org/queries/incremental-compilation.html:
  red-green algorithm with early cutoff: a recomputed result whose hash is
  unchanged does not invalidate its dependents.
- **Swimm Auto-sync** — https://swimm.io/blog/how-does-swimm-s-auto-sync-feature-work/
  (2021-12-30, vendor blog): re-verifies doc-to-code anchors on each commit;
  moved-but-unchanged code is re-anchored silently, vanished code needs a
  human; requires full git history.
- **LangChain OpenWiki** — https://docs.langchain.com/oss/openwiki/automate-updates.md:
  scheduled `openwiki code --update`; state in `.last-update.json`,
  `.page-manifest.json`, `.claims/`.

## Diff comprehension and wiki quality

- **Diff-XYZ** (JetBrains Research, arXiv 2510.12487): frontier models apply
  small single-file unified diffs with 0.86–0.95 exact match; small local
  models are far weaker.
- **aider, "Unified diffs make GPT-4 Turbo 3X less lazy"** —
  https://aider.chat/docs/unified-diffs.html: line numbers and minimal hunks
  are fragile for LLMs; whole-function edits and flexible patching are more
  robust. Tied to a 2023 model generation.
- **CodeWiki** (arXiv 2510.24428): rubric scores of 68.79 % for CodeWiki and
  64.06 % for DeepWiki against official docs, with full regeneration.
- **DeepWiki field reports** (Hacker News thread; OpenWrt forum, 2026-04-26):
  maintainers report confident factual errors and pages that are not
  regenerated when the repository changes. Anecdotal.
- **Radmanesh et al.** (arXiv 2409.10781): code changes that leave comments
  inconsistent are about 1.52 times more likely to introduce a bug within 7
  days.

## Platform cursors

- **GitHub push webhook**: `before`, `after` and an explicit `forced` flag;
  `commits` capped at 2048 entries.
- **GitLab `CI_COMMIT_BEFORE_SHA`**: all zeros for merge request pipelines,
  scheduled pipelines and the first commit on a branch.
