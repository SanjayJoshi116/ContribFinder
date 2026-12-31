## MODIFIED Requirements

### Requirement: Activating a configuration
An operator SHALL activate a stored scoring configuration only through a management command that
takes its version; activation SHALL never run inside a web request. The admin SHALL NOT offer an
activation action: the page of a stored configuration SHALL show the command that activates it,
or that it is already active, and SHALL NOT let the operator change which configuration is
active. Activation SHALL first validate the configuration as stored configurations are
validated; an unknown version or invalid configuration SHALL be refused with an error and change
nothing. Unless forced, it SHALL evaluate the configuration against the active one on the
selection benchmark with the pinned baseline minimum score and top N (never local settings), and
SHALL refuse it when it is not an improvement under the improvement rule, naming each failed
metric and changing nothing. Forcing SHALL require a non-empty reason. When the comparison
cannot run (unusable benchmark, invalid active configuration), an unforced activation SHALL fail
with an error and a forced one SHALL proceed, recording that it was not compared. An activation
SHALL be recorded as forced only when the improvement rule was not met or not evaluated. When
the active configuration changes between the comparison and the switch, or the configuration
being activated no longer exists at the switch, the activation SHALL fail and change nothing. A successful activation SHALL deactivate the previous configuration and
activate the new one in one step, so that exactly one configuration is active at every moment,
and SHALL record an audit event with the new and previous versions, whether it was forced, the
reason and any failed metrics. Activating the configuration that is already active SHALL change
nothing, record nothing and report that it is already active. Unless forced, activation SHALL
also be refused when the record of holdout uses (see "Record of holdout uses") holds no passed
use of exactly this configuration against the active one. It SHALL read the record only, never a
holdout.

#### Scenario: Activation refused by the benchmark
- **WHEN** `v2-deterministic` is active and an operator activates, without forcing, a stored configuration that is no improvement on the selection benchmark
- **THEN** the command fails naming the metrics where it is not an improvement, and `v2-deterministic` stays the only active configuration

#### Scenario: Forced rollback with a reason
- **WHEN** an operator forces the activation of `v1-deterministic` with the reason "rollback after incident"
- **THEN** `v1-deterministic` is the only active configuration, and an audit event records `v1-deterministic`, `v2-deterministic` as the previous version, that it was forced, the reason and the failed metrics

#### Scenario: Forced without a reason
- **WHEN** an operator forces an activation and gives no reason
- **THEN** the command fails before evaluating, and nothing changes

#### Scenario: Improvement activated
- **WHEN** an operator activates a stored configuration that is an improvement over the active one on the selection benchmark and has a passed holdout use against it
- **THEN** it becomes the only active configuration and an audit event records it as not forced

#### Scenario: Unknown version
- **WHEN** an operator activates `v9-missing`
- **THEN** the command fails with an error naming the version, and nothing changes

#### Scenario: Already active
- **WHEN** an operator activates the configuration that is already active
- **THEN** the command reports that it is already active, and no audit event is recorded

#### Scenario: Admin shows the command
- **WHEN** an administrator opens the admin page of the stored configuration `v1-deterministic` while `v2-deterministic` is active
- **THEN** the page shows `npm run manage -- activate_scoring_config v1-deterministic`, offers no activation action, and no benchmark comparison runs

#### Scenario: Configuration removed before the switch
- **WHEN** the configuration being activated is deleted after it was judged and before the switch
- **THEN** the activation fails with an error, the previously active configuration stays the only active one, and no audit event is recorded

#### Scenario: Holdout not used
- **WHEN** an operator activates a configuration that improves on the active one on the selection benchmark but has no recorded holdout use
- **THEN** the command fails saying that the holdout check is missing, and nothing changes

#### Scenario: Holdout compared with another configuration
- **WHEN** the recorded use compared the configuration with a version that is no longer active
- **THEN** the activation is refused unless it is forced with a reason

## ADDED Requirements

### Requirement: Record of holdout uses
The repository SHALL hold a record of every use of a holdout with the dataset, the configuration, the one it was compared with, the date, and whether it passed: no dataset-level metric lower than that of the other by more than the tolerance. The uses of `holdout-v1`, `holdout-v2` and `holdout-v3` by earlier changes SHALL be in it.

The evaluation command SHALL evaluate an unused holdout only when asked to record the use, for exactly two stored configurations, the active one first and then another one, with the pinned minimum score and top N, and SHALL write the record before it prints the result. It SHALL refuse to record a holdout already used for another configuration, naming that use. Repeating a recorded use SHALL be allowed and change nothing. A used holdout may be evaluated without recording; the output SHALL then say what it was used for.

#### Scenario: First use
- **WHEN** `holdout-v4` is unused and the active and a new stored configuration are evaluated on it with recording
- **THEN** the record holds the use with its result, and the result is printed

#### Scenario: Second configuration
- **WHEN** another configuration is to be recorded on `holdout-v4` after that
- **THEN** the command refuses, naming the earlier use, and evaluates nothing

#### Scenario: Wrong order
- **WHEN** an unused holdout is to be recorded with a configuration first that is not the active one, or with the same one twice
- **THEN** the command refuses, evaluates nothing, and the holdout stays unused

#### Scenario: Looking without recording
- **WHEN** an unused holdout is evaluated without recording
- **THEN** the command refuses and prints no metric

#### Scenario: Used holdout
- **WHEN** `holdout-v1` is evaluated without recording
- **THEN** the metrics are printed with the note which change used it
