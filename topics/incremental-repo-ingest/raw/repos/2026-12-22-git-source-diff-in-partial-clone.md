---
title: "git source: which diffs fetch blobs in a partial clone (t4067, diff.c, diffcore-rename.c, tree-diff.c) and the partial-clone design doc"
source: "https://github.com/git/git/blob/master/t/t4067-diff-partial-clone.sh"
type: repos
ingested: 2026-12-22
tags: [partial-clone, promisor-remote, git-diff-tree, rename-detection, merkle-tree]
summary: "Git's own tests and source state exactly which diff modes download file contents in a partial clone: raw, name-only and name-status with no or exact-only rename detection fetch nothing; patch, stat, pickaxe, break-rewrites and inexact renames fetch only changed blobs in one batch. Also the partial-clone design document."
credibility: high
fetched: 2026-12-22
---

# git source: which diffs fetch blobs in a partial clone

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Read on git `master` on 2026-12-22: `t/t4067-diff-partial-clone.sh`, `diff.c`
(`diffcore_std`), `diffcore-rename.c`, `tree-diff.c`, and
https://git-scm.com/docs/partial-clone. The agent ran no empirical test; the
session's own experiment (see the experiment note) agrees with these claims.

## diff.c

`diffcore_std()` defines `output_formats_to_prefetch = DIFF_FORMAT_DIFFSTAT
| DIFF_FORMAT_NUMSTAT | DIFF_FORMAT_PATCH | DIFF_FORMAT_SHORTSTAT |
DIFF_FORMAT_DIRSTAT`. Blobs of the queued diff pairs are prefetched only when
the repository has a promisor remote and one of those formats, or a pickaxe
option, is requested. `--raw`, `--name-only` and `--name-status` are not
in the mask (for `--name-status` this is inferred from the mask; no test
names it).

Source comment: "Check if the user requested a blob-data-requiring diff output
and/or break-rewrite detection (which requires blob data). If yes, prefetch the
diff pairs."

## t4067 test names

- "diff does not fetch anything if inexact rename detection is not needed":
  `git diff --raw -M HEAD^ HEAD` on a pure rename causes no network activity.
- "diff with rename detection batches blobs": when the renamed file was also
  edited, `--raw -M` fetches the candidates in exactly one negotiation.
- "diff skips same-OID blobs": a patch diff requests only the old and new blob
  of the changed file.
- "diff --break-rewrites fetches only if necessary, and batches blobs if it
  does".
- "diff batches blobs" / "git show batches blobs".

## diffcore-rename.c and tree-diff.c

- `find_exact_renames()` runs first and matches by object ID through a
  hashmap; `inexact_prefetch()` skips destinations that already found an
  exact match.
- In tree-diff, entries with equal OID and mode on both sides are skipped and
  never descended into: an unchanged subtree costs one hash comparison. Tree
  diff cost scales with the number of changed directories, not repository
  size.

## Partial clone design document

- Lets git "function without having a complete copy of the repository". The
  remote becomes a promisor remote (`extensions.partialClone`,
  `remote.<name>.promisor`, `remote.<name>.partialCloneFilter`); the filter
  persists, so later plain `git fetch` keeps omitting the same objects.
- Filters: `blob:none`, `blob:limit=<n>`, `tree:<depth>`,
  `object:type=…`.
- Missing objects are faulted in on demand. "Dynamic object fetching tends to
  be slow as objects are fetched one at a time"; batch-aware commands avoid
  that.
- "Use of partial clone requires that the user be online" whenever a missing
  object is needed.
