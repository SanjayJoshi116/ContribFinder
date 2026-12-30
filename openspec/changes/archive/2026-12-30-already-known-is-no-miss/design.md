## Context

`_settle` keeps, per user and repository, the decisive events that were not undone, and `build` takes the last one per configuration version as the outcome. The report already lists dismissals per reason.

## Goals / Non-Goals

**Goals:** shares that no longer count "Already know it" as a miss.

**Non-Goals:** counting it as a success; another rule for "Inactive" or "Too big", because activity is a scored signal and the user did not want the project.

## Decisions

**D1. The dismissal still takes its place in the order of decisions, and a last decision of this kind gives no outcome.** So an undo still takes back the right event, and a project that was opened and then hidden as known counts neither way: the user's last word is that they knew it.
Alternative: ignore the event altogether. An earlier "opened" would then count as a success, and an `undismissed` event would take back an older dismissal.

**D2. No new number in the report.** "Apart from the shares" is already there: `dismiss_reasons` lists `already_know`. Only the explanation under the report names the exception.

**D3. Bucket weights of the adjusted share follow the outcomes,** so they leave these dismissals out too, without code of their own.

## Risks / Trade-offs

- [A user picks the reason for a project that also fits badly] → One reason is all that is known, and it says "known".
- [The reasons add up to more dismissals than the shares count] → The printed explanation says so.
