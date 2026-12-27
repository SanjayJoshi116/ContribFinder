# sample-page Specification

## Purpose

Shows visitors what ContribFinder produces before they sign in, with a made-up developer and made-up projects.
## Requirements
### Requirement: Public sample page
The SPA SHALL provide a page at `/sample` that works without signing in and makes no request for sample data. It SHALL show the made-up developer's description and skills, and matches with name, match label, technologies and reasons, with the same words and components as real recommendations. It SHALL show no score or percentage. The sign-in page SHALL link to it, and it SHALL offer sign-in with GitHub.

#### Scenario: Visitor opens the sample
- **WHEN** a signed-out visitor follows "See a sample" on the sign-in page
- **THEN** the sample developer and their matches with reasons are shown, without a sign-in

#### Scenario: From the sample to sign-in
- **WHEN** the visitor uses the sign-in button on the sample page
- **THEN** sign-in with GitHub starts

#### Scenario: Different strengths
- **WHEN** the sample is shown
- **THEN** its matches include at least one strong, one good and one partial match

### Requirement: Clearly a sample
The page SHALL say in its heading and before the matches that the developer and the projects are made up. It SHALL NOT link to the projects on GitHub, SHALL NOT offer save, dismiss or feedback, and SHALL NOT show data of a real person.

#### Scenario: No action on sample projects
- **WHEN** a visitor reads a sample match
- **THEN** it has no link to GitHub and no save or dismiss control, and the page says that the project is made up

### Requirement: Sample produced by the ranking code
The sample's content SHALL be generated from an invented benchmark persona by the ranking and explanation stages that real recommendations use, with a named scoring configuration, and SHALL be committed with the frontend. The generator SHALL refuse a developer who is not an invented persona. The test suite SHALL fail when the committed file differs from what the code generates, and SHALL say how to rewrite it.

#### Scenario: Reason text changed
- **WHEN** a change alters the wording of a reason that the sample shows and the file is not rewritten
- **THEN** a test fails and names the command to run

#### Scenario: Real developer refused
- **WHEN** the generator is asked for a judged real developer
- **THEN** it stops with an error and writes nothing
