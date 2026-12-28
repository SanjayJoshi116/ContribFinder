"""How well merged pull requests match the languages they are evidence for (spec: skill-detection
"Contribution language measurement"). Reads public GitHub data and stores nothing; totals only, so
no login, repository or file name leaves ``measure``."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import PurePosixPath
from typing import Any

from django.conf import settings

from services.github.client import GitHubClient, PullRequestRef
from services.github.sync import SKIPPABLE

from .collectors import repo_language_skills
from .inputs import RepoInput

# Catalog skill → the file extensions of its GitHub languages. An extension may belong to several.
EXTENSIONS: dict[str, str] = {
    "assembly": "asm s nasm",
    "c": "c h",
    "clojure": "clj cljs cljc edn",
    "cpp": "cpp cc cxx c++ h hh hpp hxx ipp tpp inl",
    "crystal": "cr",
    "csharp": "cs csx",
    "css": "css",
    "cuda": "cu cuh",
    "dart": "dart",
    "docker": "dockerfile",
    "elixir": "ex exs",
    "elm": "elm",
    "erlang": "erl hrl",
    "fortran": "f f90 f95 f03 f08 for",
    "fsharp": "fs fsi fsx",
    "gdscript": "gd",
    "go": "go",
    "groovy": "groovy gradle gvy",
    "haskell": "hs lhs",
    "html": "html htm xhtml",
    "java": "java",
    "javascript": "js jsx mjs cjs",
    "julia": "jl",
    "jupyter": "ipynb",
    "kotlin": "kt kts",
    "lua": "lua",
    "matlab": "m",
    "nim": "nim nims nimble",
    "nix": "nix",
    "objective-c": "m h",
    "ocaml": "ml mli",
    "perl": "pl pm t",
    "php": "php phtml",
    "powershell": "ps1 psm1 psd1",
    "python": "py pyi pyw",
    "r": "r",
    "ruby": "rb rake gemspec",
    "rust": "rs",
    "sass": "scss sass",
    "scala": "scala sc sbt",
    "shell": "sh bash zsh ksh bats",
    "solidity": "sol",
    "sql": "sql pgsql plsql pls pkb pks",
    "svelte": "svelte",
    "swift": "swift",
    "terraform": "tf tfvars hcl",
    "typescript": "ts tsx mts cts",
    "vim": "vim",
    "vue": "vue",
    "webassembly": "wat wast",
    "zig": "zig",
}
# Lower-case names of files without a telling extension.
NAMES: dict[str, str] = {
    "dockerfile": "docker",
    "containerfile": "docker",
    "gemfile": "ruby",
    "rakefile": "ruby",
    "jenkinsfile": "groovy",
    ".bashrc": "shell",
    ".zshrc": "shell",
    ".vimrc": "vim",
}
_BY_EXTENSION: defaultdict[str, set[str]] = defaultdict(set)
for _skill, _listed in EXTENSIONS.items():
    for _suffix in _listed.split():
        _BY_EXTENSION[_suffix].add(_skill)

# Anything else after the last dot can be part of a name.
_PLAIN_EXTENSION = re.compile(r"[a-z0-9+_-]{1,10}")
UNKNOWN_SHOWN = 20
# The report's figures, in its order; also those that stay zero.
FIGURES = (
    "accounts_without_pull_requests",
    "accounts_cut_off",
    "pull_requests_read",
    "pull_requests_left_out",
    "pull_requests_not_touching",
    "pairs",
    "pairs_not_touched",
    "pairs_unclear",
)


def file_skills(path: str) -> set[str]:
    """The catalog skills whose language a file can belong to; empty when none is known."""
    name = PurePosixPath(path).name.lower()
    if name.startswith(("dockerfile.", "containerfile.")):
        return {"docker"}
    if skill := NAMES.get(name):
        return {skill}
    return set(_BY_EXTENSION.get(PurePosixPath(name).suffix[1:], ()))


def _extension(path: str) -> str:
    suffix = PurePosixPath(path).suffix[1:].lower()
    if not suffix:
        return "(none)"
    return suffix if _PLAIN_EXTENSION.fullmatch(suffix) else "(other)"


def measure(client: GitHubClient, logins: Sequence[str], limit: int) -> dict[str, Any]:
    """Totals over all logins. A rate limit, a refused token or an unreachable GitHub is raised:
    figures of some of the accounts would look complete."""
    totals: Counter[str] = Counter()
    unknown: Counter[str] = Counter()
    for login in logins:
        found, cut_off, _incomplete = client.search_merged_pull_requests(login, limit)
        totals["accounts_without_pull_requests"] += not found
        totals["accounts_cut_off"] += cut_off
        by_repository: defaultdict[str, list[PullRequestRef]] = defaultdict(list)
        for ref in found:
            by_repository[ref.repo_full_name.lower()].append(ref)
        for refs in by_repository.values():
            totals += _repository(client, login, refs, unknown)
    return {
        "accounts": len(logins),
        **{name: totals[name] for name in FIGURES},
        "unknown_extensions": dict(unknown.most_common(UNKNOWN_SHOWN)),
    }


def _repository(
    client: GitHubClient, login: str, refs: list[PullRequestRef], unknown: Counter[str]
) -> Counter[str]:
    """The figures of one account's pull requests to one repository."""
    totals: Counter[str] = Counter()
    try:
        repo = client.get_repository(refs[0].repo_full_name)
        if repo.is_fork or repo.owner_login.lower() == login.lower():
            return totals  # no contribution evidence, as in a sync
        languages = client.get_languages(repo.full_name)
    except SKIPPABLE:
        totals["pull_requests_left_out"] = len(refs)
        return totals
    # The rule of the evidence itself, so the measurement follows a change of it.
    credited = set(
        repo_language_skills(
            RepoInput(
                id=repo.github_id,
                full_name=repo.full_name,
                primary_language=repo.primary_language,
                languages=languages,
            ),
            settings.LANGUAGE_MIN_SHARE,
        )
    )
    if not credited:
        return totals
    touched: set[str] = set()
    for ref in refs:
        try:
            files, incomplete = client.list_pull_request_files(repo.full_name, ref.number)
        except SKIPPABLE:
            files, incomplete = [], True
        if incomplete:
            totals["pull_requests_left_out"] += 1
            continue
        totals["pull_requests_read"] += 1
        of_this = set()
        for path in files:
            skills = file_skills(path)
            of_this |= skills
            if not skills:
                unknown[_extension(path)] += 1
        totals["pull_requests_not_touching"] += not (of_this & credited)
        touched |= of_this
    missed = len(credited - touched)
    totals["pairs"] = len(credited)
    # A pull request that could not be read may have touched them.
    totals["pairs_unclear" if totals["pull_requests_left_out"] else "pairs_not_touched"] = missed
    return totals
