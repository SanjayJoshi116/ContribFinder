## 1. Verify GitHub's behaviour

- [ ] 1.1 With a test OAuth app set to expiring tokens (the owner registers it), record in `design.md`: the fields of the token answer, the error of a refused refresh token, and the status of revoking a grant and a token with an expired access token. Adjust D6 and D7 if they differ. Never write a token down
  - 2026-12-27: the owner's own app already gives expiring tokens (access 8 hours, refresh token 182 days), stored at sign-in. Open: refused refresh token, revocation with an expired token

## 2. Storage

- [x] 2.1 Fields on `GitHubAccount` (D1) with a reversible migration; exclude the refresh token from the admin and from `__repr__`
- [x] 2.2 `TokenResult` with refresh token and lifetimes (redacted `__repr__`); `exchange_code` reads them, and a malformed lifetime is a failed exchange
- [x] 2.3 `link_github_account` stores them and clears the claim; a later sign-in without expiry clears the old values

## 3. Renewal

- [x] 3.1 `oauth.refresh_access_token` with the error mapping of D6; tests with `respx`
- [x] 3.2 `services/github/credentials.py`: claim, call without a lock, store on own claim, poll, take over an old claim, revoke a pair that cannot be stored (D2 to D4)
- [x] 3.3 `GitHubClient.for_user` uses it; one repeat after a 401 in user clients only (D5); the app client never renews
- [x] 3.4 Tests: every scenario of both delta specs, a claim left by a dead worker, two threads (transactional test), key rotation during a renewal, no token in logs

## 4. Revocation

- [x] 4.1 `queue_revocation`, `revoke` and `revoke_later` carry the refresh token and expiry; renew first, and retry with the new pair (D7)
- [x] 4.2 Tests: disconnect, account deletion and a replaced token, each expired; retry after a renewal; a message with the old arguments

## 5. Checks and release

- [x] 5.1 README: section 1 says that new apps get expiring tokens and that both kinds work; "Secrets" mentions the refresh token
- [x] 5.2 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; `npm run api:sync` shows no change
- [ ] 5.3 With the test app: sign in, wait until the token has expired, refresh, then disconnect, and check on GitHub that the authorization is gone
- [x] 5.4 Release housekeeping (CLAUDE.md §8); update the idea in `ideas.md`
