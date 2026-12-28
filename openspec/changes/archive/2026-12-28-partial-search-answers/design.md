## Decisions

**D1. The client reports it, the callers decide.** Both searches return whether the answer was incomplete. The
contribution search also counts it as cut off, so the existing rule for cut-off lists keeps the links and counts.

**D2. No second request.** The answer is used as it is; the next sync or discovery fills the gap. Decided by the owner
on 2026-12-28: a repeat costs search quota and can time out again.

**D3. Its own flag for the page.** A list cut off by our own limit is normal and stays unmentioned; only GitHub's
timeout is worth a refresh. The cooldown is lifted for the same case, or the advice to refresh would be refused.

**D4. Discovery treats a partly answered query like a rejected one** when it removes old records: what is missing
proves nothing.

## Risks / Trade-offs

- A contribution that is really gone stays until the next complete search. → Accepted, as for cut-off lists.
