---
title: "GitHub Docs: permanent links to files, recovering commits after a force push, and garbage collection"
source: "https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files"
type: articles
ingested: 2026-12-22
tags: [permalink, force-push, garbage-collection, github]
summary: "GitHub documentation on commit-pinned file URLs with line anchors, what happens to a commit after a force push, and GitHub's engineering account of when unreachable objects are pruned. Permalinks survive rewrites by hosting policy, not by guarantee."
credibility: medium-high
fetched: 2026-12-22
---

# GitHub: permalinks and unreachable commits

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Pages:
https://docs.github.com/en/repositories/working-with-files/using-files/getting-permanent-links-to-files,
https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-a-permanent-link-to-a-code-snippet,
https://docs.github.com/en/pull-requests/how-tos/commit-changes/troubleshooting-commits,
https://github.blog/engineering/architecture-optimization/scaling-gits-garbage-collection/
(Taylor Blau, 2022-09-13).

- A branch URL (`…/blob/main/README.md`) shows the branch head, so its
  content changes. Pressing `y` rewrites it to the commit-pinned form
  `…/blob/<commit SHA>/README.md`, "the exact version of the file in that
  commit."
- Line anchors: "Append `#L` with the line number or numbers at the end of
  the URL", e.g. `#L10-L20`. For Markdown files add `?plain=1`.
- After a force push: "you may be able to recover it on GitHub, including in a
  private repository" by opening `https://github.com/OWNER/REPO/tree/BEFORE_SHA`
  and creating a branch there. This "only works if the previous commit still
  opens on GitHub."
- Garbage collection: "Normally, we don't remove any unreachable data from
  repositories." When pruning happens it is date-gated: "only unreachable
  objects which haven't been written since <date> are removed."

Not verified: whether an unreachable commit can still be fetched by SHA over
the git protocol.
