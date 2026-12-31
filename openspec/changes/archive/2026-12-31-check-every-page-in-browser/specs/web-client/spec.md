## ADDED Requirements

### Requirement: Browser tests fail on problems of the page
Every browser test SHALL fail, naming the problem, when during it any page or tab reports an uncaught error, writes an error to the console, gets an answer with an error status, or cannot load a file or address of the app. Two things SHALL NOT count: HTTP 401, which is the normal answer for a visitor who is not signed in, and requests the browser cancelled because the page was left. A test SHALL be able to expect a problem it causes on purpose without switching the check off for others. Tests SHALL prove that a policy violation and an uncaught error are noticed.

#### Scenario: Error in the background
- **WHEN** a request in the background is answered with HTTP 500 and the text the test looks for still appears
- **THEN** the test fails and names the address and the status

#### Scenario: Uncaught error
- **WHEN** a page throws an error that nothing catches
- **THEN** the test fails and shows its message

#### Scenario: Expected problem
- **WHEN** a test opens a recommendation that does not exist and expects its 404
- **THEN** the test passes, and any other problem in it still fails it

### Requirement: Every page gets the same checks
A browser test SHALL open every page of the app with seeded data, in a wide (1280 px) and a phone-sized (375 px) window, with light and with dark colors, and SHALL fail when the page can be scrolled sideways, does not have exactly one main heading, or has a finding of the automatic accessibility check. A test SHALL fail when a page of the app is missing from the list of checked pages.

#### Scenario: Too wide on a phone
- **WHEN** a change makes a page wider than a window of 375 px
- **THEN** the test of that page fails

#### Scenario: Contrast only in dark colors
- **WHEN** a text is readable with light colors but has too little contrast with dark ones
- **THEN** the test of that page fails and names the element

#### Scenario: New page
- **WHEN** a page is added to the router and not to the list of checked pages
- **THEN** a test fails and names its path

### Requirement: Readable and reachable content
Text SHALL have the contrast that WCAG 2 level AA asks for, with light and with dark colors. A link inside a sentence SHALL be recognizable without its color. Content that is hidden from screen readers SHALL NOT receive the keyboard focus.

#### Scenario: Language chart
- **WHEN** a user moves through the dashboard with the Tab key
- **THEN** the focus never lands on the language chart, and its values can be read in the list below it

#### Scenario: Dangerous button in dark colors
- **WHEN** the account page is shown with dark colors
- **THEN** the texts of "Disconnect GitHub", "Delete GitHub data" and "Delete account" have a contrast of at least 4.5 to 1
