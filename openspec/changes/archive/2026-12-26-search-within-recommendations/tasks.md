## 1. Backend

- [x] 1.1 Add `q` to `RecommendationFilter`: `CharFilter` with `max_length=100` and a method. For each whitespace-separated word, require `full_name` or `description` `icontains`, or `Exists` of a matching `RepositoryTopic` (`Exists`, not a join, so rows are never duplicated). Add `help_text`
- [x] 1.2 Tests in `test_recommendations_api.py`: match by name, description and topic; case; two words that match in different fields; a word that is missing; `%` and `_` taken literally; blank `q` returns everything; over 100 characters is a 400; combined with `language`; rank order kept; a repository with several matching topics is listed once; another user's rows never returned; query count unchanged by page size

## 2. API types

- [x] 2.1 `npm run api:sync`; commit the schema and `schema.d.ts`

## 3. Frontend

- [x] 3.1 Add `q` to `FILTER_KEYS`, so the path, URL reading, `filtered` and Clear filters cover it
- [x] 3.2 Search box in the filter form: labelled "Search your matches", `type="search"`, `maxLength` 100, applied on submit (Enter or a Search button) through `update('q', …)`, trimmed. Uncontrolled and keyed by the URL value, so Clear filters and Back reset it
- [x] 3.3 With `q` active and no results, say that no recommended project matches and that search covers only the user's recommendations
- [x] 3.4 Tests in `recommendations.test.tsx`: submit puts `q` in the URL, resets the page and requests it; clearing the box removes it; Clear filters empties the box; `?q=` in the URL shows the box with 20 or fewer recommendations; the empty text; the detail page's way back keeps `q`

## 4. Checks and release

- [x] 4.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build
- [x] 4.2 Release housekeeping (CLAUDE.md §8), next patch version; move the idea to "Shipped" in `ideas.md`
