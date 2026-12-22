---
title: "Detecting Outdated Code Element References in Software Repository Documentation (Tan, Wagner, Treude)"
source: "https://doi.org/10.1007/s10664-023-10397-6"
type: papers
ingested: 2026-12-22
tags: [documentation-drift, outdated-references, empirical-study, docer]
summary: "Empirical Software Engineering study of thousands of GitHub projects: 28.9 % of the most popular projects currently contain at least one documentation reference to a code element that no longer exists, 82.3 % did at some point, and such references stay outdated for years. Its detector is a cheap count-dropped-to-zero check."
credibility: high
fetched: 2026-12-22
---

# Detecting Outdated Code Element References in Software Repository Documentation

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Wen Siang Tan, Markus Wagner (University of Adelaide), Christoph Treude
(University of Melbourne). Empirical Software Engineering 29 (2024). Read via
https://ar5iv.labs.arxiv.org/html/2212.01479. Data collected 2022-06-20.

- Tool: DOCER extracts code-element references (identifiers, backticked names,
  file paths) from READMEs and wiki pages with regular expressions. A
  reference is flagged when its count in the source tree drops from at least
  one to zero.
- Corpora: the 1,000 most-starred GitHub projects (991 analysed) and 2,279
  Google projects (2,277 analysed); full-history analysis on 800 and 1,907.
- Currently outdated: 28.9 % of top-1000 projects (265/918) and 5.4 % of
  Google projects (101/1,879) contain at least one outdated reference.
- Ever outdated: 82.3 % (658/800) and 29.7 % (567/1,907).
- Persistence: currently outdated references have been outdated for 4.7 years
  (top-1000) and 4.2 years (Google) on average. "These references were
  typically outdated for years before they were noticed and fixed by project
  maintainers."
- How they were fixed (top-1000): 47.6 % by a source change, 39.1 % by
  updating the documentation, 13.3 % by deleting the text.
- Causes observed: renames and deletions.
- False positives: generic words, changelogs that mention removed code on
  purpose, removed names still relevant to users of older versions, mass
  delete-then-restore of files. No precision figure is reported; of 19
  instances reported to 15 projects, 5 were fixed and 4 projects called them
  false positives.

"Outdated documentation is a pervasive problem in software development".
