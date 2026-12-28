## 1. Backend

- [x] 1.1 The helper in `repositories/queries.py` (D1, D3, D4)
- [x] 1.2 `contributed` annotated in `_user_recommendations` and the saved list, and added to `RecommendationSerializer` and `SavedRepositorySerializer`
- [x] 1.3 Tests: every scenario of the delta except the texts; the list shape test gets the field; the two query count tests stay as they are

## 2. Frontend

- [x] 2.1 `npm run api:sync`; test data for recommendations and saved projects gets `contributed`
- [x] 2.2 The text on `RecommendationCard`, `RecommendationDetailPage` and `SavedPage`, with tests for shown and not shown (D5)

## 3. Checks and release

- [x] 3.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build
- [x] 3.2 Release housekeeping (CLAUDE.md §8); move the idea to "Shipped" in `ideas.md`
