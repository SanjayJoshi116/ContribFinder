## Why

The feedback report ends at saved, opened and dismissed. The purpose of a recommendation is a contribution, and
the stored data can already tell when a merged pull request followed.

## What Changes

- `feedback_report` gives, per scoring configuration, the number of recommended projects where the user's first
  stored contribution came after they saved or opened the project, and includes a merged pull request.
- The printed explanation says what the number does not show: one followed the other, not that one caused the
  other.

Not included: a share or a verdict from this number, a figure per rank or match label, anything shown to users, and
any use in ranking or activation.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `recommendation-evaluation`: a new requirement next to "Feedback report".

## Impact

- Backend: `services/evaluation/feedback_report.py` and the `feedback_report` command. No migration, no GitHub
  request, no API change.
- The JSON output gets one field per configuration.
- With one user today the number says little. Nothing is lost by waiting: it is calculated from data that is stored
  anyway.
- Independent of the other changes.
