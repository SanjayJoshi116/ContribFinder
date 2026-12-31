## MODIFIED Requirements

### Requirement: Benchmark with real developers
A management command SHALL build a dataset from several datasets and judged exports: developers are concatenated (identifiers must be unique, otherwise the build fails naming them); repository catalogs are merged, identical entries once, and the build SHALL fail naming the repository when two entries with the same name differ, unless the person building chooses which source wins. An input that is not a dataset object, whose format version differs from the current one, whose repositories are not an object or whose developers are not a list of objects SHALL fail the build naming that input, with no traceback and no file written. A repository resolved by choosing a source SHALL be reported once. `benchmark-v2` SHALL be built from the persona benchmark and at least one judged real developer; until one is judged it does not exist and the persona benchmark remains the selection benchmark. Real developers SHALL be exported only from accounts whose owner agreed. `benchmark-v2` SHALL NOT be part of the public repository: version control SHALL ignore the file, because skills, interests and projects can point to a person even without a name. Only its recorded results SHALL be committed.

#### Scenario: Build
- **WHEN** `benchmark-v1` and two judged exports with distinct identifiers are built
- **THEN** the result validates, holds the six personas and two real developers, and merges the repository catalogs

#### Scenario: Conflicting repository
- **WHEN** two exports describe the same repository with different data and no source is chosen
- **THEN** the build fails naming the repository

#### Scenario: Input is not a dataset
- **WHEN** one input file holds a JSON list (for example an evaluation report)
- **THEN** the build fails naming that input and writes no file

#### Scenario: File is not published
- **WHEN** `benchmark-v2` was built in the evaluation data folder and all changes are added to version control
- **THEN** the file is not among them, and its results in the recorded baseline are

## ADDED Requirements

### Requirement: Selection benchmark never changes silently
When results for `benchmark-v2` are recorded but its file is missing, or when the file exists but cannot be read, evaluation without a named dataset and unforced activation SHALL stop with an error that names the file, and SHALL NOT use another benchmark instead. Evaluation of a named dataset SHALL work as before.

#### Scenario: Recorded but missing
- **WHEN** the recorded baseline holds results for `benchmark-v2`, the file is not on this machine and a configuration is activated without forcing
- **THEN** the activation fails naming the missing file, and the active configuration stays

#### Scenario: Damaged file
- **WHEN** `benchmark-v2` is not valid JSON and `evaluate_ranking` runs without a dataset
- **THEN** the command ends with an error naming the file and evaluates nothing

#### Scenario: Never built
- **WHEN** there is neither a file nor a recorded result for `benchmark-v2`
- **THEN** the persona benchmark is used
