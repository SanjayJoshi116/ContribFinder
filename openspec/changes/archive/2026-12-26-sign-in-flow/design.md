## Context

- Pending sign-ins are kept in the server-side session as `{state: issued_at}`, at most 5, for 10
  minutes. The callback redirects to `FRONTEND_URL` plus a fixed path.
- The SPA leaves for `/?auth_error=session_ended` on a 401 (`endSession`). `RequireAuth` sends a
  signed-out visitor to `/`. `LandingPage` sends a signed-in user to `/app`.
- `needsSignIn` already says which failures signing in fixes. Only onboarding uses it for a button.
- `needs_initial_sync` is true only for users who never completed a sync.

## Goals / Non-Goals

**Goals:** one way to carry the return path; no open redirect.

**Non-Goals:** restoring form input or scroll position.

## Decisions

**D1. The path travels as `next`.** The SPA puts it on the sign-in page's address
(`/?auth_error=session_ended&next=/app/saved`), so it survives a reload, and passes it to
`GET /auth/github?next=…`. The server keeps it with the pending state. It never goes to GitHub. When
sign-in fails after a matching state, the redirect to the sign-in page carries `next` again.
Logging out on purpose sets no `next`. *Alternative:* `sessionStorage`; rejected, as it is a second
mechanism that tabs do not share.

**D2. Strict check on the server, same rule in the SPA.** Accepted: `/app`, or a path starting with
`/app/` or `/app?`, at most 500 characters, without control characters or backslashes. Anything else
is ignored, not an error. The redirect is always `FRONTEND_URL` plus the path, so it cannot leave the
site even if the check had a gap. A user who still needs the first sync goes to the normal page,
because the target would be empty.

**D3. Pending state becomes a small record:** issue time, PKCE verifier, `next`. An entry in the old
shape counts as expired, so a sign-in under way during the deployment is asked to try again. The
return path and PKCE ship together, so the shape changes once.

**D4. PKCE.** A new random verifier per attempt, its S256 challenge in the authorize address, and the
verifier only in the code exchange. `code_verifier` joins the redacted log keys. A mismatch is an
ordinary failed exchange.

**D5. Resuming.** After sign-in a sync starts, without the cooldown, when the latest sync or the
latest discovery failed with `github_auth_invalid`. A sync continues into discovery and
recommendations, so nothing else has to restart. A keyword search does not: the user starts it again.

**D6. Signing out other devices** sets a new unusable password, which ends every session, and renews
the current one (`update_session_auth_hash`). A request in flight with the old cookie would delete
the new one with its answer, so the SPA aborts all queries once the action succeeded. It is audited as `other_sessions_ended`. An account
with a real password (staff) gets a 409 instead, because this would destroy the password. The
control sits with the "Your data" section until the account page exists.

**D7. One `SignInAgain` link component** builds the address from the current location. Texts stay in
the `messages.ts` files; `describeDiscovery` also returns whether signing in helps.

## Risks / Trade-offs

- [Another user signs in from someone's `next` address] → They see "not found" for a recommendation
  that is not theirs, as with any such link.
- [`next` puts a path in the browser history] → It is a path of the app the user just visited.
- [Two sign-in buttons on the dashboard after an older failure] → Accepted; both do the same.
