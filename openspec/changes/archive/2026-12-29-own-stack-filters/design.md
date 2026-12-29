## Context

The language filter takes GitHub's language names, ignoring case, but only those in the skill catalog ("Jupyter Notebook" is refused with a 400 error); the framework filter takes a catalog slug. The profile's language breakdown has GitHub's names, and the skills have slugs and a category. The profile page already loads both, on the page that also shows the recommendations. Filters live in the URL, and a value that is no option is still shown as selected.

## Goals / Non-Goals

**Goals:** a user finds their own stack in the filters.

**Non-Goals:**
- Links for libraries, databases and tools: there is no filter labeled for them.
- Hiding values without results: it needs counts from the API.

## Decisions

1. **Own languages come from the language breakdown, not from the language skills**: its names are the filter's values, while a skill such as SQL covers several GitHub languages. Only a language that is also a language skill of the user is offered, because the API refuses names outside the catalog. The first 8 by amount of code, as in the chart.
2. **Own frameworks are the skills of the category framework**, in the order the API gives (strongest evidence first), up to 8.
3. **Two option groups** in the native select, "In your profile" and "More". Until the profile is loaded, or without a match, only the fixed list is shown.
4. **The link sits in the opened skill**, sets only this one filter and moves to the recommendations heading. A language skill gets it only when its name is among the languages of the breakdown.

## Risks / Trade-offs

- [The filters are shown only with more than 20 recommendations] → An active filter is always shown, so a link from a skill can be cleared.
- [A filtered list can be empty] → The existing text for that offers to clear the filters.
