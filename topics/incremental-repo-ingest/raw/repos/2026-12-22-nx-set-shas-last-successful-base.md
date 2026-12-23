---
title: "nrwl/nx-set-shas and the Nx affected base-commit guide"
source: "https://github.com/nrwl/nx-set-shas"
type: repos
ingested: 2026-12-22
tags: [checkpoint, ci-affected, fallback-ladder, shallow-clone]
summary: "Nx computes 'affected' projects from the commit of the last successful CI run, not from the previous commit, validates that commit before use, and documents an explicit fallback ladder ending in a diff against the empty tree."
credibility: medium
fetched: 2026-12-22
---

# nrwl/nx-set-shas and the Nx affected base-commit guide

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Also read: https://raw.githubusercontent.com/nrwl/nx-set-shas/main/nx-set-shas.ts,
https://nx.dev/docs/kb/affected-base-commit. Author: Nrwl / Nx.

- BASE is the commit of the last **successful** run on the main branch, so
  failed runs accumulate their changes into the next one: "The commits
  therefore can't just be HEAD and HEAD~1."
- The cursor lives outside git, in the CI provider's run history.
- Candidate SHAs are validated by a `commitExists` function
  (`git cat-file -e <sha>`) and must still be on the branch; a rebase is an
  expected case: "…connected to a commit which no longer exists on that branch
  (e.g. if that branch was rebased)".
- Fallback ladder when the cursor is invalid: warn, then `fallback-sha` if
  given, else `<remote>/<main>~1`, else the empty-tree hash from
  `git hash-object -t tree /dev/null`, which is a full re-scan.
- Degraded mode is surfaced through the output `noPreviousBuild=true`;
  `error-on-no-successful-workflow: true` turns it into a hard failure.
- Requires `fetch-depth: 0` and recommends `filter: tree:0`: "Without the
  full Git history, there is no base commit to compare against."
- For providers with no run history the guide falls back to `HEAD~1` or to
  tagging the successful commit.

Not line-verified: the fetch summary reported that `commitExists` does not
check the `cat-file` exit status.
