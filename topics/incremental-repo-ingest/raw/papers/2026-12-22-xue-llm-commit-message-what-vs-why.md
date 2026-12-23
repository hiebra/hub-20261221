---
title: "Automated Commit Message Generation with Large Language Models: An Empirical Study and Beyond (Xue et al., IEEE TSE) and CoRaCMG"
source: "https://doi.org/10.1109/TSE.2024.3478317"
type: papers
ingested: 2026-12-22
tags: [diff-comprehension, commit-message-generation, rationale-gap, tangled-diff]
summary: "Two studies of LLMs turning diffs into text. The TSE study finds models describe what changed better than why, even on curated single-file commits. CoRaCMG's failure analysis attributes a class of errors to the diff itself: tangled diffs pull focus to secondary changes and the rationale is simply not in the diff."
credibility: high
fetched: 2026-12-22
---

# LLMs reading diffs: what versus why

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

## Xue et al., IEEE Transactions on Software Engineering (accepted 2024-10-06)

Read via https://arxiv.org/html/2404.14824v2. Peer-reviewed.

- Benchmark MCMDEval+: 500 curated samples for each of 8 languages, required
  to contain both "what" and "why". **Only single-file commits were kept.**
- Human ratings on a 1–3 scale for GPT-3.5: Accuracy 2.71, Integrity-What
  2.59, Integrity-Why 2.20, Readability 2.83, Applicability 2.28. Other LLMs
  reached accuracy of 1.61 to 1.82.
- "All models perform relatively weaker in expressing 'Why' information in
  commit messages owing to the limited code context."
- Retrieval of similar examples improved results; too many examples added
  noise.
- Diff length and multi-file diffs are not analysed.

## CoRaCMG (Xiong et al., Wuhan University; arXiv 2509.18337, v3 2026-04-27)

Preprint with a manual failure analysis of 220 sampled cases (no per-category
counts).

- One retrieved diff–message pair raised GPT-4o BLEU from 9.12 to 17.24;
  average over five models: BLEU +59.2 %.
- Failure category "source context limitations": the failure comes from the
  diff, not from model reasoning.
  - Focus misalignment: a tangled diff pulls the model toward secondary
    changes.
  - Contextual deficiency: "the code diff alone objectively lacks the
    sufficient context required to generate an accurate commit message";
    "code diffs related to high-level business rule updates or deprecation
    plans often require external knowledge".
- Failure category "retrieval-induced interference": a look-alike example with
  a different purpose makes the model copy its intent or stale identifiers.

Neither study covers large multi-file diffs spanning many commits.
