## Context

`ContentSecurityPolicyMiddleware` looks at every response and already tells JSON from HTML. Tried: `/auth/me`, `/recommendations` and `/health/` send only `Vary`; the admin sends `no-store`.

## Goals / Non-Goals

**Goals:** no copy of personal data outside the app's memory.

**Non-Goals:** the files of the built app (whatever serves `dist/` decides), redirects and empty answers (they hold no personal data), clearing data that was stored before.

## Decisions

**D1. In the existing middleware, for JSON without the header.** All JSON, also public answers such as health: one rule, and nothing there gains from being stored. The class is renamed to `ResponseHeadersMiddleware`, because it no longer does only the policy; the module keeps its name.
Alternative: `never_cache` on each view. It has to be remembered for every new one.

**D2. A fixed value, not a setting.** No deployment has a reason to change it.

## Risks / Trade-offs

- [The browser's back button after signing out] → The page itself is empty without its data; this change is about copies on disk.

## Migration Plan

None.
