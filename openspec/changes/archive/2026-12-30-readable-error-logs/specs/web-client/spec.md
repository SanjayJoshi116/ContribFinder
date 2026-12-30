## ADDED Requirements

### Requirement: Error number shown
When the first load of a page or of a section behind the shared loading component fails with an unexpected server error that carries an error number, the SPA SHALL show that number next to the failure text. Other failures SHALL show no number.

#### Scenario: Page could not load
- **WHEN** the saved projects cannot be loaded because the server answers 500 with `details.error_id` `3f9a1c07`
- **THEN** the page says that they could not be loaded and shows "Error number: 3f9a1c07"

#### Scenario: Detail page
- **WHEN** a recommendation cannot be loaded for the same reason
- **THEN** the number is shown together with "Try again", and disappears when the retry succeeds

#### Scenario: Offline
- **WHEN** the same page cannot be loaded because no response arrives
- **THEN** no number is shown
