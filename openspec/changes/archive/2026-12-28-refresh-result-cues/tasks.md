## 1. New recommendations, backend

- [x] 1.1 `Recommendation.first_recommended_at`, migration `recommendations.0007`, set on creation in `services/ranking/service.py` (D1)
- [x] 1.2 `is_new` annotated in `_user_recommendations` and added to `RecommendationSerializer` (list and detail) (D2)
- [x] 1.3 Tests: every scenario of the `recommendations-view` delta; the query count of the list stays independent of the page size

## 2. New recommendations, frontend

- [x] 2.1 `npm run api:sync`; test data gets `is_new`
- [x] 2.2 "New" on `RecommendationCard` and `RecommendationDetailPage`, with tests (D3)

## 3. Tab title

- [x] 3.1 The shared poll interval and polling in hidden tabs for the three pipeline statuses (D4)
- [x] 3.2 The title hook in `features/sync`, used by `AppShell` and `OnboardingPage` (D5, D6)
- [x] 3.3 Tests: every scenario of the `web-client` delta, with a faked `document.hidden`; the title and the module's mark are reset in `test/setup.ts`

## 4. Checks and release

- [x] 4.1 In parallel: backend `pytest`, `ruff check`, `ruff format --check`, `mypy`; frontend test, lint, format, typecheck, build
- [x] 4.2 By hand in a browser: refresh, switch tabs, see the title change to ready (done 2026-12-28, after archiving: by the owner)
- [x] 4.3 Release housekeeping (CLAUDE.md §8); move the two ideas to "Shipped" in `ideas.md`
