---
title: "SWHID specification v1.1: core and qualified identifiers"
source: "https://www.swhid.org/specification/v1.1/5.Core_identifiers/"
type: articles
ingested: 2026-12-22
tags: [swhid, content-addressing, citation-format, blob-sha]
summary: "The Software Heritage persistent identifier specification. A content identifier equals the git blob SHA, and qualifiers add origin, commit anchor, path and line range. It separates the verifiable identity (the hash) from locators that may go stale."
credibility: medium-high
fetched: 2026-12-22
---

# SWHID specification v1.1

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Also read: https://www.swhid.org/specification/v1.1/6.Qualified_identifiers/.
Authors: SWHID contributors / Software Heritage, copyright 2022–2023.

- Core identifier: `swh:1:<tag>:<hex-hash>` with tags `cnt` (content),
  `dir`, `rev`, `rel`, `snp`.
- `cnt` is the `sha1_git` of `"blob" SP <len> NUL <bytes>`: the same
  value as a git blob ID, with no filename or metadata involved. `dir`,
  `rev` and `rel` likewise match git tree, commit and tag IDs. The spec
  calls the git compatibility "practical, but incidental".
- Qualifiers, appended with `;key=value`:
  - fragment (content only): `lines=9-15` (1-based, inclusive) or
    `bytes=154-315` (0-based, inclusive);
  - context: `origin=<URI>`, `visit=swh:1:snp:…`, `anchor=swh:1:rev:…`,
    `path=/abs/path`. `anchor` is "a node in the Merkle DAG relative to
    which a path to the object is specified."
- "Redundant information should be omitted." Origin is only a hint: "there is
  no guarantee of success, as an origin can change or disappear over time".
- Example:
  `swh:1:cnt:4d99d2d1…;origin=https://gitorious.org/ocamlp3l/ocamlp3l_cvs.git;anchor=swh:1:rev:2db18992…;path=/Examples/SimpleFarm/simplefarm.ml;lines=9-15`.

A `swh:1:cnt:` value can be computed locally with `git hash-object` or
`git rev-parse <commit>:<path>`. Line ranges are defined only relative to a
content object.

Not verified: that SWHID became ISO/IEC 18670 in 2025 (seen only in a search
summary).

## Background from Pro Git and gitrevisions(7)

https://git-scm.com/book/en/v2/Git-Internals-Git-Objects,
https://git-scm.com/docs/gitrevisions.

- Git is "a content-addressable filesystem". A blob holds file content only;
  its ID is SHA-1 over `blob <size>\0` plus the content. A tree maps names
  to objects. A commit records the top-level tree, parents and message.
- `<rev>:<path>`: "A suffix : followed by a path names the blob or tree at
  the given path in the tree-ish object". `<rev>^{<type>}` dereferences to
  that type.
