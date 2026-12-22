---
title: "git-merge-base(1), git-gc(1), git-update-ref(1), git-cat-file(1): validating and protecting a stored commit"
source: "https://git-scm.com/docs/git-gc"
type: articles
ingested: 2026-12-22
tags: [git-merge-base, git-gc, git-update-ref, checkpoint, history-rewrite]
summary: "Official git manual pages that define how to test whether a stored commit still exists and is still an ancestor of the tip, when unreachable commits are pruned, and how a custom ref keeps a commit alive. Includes a research agent's local exit-code check on git 2.43.0."
credibility: high
fetched: 2026-12-22
---

# Validating and protecting a stored commit

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Pages: https://git-scm.com/docs/git-merge-base, https://git-scm.com/docs/git-gc,
https://git-scm.com/docs/git-update-ref, https://git-scm.com/docs/git-cat-file.
Author: the Git project.

## Ancestry check

- `git merge-base --is-ancestor <A> <B>`: "exit with status 0 if true, or
  with status 1 if not. Errors are signaled by a non-zero status that is not
  1." Three outcomes, so a tool must not treat every non-zero as "rewritten".
- `--fork-point` uses the reflog; "older reflog entries in your repository
  may be expired by git gc", so it is best-effort.

## Garbage collection

- `--prune=<date>` defaults to 2 weeks ago (`gc.pruneExpire`). Reflog
  entries expire after 90 days, or 30 days when unreachable from the current
  tip (`gc.reflogExpireUnreachable`), which is the amend/rebase case.
- gc "will keep not only objects referenced by your current set of branches
  and tags, but also … anything else in the refs/* namespace."
- "a note (of the kind created by git notes) attached to an object does not
  contribute in keeping the object alive."

## update-ref and cat-file

- `git update-ref <ref> <new-oid> [<old-oid>]` writes a ref without a
  checkout; with `<old-oid>` it is a compare-and-swap ("after verifying that
  the current value of the <ref> matches <old-oid>"); 40 zeros assert the ref
  does not exist yet. `--create-reflog` keeps a history of past values.
- `git cat-file -e <object>` exits zero if the object exists and is valid.

## Local check by the research agent (git 2.43.0, scratch repository)

| Situation | Command | Exit |
|---|---|---|
| Old SHA exists, no longer an ancestor (after `commit --amend`) | `git cat-file -e <old>^{commit}` | 0 |
| | `git merge-base --is-ancestor <old> <new>` | 1 |
| | `git diff --name-status <old> <new>` | 0 |
| After `reflog expire` + `gc --prune=now`, custom ref `refs/wiki/ingested/main` on it | `git cat-file -e <old>^{commit}` | 0 |
| Same gc, custom ref deleted | `git cat-file -e <old>^{commit}` | 128 |
| | `git merge-base --is-ancestor <old> <new>` | 128 |
| | `git diff <old> <new>` | 128 ("bad object") |

The estimate that an unreferenced rewritten commit survives roughly 30 days of
reflog plus the 2-week prune grace is the agent's inference from the defaults.
