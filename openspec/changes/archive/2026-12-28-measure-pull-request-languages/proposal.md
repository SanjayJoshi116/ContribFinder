## Why

A merged pull request counts as evidence for every main language of the project, whatever it changed: a
documentation fix in a Rust project counts as Rust, with one of the highest weights. Correcting that needs a new
table, more requests per sync and a change of what users are recommended. Nobody knows yet how often it goes wrong,
so this change only measures it.

## What Changes

- A management command reads the merged pull requests of public GitHub accounts named by the operator and reports how
  often a pull request changed no file in a language it would count for.
- The result decides about the correction. The limit is set before measuring (design D5).

Not included: the correction itself. Skills, evidence, syncs and recommendations stay exactly as they are.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `skill-detection`: a new requirement for the measurement.

## Impact

- Backend: one method and one field in the GitHub client, a service module with the rules, a management command, two
  more values in `check_github_api`. No migration, no API or interface change.
- GitHub: only when the command is run; about one request per pull request, at most 100 pull requests per account by
  default.
- Reads public data of the accounts given, prints totals only and stores no result. The client's response cache keeps
  answers for up to a day.
- Independent of the other changes.
