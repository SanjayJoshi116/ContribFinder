## Context

Open pull requests that close an issue are already noted from a sample read for other signals (`Repository.issue_pull_requests`). Comments are not read at all. Issues are refreshed every 6 hours per project. GitHub offers comments per issue and, newest first, for the whole repository.

## Goals / Non-Goals

**Goals:** warn before the click, at a small cost.

**Non-Goals:** completeness; judging whether the person still works on it; other languages than English.

## Decisions

**D1. One request per project, not per issue.** `GET /repos/{repo}/issues/comments?sort=created&direction=desc&per_page=100`. Per issue it would be about 57 requests for one user's 100 issues, in a job of its own. The page also holds comments on pull requests, so in busy projects it reaches back only days. Since offers are kept (D4), a refresh every 6 hours still collects them over time. Only the first read misses old ones.

**D2. Measured first.** Six issues with outside offers are known (falcon 1271, 1636 and 2810, InvenTree 7666, patroni 3828, django-ninja 1673). When one page per project finds fewer than four of them, the work stops and the owner decides between a one-time second page and leaving the idea out. Measured on 2026-12-29, before the phrases were narrowed (D6), 27 projects: four of the six (not falcon 1636 and InvenTree 7666, whose offers are older than the page), and offers on three more recommended issues that were not known. 59 issues have an offer in all. In most projects the page reaches back more than two weeks, in the four busiest only two or three days, which a refresh every 6 hours still covers.

**D3. Left out when nothing changed.** A comment changes an issue's update time, which the listing just returned. So the request is only made when an open issue with comments was updated after `issues_synced_at`.

**D4. Stored on the repository** as `issue_offers`, issue number to time, like `issue_pull_requests` and for the same reason: issue rows are replaced. New dates replace older ones, numbers that are not stored issues are removed.

**D5. The parser is a pure function** in `services/issues/`, called by the client, which returns only number and time. The request uses `store=False`, so no comment lands in the cache. That gives up free unchanged answers; D3 makes up for it.

**D6. Phrases in the first person only.** "You can take this" is not an offer, nor is a question for help ("How can I fix this?") or a workaround ("I can fix this by downgrading"). Quoted lines and code are removed before.

## Risks / Trade-offs

- [An offer from months ago scares the user off] → The date is shown, and the sentence states only what happened.
- [A phrase in another sense, "I'll open a PR for the docs instead"] → Rare; the user reads the issue before starting anyway.
- [A deleted comment stays noted] → Until the issue is closed. Accepted.
- [More requests] → `github_usage_report` before and after the release.
