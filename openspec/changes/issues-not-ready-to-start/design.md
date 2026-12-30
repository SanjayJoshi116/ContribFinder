## Context

`load_issues` decides which issues are eligible with one query; generation, keyword search and the benchmark export use it. Raw labels are stored. `labels.parts` reads a label's scope and value.

## Goals / Non-Goals

**Goals:** do not send somebody to an issue the project itself says cannot be started.

**Non-Goals:** guessing from the text, and closing gaps for labels in other languages.

## Decisions

**D1. A function on the raw labels, called in `load_issues`.** `labels.ready(raw_labels, canonical)` compares each label's value and full form with two word lists. Nothing is stored, so a change of the list needs no new analysis, and the canonical categories, which the API shows, stay as they are. The query reads two more columns.

**D2. Two lists.** For the first one an invitation does not help: somebody works on it, or nobody can. For the second one the invitation is newer information than a bot's "stale" or a forgotten "needs triage": 17 stored issues carry both.

**D3. "blocked" also as the first word** ("blocked-upstream", "blocked by X"); every other form exactly, so "progress bar" stays.

**D4. Only "Epic" is read from GitHub's types.** The other types repeat what the labels say. The name is stored as sent, up to 100 characters.

**D5. Before the relevance score, not as a lower score.** A lower score would still show the issue in projects with few others.

## Risks / Trade-offs

- [A forgotten "in progress" hides a free issue] → The project page on GitHub still lists it; the user loses one suggestion.
- [A project loses all its relevant issues] → It keeps its other signals. In the pool today 4 of 100 recommended issues have such a label.
- [The type is empty until the next refresh] → At most 6 hours for pooled projects.
