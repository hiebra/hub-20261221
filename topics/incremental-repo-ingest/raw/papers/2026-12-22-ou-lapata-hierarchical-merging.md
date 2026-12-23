---
title: "Context-Aware Hierarchical Merging for Long Document Summarization (Ou and Lapata, ACL 2025 Findings) and GraphRAG 1.0 incremental update"
source: "https://arxiv.org/abs/2502.00977"
type: papers
ingested: 2026-12-22
tags: [recursive-summarisation, hallucination, re-grounding, incremental-update]
summary: "Recursive merging of LLM summaries amplifies hallucination; bringing the source back into each merge step reduces it. Microsoft's GraphRAG 1.0 notes add an incremental update command that still has to recompute parts of the index when new content shifts its structure."
credibility: medium-high
fetched: 2026-12-22
---

# Recursive summarisation and re-grounding

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

## Ou and Lapata (ACL 2025 Findings; submitted 2025-02-03)

Only the abstract was read.

- Hierarchical merging summarises chunks and then merges the summaries, for
  inputs beyond the context window. "the recursive merging process can amplify
  LLM hallucinations, increasing the risk of factual inaccuracies."
- Tested fix: bring the source back into the merge step by replacing
  intermediate summaries with relevant source passages, refining them with the
  source as evidence, or aligning them to the source with citations.
- On legal and narrative datasets with Llama 3.1 models these beat zero-shot
  and plain hierarchical merging; refinement worked best together with
  extractive selection of relevant input.

## Microsoft GraphRAG 1.0 (Microsoft Research blog, 2024-12-16)

https://www.microsoft.com/en-us/research/blog/moving-to-graphrag-1-0-streamlining-ergonomics-for-developers-and-users/

- Before 1.0 an "evolving dataset needed complete re-indexing every time new
  information was acquired".
- The new `update` command computes deltas and merges them, but new content
  can change the community structure enough that much of the index must be
  recomputed. No quality comparison of incremental against full is given.

No source found measures how fast quality drifts per incremental round, or
compares incremental against full regeneration for documentation quality.
