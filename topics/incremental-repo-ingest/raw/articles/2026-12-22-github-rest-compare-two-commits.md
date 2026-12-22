---
title: "GitHub REST API: Compare two commits (limits) and GitLab repository compare"
source: "https://docs.github.com/en/rest/commits/commits?apiVersion=2022-11-28#compare-two-commits"
type: articles
ingested: 2026-12-22
tags: [github-api, compare-api, truncation, gitlab]
summary: "The forge compare endpoints return changed files with blob SHAs and need no clone, but GitHub caps the file list at 300 for the whole comparison and 250 commits without paging, binary files carry no patch, and GitLab comparisons can time out or default to merge-base semantics."
credibility: medium-high
fetched: 2026-12-22
---

# GitHub REST "Compare two commits" and GitLab compare

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Also read:
https://github.blog/changelog/2021-03-22-compare-rest-api-now-supports-pagination/,
https://docs.gitlab.com/api/repositories/. Found by two research agents.

## GitHub

- `GET /repos/{owner}/{repo}/compare/{basehead}` with `BASE...HEAD`.
- Response: `status` (`ahead`, `behind`, `diverged`, `identical`),
  `ahead_by`, `behind_by`, `total_commits`, `merge_base_commit`,
  `commits[]`, and `files[]` with `sha` (blob SHA), `filename`,
  `status` (`added`, `removed`, `modified`, `renamed`, `copied`,
  `changed`, `unchanged`), `patch`, and `previous_filename` for renames.
- Limits: "the returned list is limited to 250 commits" without paging; the
  file list appears only on the first page and "includes up to 300 changed
  files for the entire comparison". "Diffs with binary data will have no patch
  property." Diff and patch media types do not paginate and large ones may
  time out with a 5xx status.
- "Get a commit" paginates files up to 3000, which gives a per-commit
  workaround.

## GitLab

- `GET /projects/:id/repository/compare?from=&to=`; `straight` defaults to
  `false` (merge-base `from...to`), `true` is a direct comparison.
- `compare_timeout`: "If true, the comparison exceeded size limits or timed
  out."

Not stated explicitly by GitHub: that `files` are computed from the merge
base (implied by `BASE...HEAD`).
