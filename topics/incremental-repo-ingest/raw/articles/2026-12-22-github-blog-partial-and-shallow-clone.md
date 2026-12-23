---
title: "Get up to speed with partial clone and shallow clone (GitHub Blog, Derrick Stolee)"
source: "https://github.blog/open-source/git/get-up-to-speed-with-partial-clone-and-shallow-clone/"
type: articles
ingested: 2026-12-22
tags: [partial-clone, blobless-clone, treeless-clone, shallow-clone]
summary: "GitHub engineering post comparing blobless, treeless and shallow clones. Blobless clones keep every commit and tree and fetch file contents on demand, so history and path queries stay fast; shallow clones truncate history and are recommended only for throwaway builds."
credibility: medium-high
fetched: 2026-12-22
---

# Get up to speed with partial clone and shallow clone

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Author: Derrick Stolee (GitHub, git contributor). Published 2020-12-21,
updated 2021-04-28. Found independently by two research agents.

- **Blobless**: `git clone --filter=blob:none <url>`. "These clones download
  all reachable commits and trees while fetching blobs on-demand."
  `git merge-base`, `git log` and `git log -- <path>` run at full-clone
  speed because they need only commits and trees. Blobs arrive on
  `git checkout`, content diffs, `git blame`. Fetched blobs are kept.
- **Treeless**: `git clone --filter=tree:0 <url>`. Commits only. Any
  path-based history query makes the client download root trees for almost
  every commit. "We strongly recommend that developers do not use treeless
  clones for their daily work."
- **Shallow**: `git clone --depth=1 <url>`. History is truncated, so
  `merge-base` and `log` return different answers than in a full clone.
  "a git fetch operation in a shallow clone might end up downloading an
  almost-full commit history!" and "we do not recommend shallow clones except
  for builds that delete the repository immediately afterwards."
- Recommendation: full clone for normal repositories, blobless for large
  ones, treeless or shallow only for throwaway CI. "Always use a full fetch
  instead of a shallow fetch".

The post does not cover `--deepen` or `--shallow-since`.
