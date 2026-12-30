## Why

85 of 100 recommended issues match only through a word in the description, often in a pasted code block or a line of the bug form such as "Node.js version: 22". They say "Mentions Python, which you use" although it is only what the reporter had installed. At the same time an issue labeled "good first issue" that names no technology scores at most 0.275, below the minimum of 0.30, so it is never recommended, although the specification calls the label enough. 36 of 40 such issues name no technology.

## What Changes

- Technologies are no longer read from fenced code blocks and version lines in an issue's description.
- An issue labeled "good first issue" or "help wanted" that names no technology counts as an issue in the project's main language. Its reason says so: "The project's main language is Python, which you use".
- More label words for "help wanted": "needs contributor", "open for contribution" and similar.
- A command writes a blind sheet of issues, today's and those of the new rules mixed, and evaluates the owner's grades. It is the acceptance test for this change, `evidence-for-beginner-issues` and `issues-not-ready-to-start`.

This changes which issues users are recommended.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `issue-analysis`: where technologies are read; label words.
- `issue-matching`: technology match of labeled issues; their reason.
- `recommendation-evaluation`: the blind sheet for issues.

## Impact

- Backend: `services/issues/technologies.py`, `services/issues/labels.py`, `services/matching/issues.py`, `services/ranking/pipeline.py`, a new `services/evaluation/issue_sheet.py` with its command.
- API: a new issue reason type `language` (additive); generated types.
- No migration, no GitHub request, no new scoring configuration.
- Tried with the matching code on stored issues of one profile (27 projects): 90 issues instead of 100, "good first issue" 20 instead of 7, "help wanted" 23 instead of 11. Four projects have no fitting issue any more. The project ranking on `benchmark-v1` is unchanged.
- Order: implement this one first, then `evidence-for-beginner-issues` and `issues-not-ready-to-start`; release the three together after the grading.
