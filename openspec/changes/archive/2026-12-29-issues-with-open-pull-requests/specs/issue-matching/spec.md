## ADDED Requirements

### Requirement: Open pull request note on an issue
The issue detail endpoint SHALL return, with the GitHub data, the time the newest such pull request was last updated, or null when none was seen. The issue detail page SHALL then say "An open pull request already mentions this issue" with the date of its last change. When none was seen, the page SHALL say nothing, because only a sample of pull requests is read.

#### Scenario: Mentioned issue
- **WHEN** the user opens an issue that an open pull request updated on 24 December says it fixes
- **THEN** the page says that an open pull request already mentions this issue, last changed on 24 December

#### Scenario: None seen
- **WHEN** no open pull request of the sample mentions the issue
- **THEN** the value is null and the page makes no statement about pull requests
