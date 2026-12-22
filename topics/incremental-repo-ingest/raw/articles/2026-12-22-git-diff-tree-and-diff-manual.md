---
title: "git-diff-tree(1) and git-diff(1): raw format, status letters, rename detection, range notation"
source: "https://git-scm.com/docs/git-diff-tree"
type: articles
ingested: 2026-12-22
tags: [git-diff-tree, git-diff, rename-detection, raw-diff-format, git-ls-tree, git-ls-remote]
summary: "Official git manual pages for the plumbing that compares two trees. Defines the raw output line with both blob SHAs, the A/C/D/M/R/T status letters, -M thresholds and the rename limit, and the difference between two-endpoint and merge-base diffs. Includes notes on git-ls-tree and git-ls-remote."
credibility: high
fetched: 2026-12-22
---

# git-diff-tree(1) and git-diff(1)

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Also read: https://git-scm.com/docs/git-diff,
https://github.com/git/git/blob/master/Documentation/config/diff.adoc,
https://git-scm.com/docs/git-ls-tree, https://git-scm.com/docs/git-ls-remote.
Author: the Git project. Found independently by three research agents.

## diff-tree

- Purpose: "Compare the content and mode of blobs found via two tree objects".
  Accepts commits and uses their trees.
- `-r` recurses into sub-trees. `--raw` is the default output;
  `--name-only`, `--name-status`, `--numstat`, `--stat` are alternatives.
  `-z` gives NUL-terminated, unquoted paths. `--no-commit-id` suppresses the
  commit line.
- Raw line: `:100644 100644 abcd123 1234567 R86 file1 file3` = source mode,
  destination mode, source blob SHA, destination blob SHA, status with score,
  source path, destination path. Creation and deletion carry an all-zero SHA
  on the missing side.
- Status letters, also usable in `--diff-filter=[ACDMRTUXB]` (lowercase
  excludes): A added, C copied, D deleted, M modified, R renamed, T type
  change, U unmerged, X unknown. C and R carry a similarity score.

## Rename detection

- Git does not store renames; they are inferred when diffing.
- `-M[<n>]`: "To limit detection to exact renames, use -M100%. The default
  similarity index is 50%."
- "For N sources and destinations, this exhaustive check is O(N^2)."
  `-l<num>` caps it and defaults to `diff.renameLimit` (1000 in git's
  config docs). Above the limit the inexact pass is skipped.
- `-C` finds copies; `--find-copies-harder` is "a very expensive operation
  for large projects".
- `diff.renames` (default true) affects only porcelain (`git diff`,
  `git log`). Plumbing `diff-tree` does no rename detection unless `-M`
  is passed.

## Range notation

- `git diff A B` and `git diff A..B` are the same comparison of two
  arbitrary endpoints: "diff is about comparing two endpoints, not ranges".
  No ancestry between A and B is required.
- `git diff A...B` equals `git diff $(git merge-base A B) B`;
  `--merge-base` does the same. After a history rewrite this form shows only
  what the new side changed since the common ancestor and misses content the
  rewrite dropped.

## ls-tree and ls-remote

- `git ls-tree -r -z <commit>` emits `<mode> <type> <object>\t<path>`: a
  full path-to-blob-SHA listing from trees only. `--format` is supported.
  Comparing two such listings is valid but costs O(repository size), whereas
  diff-tree skips identical subtrees.
- `git ls-remote <url> <ref>` "Displays references available in a remote
  repository along with the associated object IDs"; one round trip tells
  whether the tip moved.
