## Context

- `GitHubClient.for_user` is the only place that decrypts a user's token for API calls. Clients are
  built inside Celery jobs, and discovery builds several at once in threads.
- `exchange_code` reads only `access_token` and `scope`.
- No I/O may happen under a database lock (CLAUDE.md §7), and HTTP requests never wait for GitHub.

What GitHub documents (read 2026-12-26):

| Fact | Consequence |
|---|---|
| Access token lives 8 hours, refresh token 6 months without use | Both times are stored |
| Expiring tokens come from the app's setting or the `offline_access` scope | No scope is requested; the response decides |
| Using a refresh token ends it and the old access token | Only one renewal may run, and a running job can lose its token |
| Refresh: `POST /login/oauth/access_token`, `grant_type=refresh_token` | Same endpoint as the code exchange |

Not documented, so verified first (task 1.1): the answer to revoking with an expired token, and the
error code of a refused refresh token.

## Goals / Non-Goals

**Goals:** renewal is invisible to jobs; a crash or race never leaves a wrong credential stored.

**Non-Goals:** renewal on the request path; keeping unused credentials alive.

## Decisions

**D1. Fields on `GitHubAccount`.** `refresh_token_encrypted` (blank), `token_expires_at` and
`refresh_token_expires_at` (nullable), and `refresh_claim` (nullable UUID) with `refresh_claimed_at`.
No expiry means the token never expires. *Alternative:* a separate credential table; rejected, as
the relation would be one to one with the same lifetime.

**D2. One module, `services/github/credentials.py`,** returns a usable access token for a user. It
renews when less than 5 minutes remain. `for_user` calls it, so no job needs to know.

**D3. Claim, call, store.** Renewal sets `refresh_claim` with a conditional update, calls GitHub
without a lock or transaction, then stores the new pair only where the claim is still its own. Any
sign-in clears the claim, so a newer sign-in always wins. A claim older than a minute (longer than
the HTTP timeout) can be taken over. Others poll the row until the token changes, up to that
minute, then raise `GitHubTransientError`, which the job retries. The comparison uses the claim, not
the stored ciphertext, because key rotation rewrites ciphertext. *Alternatives:* `select_for_update`
across the call (breaks the no-I/O rule); a Redis lock (the cache may be down).

**D4. A pair that cannot be stored is revoked.** If the row is gone (disconnect) or was replaced
(sign-in) meanwhile, the new token goes to `queue_revocation`, which already spares a token or grant
that is in use.

**D5. One repeat after a 401.** A user client that gets a 401 asks the credentials module for the
current token, naming the one that was refused. If the stored token is already another, it is used.
If it is the same and a refresh token exists, it is renewed. The request is then sent once more; a
second 401 is `GitHubAuthError`. A non-expiring token fails at once, as today.

**D6. Errors.** A refused or expired refresh token is `GitHubAuthError` (sign in again). A timeout or
5xx is `GitHubTransientError`. A rate limit is mapped by `error_for_response`. Any other refusal,
such as wrong client credentials, is `GitHubClientError`: the user cannot fix it by signing in.

**D7. Revocation renews first.** `queue_revocation` also carries the encrypted refresh token and the
access token's expiry. `revoke` renews an expired token before revoking it. Since the refresh token
works once, a retry after a successful renewal carries the new pair, still encrypted. New task
arguments are optional, so queued messages from the previous version still run.

## Risks / Trade-offs

- [The worker dies after GitHub renewed but before the store] → The pair is lost and the user signs
  in again. The window is one database write.
- [A renewal times out although GitHub did it] → The retry is refused and the user signs in again.
- [Task 1.1 shows another behaviour] → Adjust D6 and D7 before building on them.
- [Renewing ends the token of a running job] → D5.

## Migration Plan

Additive migration, all fields empty for existing rows. Rollback: reverse it; users with expiring
tokens sign in again.
