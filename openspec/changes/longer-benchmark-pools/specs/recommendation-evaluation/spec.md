## MODIFIED Requirements

### Requirement: Evaluation command
A management command SHALL evaluate one or more scoring configurations against a dataset (default: the selection benchmark, `benchmark-v2` once it exists with at least one judged real developer, otherwise the persona benchmark `personas-v2`). A configuration SHALL be given as a stored version or as a JSON file holding weights and params; both SHALL pass the same validation as stored configurations, and an unknown version or invalid configuration SHALL stop the command with an error before any evaluation. The first configuration SHALL be the baseline (default: the active configuration when none is given). The command SHALL print, per configuration, the dataset-level metrics and the difference from the baseline, for every configuration after the baseline the uncertainty of each metric's difference (see "Uncertainty of a comparison"), and per developer the metrics and the top 10 with their judgments. With a JSON output option it SHALL also write the full report, including the uncertainty of each comparison, to a file, creating the file's folder when missing; a report that cannot be written SHALL end the command with an error naming the path, not a traceback. It SHALL NOT change any stored data.

#### Scenario: Compare two stored versions
- **WHEN** the command runs with `v1-deterministic` and `v2-deterministic`
- **THEN** it prints both configurations' metrics with v2's difference from v1, and no stored row changes

#### Scenario: Unknown version
- **WHEN** a requested version does not exist
- **THEN** the command exits with an error and evaluates nothing

#### Scenario: Unsaved configuration
- **WHEN** a configuration is given as a JSON file that passes validation
- **THEN** it is evaluated without being stored

#### Scenario: JSON report in a new folder
- **WHEN** the JSON output path is in a folder that does not exist yet
- **THEN** the folder is created and the report is written there

#### Scenario: Comparison with its uncertainty
- **WHEN** the command runs with `v1-deterministic` and `v2-deterministic`
- **THEN** for each metric it prints v2's difference from v1 with a 95% interval and the share of resamples in which v2 is not better

### Requirement: Replacing the active configuration
A new configuration SHALL replace the active one only when, under the improvement rule, it is an improvement over every stored configuration on the selection benchmark (`benchmark-v2` once it exists with at least one judged real developer, otherwise the persona benchmark `personas-v2`), and on the current acceptance holdout (see "Holdout benchmark") none of its dataset-level metrics is lower than the active configuration's by more than the tolerance. Every candidate configuration evaluated while choosing it SHALL be recorded with its metrics on both datasets, including those not chosen. When no candidate qualifies, the active configuration SHALL stay active.

#### Scenario: Wins on benchmark, regresses on holdout
- **WHEN** a candidate is an improvement over v1 and v2 on `personas-v2` but its Recall@10 on the acceptance holdout is 0.05 below v2's
- **THEN** it does not replace v2

#### Scenario: No qualifying candidate
- **WHEN** no evaluated candidate meets the rule
- **THEN** the active configuration is unchanged and the recorded candidates show why each failed

### Requirement: Regression baseline
The repository SHALL keep recorded dataset-level metrics of each seeded scoring configuration on `benchmark-v1`, on `personas-v2` and, once it exists, on `benchmark-v2`, each dataset with the top N its metrics were computed at. The test suite SHALL recompute them at each dataset's recorded top N and fail when any differs, naming the configuration and metric, so a change that moves the ranking fails until the recorded values are updated deliberately in the same change.

The evaluation command's baseline option SHALL write the recorded values, at the pinned minimum score default and top N unless a top N is given:
- Without a dataset option it SHALL rewrite every baseline dataset: `benchmark-v1`, `personas-v2`, each already recorded dataset whose file exists, and the selection benchmark. With a dataset option it SHALL rewrite only that dataset.
- It SHALL record stored configurations only (all of them unless versions are given). A configuration evaluated in the run SHALL replace its recorded entry; configurations recorded for the dataset but not evaluated SHALL keep theirs, and other datasets SHALL stay unchanged.
- A run at a top N different from the one recorded for a dataset SHALL cover every configuration recorded for it, otherwise the command SHALL fail before writing anything.
- It SHALL refuse a minimum score override, because the test recomputes each configuration at its own minimum score.
- It SHALL refuse, before evaluating, a dataset that is not the file named after the dataset in the evaluation data folder (`<name>.json`), because the test and the default rewrite find recorded datasets only there.
- It SHALL write the file whole or not at all; a failed write SHALL end the command with an error naming the file, not a traceback.

#### Scenario: Ranking change detected
- **WHEN** a code change alters a signal so that v2's NDCG@10 on `benchmark-v1` moves
- **THEN** the test suite fails, naming v2 and NDCG@10

#### Scenario: Baseline written with a selection benchmark present
- **WHEN** `benchmark-v2` holds a judged real developer and the baseline is written without a dataset option
- **THEN** the recorded values of `benchmark-v1`, `personas-v2` and `benchmark-v2` are rewritten

#### Scenario: One configuration rewritten
- **WHEN** the baseline is written for `v2-deterministic` only
- **THEN** v2's recorded metrics are replaced and v1's recorded metrics stay in the file unchanged

#### Scenario: Different top N for part of a dataset
- **WHEN** the baseline is written at top N 20 for one configuration of a dataset recorded at top N 50 with two configurations
- **THEN** the command fails and the file is unchanged

#### Scenario: Minimum score override refused
- **WHEN** the baseline is written with a minimum score override
- **THEN** the command fails and the file is unchanged

#### Scenario: Dataset outside the evaluation folder
- **WHEN** the baseline is written with a dataset option pointing to a judged export in `judging/`
- **THEN** the command fails naming the expected file, evaluates nothing and the file is unchanged

### Requirement: Export a developer snapshot
A management command SHALL export one user's stored developer features and candidate pool (with eligible issues) into the dataset format, for a person to judge. The exported pool SHALL be the candidates a generation would score, including repositories whose stored data is stale, plus the candidates the user dismissed, so the export does not depend on when the staleness sweep last ran. It SHALL make no GitHub calls. The export SHALL include the user's learning goals. The export SHALL contain no username, name, email, GitHub id, avatar or token; the developer identifier SHALL be given by the person exporting. By default it SHALL also leave out every candidate the user interacted with (a repository they contributed to or that entered the pool as previously interacted with), because the set of those repositories identifies the person; an explicit option SHALL include them for private use. Every candidate SHALL be left unjudged, and the export SHALL say that judgments must be added by hand. A user without an analyzed profile SHALL produce an error, not an empty export.

#### Scenario: Anonymized export
- **WHEN** a person exports a user's snapshot with identifier `dev-f`
- **THEN** the file holds that user's skills, interests, learning goals, experience level and candidates under `dev-f`, no identifying field of the user, and no judgments

#### Scenario: Interacted repositories left out
- **WHEN** the user's pool holds a repository found through search and a repository they contributed to, and the snapshot is exported without the include option
- **THEN** the file holds the searched repository and not the contributed one, and the command reports how many candidates were left out

#### Scenario: Interacted repositories on request
- **WHEN** the same snapshot is exported with the include option
- **THEN** both repositories are in the file

#### Scenario: Not analyzed
- **WHEN** the user has no developer profile
- **THEN** the command exits with an error and writes no file

#### Scenario: Stale and dismissed candidates exported
- **WHEN** the user's pool holds an eligible repository marked stale and a repository they dismissed
- **THEN** both are in the file

## ADDED Requirements

### Requirement: Persona benchmark with long pools
The repository SHALL include the persona dataset `personas-v2` with at least eight invented developers, among them a beginner and two with a learning goal, over a catalog of at least 40 fictional repositories. Every developer's pool SHALL be the whole catalog, and every candidate SHALL be judged. At least half of the repositories SHALL have 6 or more technologies the catalog of skills knows. All judgments SHALL be written before any configuration is evaluated on the dataset. It SHALL hold no data about real GitHub users. It SHALL be the persona benchmark, on which configurations are chosen while no real developer is judged; `benchmark-v1` SHALL stay for the recorded baseline.

#### Scenario: Dataset loads
- **WHEN** `personas-v2` is loaded
- **THEN** it validates, every developer has at least 40 candidates and no candidate is without a judgment

#### Scenario: Chance scores low
- **WHEN** the candidates of `personas-v2` are ordered at random many times
- **THEN** the mean Recall@10 is below 0.5

### Requirement: Learning goals in datasets
A dataset MAY give a developer learning goals as a list of skills of the catalog. An unknown skill SHALL fail the validation. Evaluation SHALL rank with these goals as a generation does, at a pinned strength that does not depend on local settings; an option SHALL replace the strength for all configurations of a run, and the report SHALL show it. A dataset without goals SHALL give the same results as before. The recorded baseline SHALL always use the pinned strength.

#### Scenario: Goal counts
- **WHEN** a developer with the goal Rust is evaluated
- **THEN** a Rust project gets the same signals a generation would give it

#### Scenario: Another strength
- **WHEN** the same dataset is evaluated with the strengths 0.2 and 0.6
- **THEN** each report names its strength and nothing is stored

#### Scenario: Older dataset
- **WHEN** `benchmark-v1` is evaluated
- **THEN** its results equal the recorded ones

### Requirement: Later holdouts have long pools
A holdout added after `holdout-v3` SHALL give every developer a pool of at least 40 candidates, all judged.

#### Scenario: Next holdout
- **WHEN** `holdout-v4` is loaded
- **THEN** every developer has at least 40 judged candidates
