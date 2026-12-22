---
title: "Experiment: delta manifests from a blobless clone (git 2.43.0)"
source: "session"
type: notes
ingested: 2026-12-22
tags: [experiment, git-diff-tree, partial-clone, delta-manifest, llm-wiki]
summary: "Hands-on verification, in a scratch repository, of which git commands compute a commit-to-commit delta without downloading file contents, how the delta behaves under renames and rewritten history, and whether llm-wiki lint accepts a delta manifest. Primary data produced in this session."
credibility: high
---

# Experiment: delta manifests from a blobless clone (git 2.43.0)

Run on 2026-12-22 in a throwaway repository (git 2.43.0, Linux). Not run
against a hosted forge: the "remote" was a `file://` repository with
`uploadpack.allowFilter=true`.

## Setup

Upstream repository with five files (`a.py`, `b.py`, `lib/util.py`,
`docs/x.md`, `big.bin` of 300 kB) and four commits:

- C1 initial
- C2 modify `a.py`
- C3 rename `b.py` → `c.py` unchanged; rename `lib/util.py` → `lib/helpers.py`
  and append one line
- C4 delete `docs/x.md`, add `new.py`

Consumer: `git clone --bare --filter=blob:none file://…/upstream mirror.git`.
Object counts were read with `git cat-file --batch-all-objects --batch-check`.

## Results

| Operation in the blobless mirror | Blobs present afterwards |
|---|---|
| fresh clone (4 commits, 7 trees) | 0 |
| `git ls-tree -r --full-tree --format='%(objectname) %(path)' C1` | 0 |
| `git diff-tree -r --no-commit-id --no-abbrev C1 C4` | 0 |
| `git diff-tree -r -M100% --no-commit-id --no-abbrev C1 C4` | 0 |
| `git diff-tree -r -M --no-commit-id --no-abbrev C1 C4` (default 50 %) | 4 |
| `git diff --shortstat C1 C4` | 7 |
| `git show C4:new.py` | exactly that one blob added |

- Disk: upstream `.git` 596 kB, blobless mirror 140 kB.
- `git ls-remote file://…/upstream HEAD` returned the tip SHA with no clone.
- `big.bin`, never modified, was not fetched by any diff.
- Raw `diff-tree` output carries status plus both blob SHAs per path, e.g.
  `:100644 100644 926848f… a3a461d… M	a.py`.
- `-M100%` reported `b.py → c.py` as `R100` from SHAs alone and reported the
  edited rename as `D lib/util.py` + `A lib/helpers.py`. Default `-M` reported
  it as `R098` and had to download the four candidate blobs to do so.
- `git ls-tree` rejects exclude pathspecs (`:!lib/`: "pathspec magic not
  supported by this command"). `git diff-tree` against the empty tree
  (`git hash-object -t tree /dev/null`) gives the same full listing and accepts
  them.

## Rewritten history

- After `git commit --amend` on C4 plus a new commit C5, with the stored base
  still C4: `git merge-base --is-ancestor C4 C5` → exit 1;
  `git diff-tree C4 C5` still worked and returned the exact net change
  (`M new.py`, `A z.py`), because the mirror still held C4.
- A stored base that does not exist at all (`deadbeef…`):
  `git cat-file -e <base>^{commit}` fails; the only option is a new baseline.
- In the partial-clone mirror, the old tip C4 was still present after
  `git reflog expire --expire=now --all` and `git gc --prune=now`. The reason
  was not investigated.

## Prototype script

`output/projects/git-delta-manifest/code/git-delta-manifest.sh` (about 130
lines of bash) was run end to end:

1. First run at C1 wrote a baseline manifest (`manifest_kind: baseline`,
   `seq: 1`, `| Path | Blob SHA |` rows).
2. Second run with no upstream change wrote nothing and exited 0.
3. Third run at C4 wrote a delta manifest (`manifest_kind: delta`, `seq: 2`,
   `base_revision`, `supersedes`, a commit list and six changed-path rows).
4. Fourth run after the amend wrote a delta with a
   `history-rewritten` note.
5. A run against a missing base wrote a new baseline with a `rebaseline` note.
6. A run with an unresolvable ref exited 1 and left no file.
7. Local-checkout mode (repository path instead of URL) needed no mirror.
8. After three runs the mirror still held 0 blobs.
9. `git rev-parse <revision>:a.py` in the mirror equalled the blob SHA recorded
   in the manifest row for `a.py`.

## Lint

A copy of this topic wiki with the three generated manifests in `raw/repos/`
was checked with `llm-wiki lint` (engine 1.0.0). The only finding was the
missing master `_index.md` of the skeleton; nothing was reported about the
manifests or their extra frontmatter keys.

## Not tested

- A hosted forge (GitHub, GitLab): partial-clone support, fetching an
  unreachable commit by SHA, rate limits.
- Repositories with submodules, LFS pointers, or SHA-256 object format.
- Paths containing `|` or backticks, which would break the Markdown table.
- The compile step itself on a real code repository.

## Addendum: citation checker and shallow checkouts

- `output/projects/git-delta-manifest/code/check-citations.sh` was run against
  a test article citing four paths at C1 plus one citation of a non-existent
  commit, with the mirror at the rewritten tip. Output: `big.bin` current,
  `a.py` stale, `b.py` and `lib/util.py` gone, the bogus commit lost; exit
  status 1. Against C1 itself all four were current. The mirror still held 0
  blobs afterwards.
- Local-checkout mode on a `git clone --depth 1` whose base commit was absent:
  the script fetched the base by SHA from the `file://` remote and wrote a
  correct delta, flagged `ancestry-unknown`, because `merge-base --is-ancestor`
  cannot answer across a shallow boundary. Whether a hosted forge serves an
  arbitrary commit by SHA was not tested.
- Session clones made by this cloud environment were not shallow
  (`git rev-parse --is-shallow-repository` → `false` on the hub checkout).
