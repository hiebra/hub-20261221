---
title: "Securely indexing large codebases (Cursor engineering blog)"
source: "https://cursor.com/blog/secure-codebase-indexing"
type: articles
ingested: 2026-12-22
tags: [merkle-tree, content-hash, incremental-indexing, cursor]
summary: "Cursor syncs its codebase index with a Merkle tree of file hashes: only branches whose hashes differ are walked, deletions and additions fall out of the comparison, and embeddings are cached by chunk content. The hash-based alternative to commit diffs, with production numbers."
credibility: medium
fetched: 2026-12-22
---

# Securely indexing large codebases (Cursor)

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Author: Jeremy Stribling, Cursor. 2026-01-27. First-party vendor blog.

- Update unit: the file, by SHA-256, organised as a Merkle tree in which each
  folder hash derives from its children. An edit changes the file hash and its
  ancestors up to the root.
- Sync: client and server trees are compared; "Entries whose hashes differ get
  synced. Entries that match are skipped."
- Entries missing on the client are deleted from the server; entries missing
  on the server are added. There is no rename concept: a rename is a delete
  plus an add, made cheap by the content-keyed cache.
- Second cache level: "Cursor caches embeddings by chunk content", so only
  chunks that really changed are recomputed. "Creating embeddings is the
  expensive step".
- Numbers: a 50,000-file workspace is about 3.2 MB of names and hashes; clones
  of the same codebase in an organisation are 92 % similar on average; time to
  first query fell from 7.87 s to 525 ms at the median.

State is the tree of hashes, not the content. No version control is needed, so
uncommitted state is covered too.

Related (not ingested separately): Continue.dev's
`core/indexing/README.md` uses a content-hash `cacheKey` with branch tags
and a compute / addTag / delete / removeTag plan.
