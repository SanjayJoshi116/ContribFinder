## Context

`technologies.detect` reads the title, the labels and the whole description. The difficulty already ignores fenced code blocks (`strip_code_fences`). `match_issues` sees only the issue, not the repository. The benchmark stores analyzed issues, so it cannot judge the text rules, and its judgments are about projects, not issues (K-3).

## Goals / Non-Goals

**Goals:** a technology match means that the issue is about the technology; an issue the project offers to newcomers can be recommended.

**Non-Goals:** the main language for every issue. At half value 519 instead of 252 issues would be relevant, so nearly everything matches.

## Decisions

**D1. Version lines by counting words, not by a list of forms.** A line is dropped when it holds a version number or the word "version" and at most three other words remain after removing numbers and environment words. On the stored issues this drops "### Node.js Version", "- `python >=3.11,<3.15`" and "- OS: Linux (Python 3.11.18)", and keeps sentences. Alternative, dropping every line with a version: it also loses sentences about the version. The function lives in `services/issues/technologies.py`; inline code stays. A whole number is weaker evidence than "3.12": with one, a line is dropped only when nothing but the program's name is left, so "Fails on Node.js 20" stays (owner decision). List numbers and `#123` are not read as versions.

**D2. Full value of the main language.** With a lower one (0.3) only 11 "good first issue" issues are recommended instead of 20: the difficulty is mostly unknown, so the score stays under the minimum. No new number is needed: the confidence takes the place of the technology match under the existing weight.

**D3. `match_issues` gets the main language slug from `rank_pool`,** computed from `RepoData.languages` through the skill catalog. No main language in the catalog means no match. Generation, keyword search and evaluation all go through `rank_pool`, so they stay alike.

**D4. No new scoring configuration.** No weight changes. The improvement rule cannot decide here: on `benchmark-v1` metrics and order are the same with and without the rule, because only 1 of its 34 issues is a labeled one without a technology. The baseline must stay as recorded; the owner's grades decide instead.

**D5. The sheet compares stored rows with a fresh analysis in memory.** The rows of `RecommendedIssue` are the old rules as long as no generation has run with the new code. The analysis is local and deterministic, so the new side needs no write. One sheet covers the three changes. Files go in the gitignored `judging/`.

**D6. Reason type `language`,** so the page and the sentence can tell it from a mention.

## Risks / Trade-offs

- [A short sentence in the description, "Support Python 3.14", is dropped] → The title usually says the same; the title is always read.
- [Four projects lose their relevant issues] → They had form words only. The project itself stays recommended by its own signals.
- [The number of technologies also counts for the difficulty] → Intended: a form line says nothing about the work.
- [Stored issues keep the old analysis until their next refresh] → At most 6 hours for pooled projects; nothing to migrate.
- [One person grades issues of one profile] → Good enough to stop a bad rule, not to tune one.

## Migration Plan

Code the three changes with the worker stopped, write the sheet, grade, then release. When "only now" is graded lower than "only before", the changes are not released as they are. Rollback: revert; the next refresh analyzes again.
