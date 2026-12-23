---
title: "RepoAgent: An LLM-Powered Open-Source Framework for Repository-level Code Documentation Generation"
source: "https://arxiv.org/abs/2402.16667"
type: papers
ingested: 2026-12-22
tags: [repoagent, documentation-generation, incremental-update, dependency-graph, pre-commit-hook]
summary: "Peer-reviewed system (EMNLP 2024 demo) that keeps LLM-generated documentation in step with code through a git pre-commit hook. It regenerates docs only for changed objects and objects whose reference set changed, using a persisted AST reference graph, and deliberately does not propagate callee changes to callers."
credibility: high
fetched: 2026-12-22
---

# RepoAgent

> Extracted by a research agent through a summarising fetch on 2026-12-22. Re-check quotes against the page before citing them verbatim.

Luo et al., OpenBMB / Tsinghua, Renmin University, Siemens. arXiv February
2024; code at https://github.com/OpenBMB/RepoAgent. Found by two research
agents. Python only; the repository looked inactive for about a year.

- Trigger: "The pre-commit hook of Git is utilized to enable RepoAgent to
  detect any code changes and perform documentation updates." Updated markdown
  is staged so code and docs land in the same commit.
- Update unit: the AST object (class or function) in the changed files, not
  the file and not the diff text.
- State: a project hierarchy file with global structure information and a
  `markdown_docs` folder. The directory/file/object tree is augmented with
  bidirectional reference edges into a DAG.
- An object is re-documented when (1) its own source changed, (2) a referrer
  stopped referencing it, or (3) it gained a new reference.
- Deliberate non-propagation: "the update is not triggered when an object's
  reference objects change", justified by dependency inversion ("Local code
  changes generally do not affect other code.").
- Motivation is cost: "it is not necessary to regenerate the entire
  documentation with each minor code update." The paper does not compare
  incremental against full regeneration for quality.
- `repoagent diff` previews which docs would be updated.
- Renames are not described. Stated limits: output may need human review,
  strong dependence on the backend LLM, no agreed documentation-quality metric.

Related, abstract only: RepoDoc (https://arxiv.org/abs/2604.26523, 2026-04-29)
uses a repository knowledge graph with semantic impact propagation and claims
73 % less update time, 77 % fewer update tokens and +10.2 % update recall
(authors' own numbers).
