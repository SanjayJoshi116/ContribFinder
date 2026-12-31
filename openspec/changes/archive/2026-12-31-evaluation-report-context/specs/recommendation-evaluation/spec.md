## ADDED Requirements

### Requirement: Simple orders in the evaluation report
The evaluation command SHALL print, for each dataset and next to the evaluated configurations, the dataset-level metrics of three simple orders of each developer's whole pool: a random order (the mean of many orders with a fixed seed), the recorded search rank, and the number of technologies shared with the developer. The search rank SHALL be left out when no candidate of the dataset has one, and for a dataset with invented developers the output SHALL say that the rank is invented. A JSON report SHALL hold the same figures. Simple orders SHALL NOT change the improvement verdict, the recorded baseline or activation, and the same dataset SHALL always give the same figures.

#### Scenario: Scale of a result
- **WHEN** the active configuration is evaluated on `benchmark-v1`
- **THEN** the report shows its metrics and those of the random order, the search rank and the shared technologies

#### Scenario: No search rank
- **WHEN** no candidate of a dataset has a search rank
- **THEN** the report has no row for it

#### Scenario: Verdict unchanged
- **WHEN** a configuration improves on the baseline but is worse than the search rank
- **THEN** it is still reported as an improvement

### Requirement: Effect of each signal on a dataset
On request the evaluation command SHALL evaluate the first configuration once per signal with the weight of that signal set to 0, and print the difference of each metric and the number of developers for whom any metric changes. It SHALL name the signals that change no developer's metrics as signals the dataset cannot judge. It SHALL NOT store anything.

#### Scenario: Signal without effect
- **WHEN** the effect of each signal of `v2-deterministic` is asked for on a dataset where leaving out `issue_fit` changes no metric
- **THEN** the output names `issue_fit` as a signal this dataset cannot judge

#### Scenario: Signal that matters for one developer
- **WHEN** leaving out a signal changes the metrics of one of six developers
- **THEN** the output shows the difference and "1 of 6"
