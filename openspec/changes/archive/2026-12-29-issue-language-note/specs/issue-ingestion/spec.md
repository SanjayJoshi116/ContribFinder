## ADDED Requirements

### Requirement: Language of a repository's issues
With every fetch of a repository's issues the system SHALL store the language or script that many of its issue titles are written in, or none. A title counts for Japanese when it holds at least two kana characters, for Korean when it holds at least two Hangul characters, for Chinese when it holds at least two Han characters and does not count for Japanese or Korean, and for Cyrillic, Arabic, Hebrew, Greek, Devanagari or Thai script when it holds at least two of its letters. The value SHALL be the one with the most titles, when the repository has at least 5 stored issues and that one has at least 30% of their titles, and none otherwise. A failed fetch SHALL keep the stored value. It SHALL NOT be used by eligibility, scoring, reasons or the order of issues.

#### Scenario: Mostly Chinese
- **WHEN** 28 of 55 issue titles hold two or more Chinese characters
- **THEN** the stored value is Chinese

#### Scenario: Mixed title
- **WHEN** a title reads "修复 TypeScript build error"
- **THEN** it counts for Chinese

#### Scenario: Japanese title with Han characters
- **WHEN** a title holds Han characters and at least two kana
- **THEN** it counts for Japanese, not for Chinese

#### Scenario: Some titles only
- **WHEN** 12 of 82 titles are Chinese
- **THEN** no value is stored

#### Scenario: Single symbols
- **WHEN** titles hold a single Greek letter such as "λ calculus parser"
- **THEN** they do not count for Greek

#### Scenario: Few issues
- **WHEN** a repository has 4 issues and all are Chinese
- **THEN** no value is stored
