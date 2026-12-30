## Context

`get_community_profile` reads `/community/profile`. Its `issue_template` is null for projects that use the template folder, and `files.contributing.html_url` is dropped. The "community" part of an analysis is refreshed every 168 hours. See proposal.md for the numbers.

## Goals / Non-Goals

**Goals:** two correct facts at no noticeable cost.

**Non-Goals:** finding an organization's shared templates, which would need the files of another repository.

## Decisions

**D1. List `.github/ISSUE_TEMPLATE` directly with `list_contents`.** It returns `[]` for a missing directory. Listing `.github` instead would show the folder but not whether it holds more than `config.yml`.

**D2. In the "community" part, not from the root listing.** The root listing belongs to the "dependencies" part, which can be refreshed at another time; one part should not write the facts of another.

**D3. `Repository.contributing_url`, checked when read.** The address ends in a link, so the client keeps it only when `urlsplit` gives the scheme `https` and the host `github.com`, and it fits the field. `has_contributing` stays, since the ranking reads it.

**D4. A separate field in the detail response, not in `openness`.** The page treats every entry of `openness` as a yes/no fact.

**D5. No benchmark run.** The configuration does not change and the benchmark holds its own stored facts, so its result is the same by construction. The baseline test confirms it.

## Risks / Trade-offs

- [Some scores rise by at most 0.005] → Intended: the fact was wrong before.
- [Lowercase folder names are not found] → GitHub documents the uppercase name; a miss leaves the answer as it is today.
