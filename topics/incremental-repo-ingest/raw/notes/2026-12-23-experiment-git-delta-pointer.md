---
title: "Experiment: delta pointers instead of delta tables (git 2.43.0)"
source: "session"
type: notes
ingested: 2026-12-23
tags: [experiment, delta-pointer, git-diff, llm-wiki]
summary: "Re-run of the git-delta-manifest tests after the script stopped storing path tables and commit lists. Each run now writes a pointer of about 1 kB with the new commit and the git command that recomputes the delta. Supersedes the output format described in the 2026-12-22 experiment."
credibility: high
supersedes: raw/notes/2026-12-22-experiment-git-delta-manifest.md
---

# Experiment: delta pointers instead of delta tables

Run on 2026-12-23 in the same scratch repository as the 2026-12-22
experiment, whose findings about git itself still hold. Only the script output
format changed. Reason, raised by the user: the diff can be recomputed from the
two commits, so storing it is redundant; and the base commit is the `revision`
of the previous pointer, so a `base_revision` field is redundant too.

## Results

- Pointer size for a 3-commit delta: 1,038 bytes, measured while the
  `base_revision` line was still present. The size does not depend on the
  number of changed paths.
- The commands embedded in the pointers, run in the blobless mirror, listed
  the 5 baseline paths, the 6 changed paths (with `R100` for the exact rename)
  and the 3 commit subjects. The mirror still held 0 blobs.
- No upstream change: no output, no file. A commit that changes nothing under
  the selected pathspec also writes nothing.
- Amended history: delta, with a note that the base is not an ancestor.
- Missing base: new baseline with a `rebaseline` note.
- `--depth 1` checkout lacking the base: the base was fetched by SHA from the
  `file://` remote and a delta was written.
- `BASELINE=1`: forced baseline.
- Unresolvable ref: exit 1, no file left behind.
- A table manifest written by the previous version was accepted as the base of
  a pointer, so existing chains can continue.
- `check-citations.sh`, unchanged, gave the same classification as before.
- `llm-wiki lint` 1.0.0 on a copy of this wiki with three pointers added: 0
  critical, 0 warnings, 0 suggestions.

## Path filters

Pathspecs limit the ingest to directories, files or exclusions
(`lib/ a.py ':!docs/'`). The script stores them in `pathspec:` and reuses them.

- Baseline with that filter: 2 paths. Later run with no filter given: the
  stored one was reused and the delta listed only `a.py`, `lib/helpers.py` and
  `lib/util.py` out of 6 changed paths.
- Commits touching only other paths: nothing written.
- A different filter at the same commit: new baseline, noted "pathspec
  changed". A delta would miss unchanged files of a newly added directory.
- `.` cleared the filter and wrote a whole-repository baseline.
- URL mode with a remembered filter: delta written, 0 blobs in the mirror.

## Not tested

- The compile step driven by a pointer.
- A hosted forge.

`commands/compile.md` of llm-wiki 1.0.0 does not list git among its
`allowed-tools`, so the commands in a pointer may need a permission approval.
