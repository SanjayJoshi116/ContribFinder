## ADDED Requirements

### Requirement: Contribution language measurement
A management command SHALL measure, for GitHub logins given by the operator, how well merged pull requests match the
languages they count for. For each login it SHALL read the public merged pull requests in repositories the login does
not own, the most recently updated first up to a limit, and the names of the files each one changed. It SHALL leave out
contributions to forks and to projects without a language that gives evidence. The languages a pull request counts for SHALL be found with the rule used for contribution
evidence.

Over all logins together the report SHALL give:
- the number of pull requests read, and of those left out because a repository or its file list could not be read completely;
- the pairs of project and language that get evidence, how many of them no pull request touched, and how many are unclear because one could not be read completely;
- the pull requests that touched no file in any language they count for;
- the number of logins whose pull requests were not all read because of the limit;
- the file extensions that belong to no known language, with the number of files.

A file SHALL belong to a language by its extension or its name; an extension used by several languages SHALL count
for each of them. A pull request whose file list is incomplete SHALL NOT count as one that did not touch a language.

The report SHALL contain no login, repository, pull request or file name. The command SHALL NOT change any stored
profile, repository or recommendation. A login without merged pull requests SHALL count as an account without any. When
GitHub limits the requests, refuses the token or cannot be reached, the command SHALL end with an error and give no
partial figures.

#### Scenario: Documentation fix
- **WHEN** the only merged pull request of a login in a Rust project changed `README.md`
- **THEN** the pair of that project and Rust is reported as not touched, and the pull request as one that touched none of its languages

#### Scenario: One of several touches it
- **WHEN** a login has three merged pull requests in a Rust project and one of them changed `src/lib.rs`
- **THEN** the pair of that project and Rust counts as touched, and two pull requests touched none of their languages

#### Scenario: Shared extension
- **WHEN** a pull request changed only a `.h` file in a project that counts for C and C++
- **THEN** both languages count as touched

#### Scenario: Very large pull request
- **WHEN** GitHub does not return every file of a pull request
- **THEN** the pull request is counted as left out, and the pairs it could have touched are not reported as not touched because of it

#### Scenario: Nothing identifies a person
- **WHEN** the report is printed or written as JSON
- **THEN** it contains no login, repository, pull request or file name

#### Scenario: Rate limit
- **WHEN** GitHub limits the requests before every login was read
- **THEN** the command ends with an error that says so and prints no figures
