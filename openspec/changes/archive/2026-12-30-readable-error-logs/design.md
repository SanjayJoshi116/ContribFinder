## Context

`api_exception_handler` logs an unhandled exception with its traceback and answers `server_error`; `core.views.server_error` does the same for errors outside the API views, where Django writes the traceback. The error answer has an optional free-form `details`, which the frontend's `ApiError` already keeps. `Loaded` and `DetailLoaded` show the failure of a first load on most pages.

The filter treats every name that ends in one of its words as a secret, so that `GITHUB_CLIENT_SECRET=` is masked. For `code` and `state` that rule also catches harmless names. Tried: errors of psycopg, redis and kombu do not contain the password, and no log line of the app uses such a name today.

## Goals / Non-Goals

**Goals:** from a report to the traceback in one search; a log that hides secrets and only those.

**Non-Goals:** a number for every request or job (job lines already name their job), a number next to failed buttons, a response header, masking every possible name (`token=`, `api_key=`): guessing more names hides more harmless values, and secrets are kept out at the source.

## Decisions

**D1. One helper in `config/exceptions.py` creates the number (8 hexadecimal digits), logs the exception with it and returns the error body.** Both places use it. Outside the API views Django writes its own entry too, so the traceback is there twice; with several web processes, only an entry that holds both can be found reliably.

**D2. `details.error_id`, not a new field.** The error format stays as it is, and so do the generated types.

**D3. `Loaded` and `DetailLoaded` add the line under the failure text themselves,** from the query's error, so no page changes. The few sections with their own failure text show no number. Of a request that is repeated twice, the last number is shown.

**D4. `code` and `state` are matched as whole names, and with the prefixes `oauth_`, `auth_` and `authorization_`;** the other words keep the rule for longer names. One more pattern masks what stands between `:` and `@` in an address. The lists of masked and unmasked lines are kept as test cases.

## Risks / Trade-offs

- [A secret logged under a new name that ends in `code`] → No longer masked. Secrets are not logged in the first place, and the tests on sign-in check the captured log.
- [A password with an unescaped `/` or `@`] → Not a valid address; it would be masked in part.

## Migration Plan

None.
