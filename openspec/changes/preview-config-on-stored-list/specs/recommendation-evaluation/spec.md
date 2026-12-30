## ADDED Requirements

### Requirement: Preview of a configuration on a stored list
A management command SHALL rank the stored candidates of one user with two scoring configurations and print how the resulting recommendation lists differ. The new configuration SHALL be a stored version or a JSON file, the other one a stored version, by default the active one; both SHALL pass the validation of the evaluation command. The ranking SHALL use what a generation uses: the stored profile, candidates and issues, the user's dismissals, each configuration's minimum score and the configured number of recommendations.

The output SHALL give the number of projects per match label for both lists, the projects that enter and leave, those whose match label changes, and those that move by five places or more, each with both places and the signal whose contribution changed most. It SHALL say that this is one user's list and that only the evaluation decides whether a configuration is an improvement. It SHALL say when a background job of the user is active, because the result may then mix two states. With a JSON output option it SHALL also write the comparison to a file. The output SHALL NOT contain the user's login or profile data. The command SHALL change no stored data and SHALL make no GitHub request.

An unknown version, an invalid file, an unknown user or a user without a profile SHALL end the command with an error before any ranking.

#### Scenario: New configuration from a file
- **WHEN** the owner previews a configuration file for a user with 40 recommendations
- **THEN** the projects that enter, leave and move are printed with the signal that changed most, and no stored row changes

#### Scenario: Same configuration
- **WHEN** the active configuration is previewed against itself
- **THEN** the output says that the lists are equal

#### Scenario: Same list as a generation
- **WHEN** nothing has changed since the user's last generation
- **THEN** the list for the active configuration has the projects of the stored recommendations in the same order

#### Scenario: Moved by others
- **WHEN** a project falls by six places although no signal contributes a different amount to its score
- **THEN** the output says that it was moved by other projects

#### Scenario: No profile
- **WHEN** the given user has no analyzed profile
- **THEN** the command ends with an error and prints no comparison
