## Context

A keyword search is a job with the steps search, analysis and ranking. `query.normalize` refuses `/` and `:`, so that no word can become a GitHub qualifier. `prefilter(check_stars=False)`, `needs_analysis`, `analyze_batch` and `rank_stored` do the rest already.

## Goals / Non-Goals

**Goals:** one more kind of input for the same machinery.

**Non-Goals:** a new page, job type or endpoint.

## Decisions

**D1. The form of the text decides, not a second field.** `query.project(text)` returns `owner/name` or None and is asked before `normalize`. A keyword can never hold a slash, so stored searches stay clear without a type column. Host and path are read with `urlsplit`; the host must be `github.com` or `www.github.com`; owner and name must match GitHub's characters, and `.` and `..` are refused, because they become part of a request path.

**D2. The search step branches.** It asks `get_repository`, which follows renames, applies `prefilter` without the star check, and stores only a project that passes. Analysis and ranking then run unchanged with one project.

**D3. `KeywordSearch.outcome`**, empty for keywords. The search step writes the outcome of a project it rules out, and the ranking step writes the rest: result, `ineligible_reason` of the stored project, `unchecked` or `no_match`. A project ruled out early leaves the job's choice empty, so the other steps have nothing to do.

**D4. Stars are not a reason to refuse.** The limits exist because a search needs a cut. A named project has already been chosen by the user.

**D5. A dismissed project is reported as such**, because the results endpoint hides dismissed projects and an empty answer would be confusing.

**D6. The same cooldown.** A check costs up to about 12 requests, and one rule is easier to explain.

**D7. The name stays out of logs.** GitHub errors hold the request path. `log_failure` writes only the type of such an error; a test checks it for this lookup. A failed analysis logs the repository's id, not its name.

**D8. Room for the longer input.** `KeywordSearch.keyword` grows from 100 to 140 characters, GitHub's longest `owner/name`, and the start accepts up to 500 characters, since addresses are longer than what is stored. A keyword itself keeps its limit of 100.

**D9. Private repositories are refused in the GitHub client**, for every caller, not only here (owner decision). Without OAuth scopes GitHub never returns one. But stored repositories are shared, and `stored_match` offers them to other users, so a wider scope or a GitHub App's access must not be enough to leak one. The answer is "not found", as GitHub's own.

## Risks / Trade-offs

- [A private project of the user] → The app has no access, so it is `not_found`; the text says "public".
- [Users expect a verdict on the project] → The words speak of the profile and of ContribFinder's rules.
