# issue-ingestion Specification

## Purpose

Fetches and keeps an up-to-date local copy of the open issues of repositories in developers' candidate pools, so issue analysis and matching run from stored data and never wait on GitHub.
## Requirements
### Requirement: Issue collection
For each repository in at least one developer's pool, the system SHALL fetch its open issues from GitHub, most recently updated first, up to a configured number of pages (default 1 page of 100). When that listing reached its page cap, the system SHALL in addition fetch, for each configured entry label (default `good first issue` and `help wanted`; an empty list fetches none), one page of open issues carrying that label, most recently updated first; a listing that did not reach its cap already holds every open issue. The stored issues SHALL be the union of these listings, each issue once. Pull requests returned by GitHub's issue listing SHALL be ignored. For each issue it SHALL store: GitHub ID, number, title, body (plain text without HTML comments, such as the hints an issue template leaves, capped at a configured length, default 10,000 characters, after the comments are removed; the long-description threshold of `issue-analysis` SHALL be lower than that length), raw label names as GitHub sent them, state, whether it is locked, whether it has an assignee, comment count, URL, and GitHub's creation and update times. Issues SHALL be stored once per repository and shared by every developer whose pool contains it. The fetch SHALL be recorded as truncated when the most-recent listing reached its page cap; the labeled listings SHALL NOT change that record. Fetching SHALL use the same GitHub client rules as other repository data: conditional requests, caching, timeouts, retries with backoff and rate-limit handling. A failure of any of these listings SHALL be a failure of the issue fetch.

#### Scenario: Issues stored
- **WHEN** a pooled repository with 30 open issues and 5 open pull requests is analyzed
- **THEN** 30 issues are stored with their labels, and no pull request is stored as an issue

#### Scenario: Long template comments before the report
- **WHEN** an issue's body starts with 12,000 characters of HTML comments from its template, followed by a three-line report, and the cap is 10,000 characters
- **THEN** the stored body is the three-line report

#### Scenario: Cap reached
- **WHEN** a repository has 450 open issues, none with an entry label, and the cap is one page of 100
- **THEN** the 100 most recently updated open issues are stored and the fetch is recorded as truncated

#### Scenario: Older entry issue beyond the cap
- **WHEN** a repository has 450 open issues and one labeled `good first issue` was last updated before the 100 most recent
- **THEN** that issue is stored together with the 100 most recent ones, and the fetch is recorded as truncated

#### Scenario: Issue in several listings
- **WHEN** the recent listing reached its cap and a recently updated issue carries both `good first issue` and `help wanted`
- **THEN** it is stored once

#### Scenario: Small repository
- **WHEN** a repository has 30 open issues, some labeled `good first issue`
- **THEN** only the most recently updated issues are fetched (one request), and all 30 are stored

#### Scenario: Entry labels turned off
- **WHEN** the configured entry labels are an empty list
- **THEN** only the most recently updated issues are fetched, as before

#### Scenario: Labeled listing fails
- **WHEN** the most-recent listing reaches its cap and the `help wanted` listing fails with a server error after retries
- **THEN** the issue fetch fails and the previously stored issues remain

#### Scenario: No issues
- **WHEN** a repository has issues disabled or no open issues
- **THEN** analysis succeeds and the repository has no stored issues

### Requirement: Issue set replaced on refresh
Each successful issue fetch SHALL replace the repository's stored issues with the fetched set: issues that are closed or no longer returned SHALL be removed, and issues still returned SHALL keep their identity with updated fields. A failed fetch SHALL keep the previously stored issues and SHALL be recorded as an analysis failure, never treated as "no issues".

#### Scenario: Issue closed
- **WHEN** an issue stored yesterday is closed on GitHub and the repository's issues are refreshed
- **THEN** the issue is no longer stored

#### Scenario: Fetch fails
- **WHEN** the issue fetch fails with a server error after retries are exhausted
- **THEN** the previously stored issues remain and the failure is recorded

### Requirement: Issue freshness
Issues SHALL be a separate repository data type with their own last-fetched time and a configured staleness age (default 6 hours), shorter than other repository data. A periodic refresh SHALL fetch only issues when issues are the only stale data type. Issue data SHALL be removed together with its repository.

#### Scenario: Issues only
- **WHEN** a RECOMMENDABLE repository's issues were fetched 7 hours ago and all other data is fresh
- **THEN** the background refresh fetches its issues and nothing else

#### Scenario: Repository removed
- **WHEN** a repository no developer references any more is deleted
- **THEN** its issues are deleted with it

### Requirement: Language of a repository's issues
With every fetch of a repository's issues the system SHALL store the language or script that many of its issue titles are written in, or none. A title counts for Japanese when it holds at least two kana characters, for Korean when it holds at least two Hangul characters, for Chinese when it holds at least two Han characters and does not count for Japanese or Korean, and for Cyrillic, Arabic, Hebrew, Greek, Devanagari or Thai script when it holds at least two of its letters. The value SHALL be the one with the most titles, when the repository has at least 5 stored issues and that one has at least 30% of their titles, and none otherwise. A failed fetch SHALL keep the stored value. It SHALL NOT be used by eligibility, scoring, reasons or the order of issues.

#### Scenario: Mostly Chinese
- **WHEN** 28 of 55 issue titles hold two or more Chinese characters
- **THEN** the stored value is Chinese

#### Scenario: Mixed title
- **WHEN** a title reads "修复 TypeScript build error"
- **THEN** it counts for Chinese

#### Scenario: Japanese title with Han characters
- **WHEN** a title holds Han characters and at least two kana
- **THEN** it counts for Japanese, not for Chinese

#### Scenario: Some titles only
- **WHEN** 12 of 82 titles are Chinese
- **THEN** no value is stored

#### Scenario: Single symbols
- **WHEN** titles hold a single Greek letter such as "λ calculus parser"
- **THEN** they do not count for Greek

#### Scenario: Few issues
- **WHEN** a repository has 4 issues and all are Chinese
- **THEN** no value is stored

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

### Requirement: Offers to work on an issue
When a repository's issues are refreshed, the system SHALL read one page of the repository's most recent issue comments and store, per open stored issue, the time of the newest comment in which somebody offers to work on it. An offer is a comment that holds one of a maintained list of phrases (such as "I'd like to work on this", "can I take this", "I'll open a PR", "assign me"), outside quoted lines and code. A question for help and the description of a workaround SHALL NOT count. Comments of owners, members and collaborators of the repository and of bots SHALL NOT count. The request SHALL be left out when no open issue with comments changed since the last issue refresh. An offer stored earlier SHALL be kept while its issue is stored and no newer one is found. Texts and authors of comments SHALL NOT be stored, cached or logged. A failure of this request SHALL be a failure of the issue fetch.

#### Scenario: Offer found
- **WHEN** a person from outside the project commented "I'd like to pick this up if that's okay" on open issue 28 on 5 December
- **THEN** the repository has an offer for issue 28 with that date, and neither the text nor the person is stored

#### Scenario: Member's comment
- **WHEN** a member of the project comments "All yours if you want to pick it up"
- **THEN** no offer is stored for that issue

#### Scenario: Quoted offer
- **WHEN** a comment only quotes another person's "I'd like to work on this" and adds a question
- **THEN** it is not an offer

#### Scenario: Question for help
- **WHEN** somebody asks "How can I fix this?" or writes "I can fix this by downgrading to 1.2"
- **THEN** it is not an offer

#### Scenario: Nothing changed
- **WHEN** no open issue with comments changed since the last issue refresh
- **THEN** no comments are requested and the stored offers stay

#### Scenario: Older offer beyond the page
- **WHEN** an offer was stored last week and the newest page of comments no longer reaches back to it
- **THEN** the offer stays stored while the issue is

#### Scenario: Issue closed
- **WHEN** an issue with an offer is no longer among the stored issues
- **THEN** its offer is removed

