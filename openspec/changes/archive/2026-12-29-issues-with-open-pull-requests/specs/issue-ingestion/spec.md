## ADDED Requirements

### Requirement: Issues mentioned by open pull requests
When a repository's activity data is fetched, the system SHALL find the issues of that repository that its open pull requests say they close, from the same bounded sample of recently updated pull requests as the activity signals and without another request. A pull request mentions an issue when its title or description holds one of GitHub's closing keywords (close, closes, closed, fix, fixes, fixed, resolve, resolves, resolved, in any case, with an optional colon) followed by `#<number>`, `<owner>/<name>#<number>` or the issue's address, the last two only for the same repository. Text in HTML comments and code blocks SHALL be ignored.

For each mentioned issue the system SHALL store its number and the latest time one of those pull requests was updated. It SHALL NOT store or log the pull request's text, number or author. Every fetch SHALL replace the stored set; a failed fetch SHALL keep it. The set SHALL NOT be used by eligibility, scoring, reasons or the order of issues.

#### Scenario: Open pull request closes an issue
- **WHEN** an open pull request updated on 24 December has "Fixes #123" in its description
- **THEN** issue 123 is stored as mentioned, last changed on 24 December

#### Scenario: Closed or merged pull request
- **WHEN** only a closed or merged pull request names issue 123
- **THEN** issue 123 is not stored as mentioned

#### Scenario: Template text
- **WHEN** a pull request's description holds "Fixes #123" only inside an HTML comment
- **THEN** issue 123 is not stored as mentioned

#### Scenario: Issue of another repository
- **WHEN** a pull request of `org/tool` says "closes org/other#5"
- **THEN** issue 5 of `org/tool` is not stored as mentioned

#### Scenario: Plain reference
- **WHEN** a pull request says "see #123" without a closing keyword
- **THEN** issue 123 is not stored as mentioned

#### Scenario: Two pull requests
- **WHEN** two open pull requests close issue 123, updated on 3 and on 20 December
- **THEN** the stored time is 20 December

#### Scenario: Pull request gone
- **WHEN** the next fetch no longer finds an open pull request for issue 123
- **THEN** issue 123 is no longer stored as mentioned
