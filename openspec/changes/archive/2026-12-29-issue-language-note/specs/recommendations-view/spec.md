## ADDED Requirements

### Requirement: Note on the language of the issues
Each recommendation, in the list and in the detail, SHALL include the stored language or script of the repository's issues, empty when there is none. When there is one, the card and the repository detail page SHALL say so in words, for example "Many issues are written in Chinese", or "Many issues are written in Cyrillic script" when only the script is known. Without one they SHALL say nothing, and SHALL NOT claim that the issues are in English.

#### Scenario: Chinese issues
- **WHEN** a recommended repository's stored value is Chinese
- **THEN** its card and its detail page say "Many issues are written in Chinese"

#### Scenario: No value
- **WHEN** a recommended repository has no stored value
- **THEN** neither page mentions a language
