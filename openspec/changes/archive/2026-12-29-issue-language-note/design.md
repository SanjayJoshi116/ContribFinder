## Context

The rule was run on the local database on 2026-12-29: 199 projects have five or more open issues. 19 have at least 10% titles in another script. The shares:

| Share of titles | Projects |
|---|---|
| 47% to 100% | 11 |
| 30% to 46% | 3 (33%, 33%, 38%) |
| 10% to 29% | 5 (15%, 15%, 26%, 27%, 29%) |

18 of the 19 are Chinese and one is Cyrillic (15%). Of the pool, three projects pass the 30% limit (51%, 75%, 100%) and one stays below it (15%).

## Goals / Non-Goals

**Goals:** a true sentence before the click.

**Non-Goals:** detecting a language in Latin script, which needs a library and is unreliable for short titles.

## Decisions

**D1. Titles only.** Descriptions often hold templates and logs in English.

**D2. Two characters, not a share of the title.** Titles mix in English names, and Chinese needs few characters for much text. One character alone is usually a symbol.

**D3. 30% and five issues, as constants.** "Many" is the claim; the text does not say "most".

**D4. Stored on the repository when its issues are stored**, not computed on read: a page of 20 recommendations would otherwise read up to thousands of titles.

**D5. The API returns a code** (`chinese`, `cyrillic`, ...), and the frontend has the words, in a complete map, so a new code without words fails the type check.

## Risks / Trade-offs

- [Cyrillic, Arabic or Devanagari is used by several languages] → The text names the script.
- [It reads as a warning] → Neutral wording, no warning colour, no effect on the order.
