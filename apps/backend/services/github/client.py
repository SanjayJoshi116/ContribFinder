"""GitHub REST client used by the sync layer (design D3).

A user's token comes from ``credentials`` (``GitHubClient.for_user``), which decrypts and renews
it. The client handles pagination, ETag conditional requests (cached in the Django cache),
rate-limit detection and error mapping, and returns normalized dataclasses instead of raw GitHub
JSON. The ETag cache only saves requests: when it errors, requests go out unconditionally
(performance-cleanup D1).
"""

from __future__ import annotations

import base64
import codecs
import functools
import hashlib
import logging
import time
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote, urlencode, urlsplit

import httpx
from django.conf import settings
from django.core.cache import cache
from django.db import DatabaseError

from accounts.models import User
from core.backoff import Backoff
from services.issues.mentions import closed_issues
from services.issues.offers import is_offer

from .credentials import usable_credential
from .errors import (
    API_VERSION,
    GitHubAuthError,
    GitHubClientError,
    GitHubConflict,
    GitHubForbidden,
    GitHubGone,
    GitHubInvalidResponse,
    GitHubNotFound,
    GitHubRateLimited,
    GitHubResponseTooLarge,
    GitHubTransientError,
    error_for_response,
)
from .oauth import has_app_credentials
from .text import parse_json, storable
from .usage import GitHubUsage

logger = logging.getLogger(__name__)
_cache_backoff = Backoff("GITHUB_CACHE_BACKOFF_SECONDS", "GitHub response cache", logger)

JSON = "application/vnd.github+json"
RAW = "application/vnd.github.raw+json"
PER_PAGE = 100
# GitHub serves at most 3 pages (300 events of the past 30 days) of a user's public events.
EVENTS_MAX_PAGES = 3
PULL_FILES_MAX_PAGES = 3
LABELS_MAX_PAGES = 3
GUIDE_URL_MAX_LENGTH = 500
# How GitHub marks a repository's own team on a pull request, and how many merged pull requests in
# the sample still make somebody an occasional contributor.
TEAM = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
OCCASIONAL_MERGES = 2
REDIRECTS = (301, 302, 307, 308)
# Renames and transfers redirect once; more hops than this is a loop.
MAX_REDIRECTS = 3
SYMLINK_MODE = "120000"  # of a git tree entry
# Read past a README limit, so that what is left after dropping a character cut in half (at most
# 3 bytes) is still above the limit and callers see that the README was longer.
CUT_MARGIN = 4
# ETag cache scope for public repository data, shared by every client (Phase 4).
PUBLIC_SCOPE = "public"


def parse_dt(value: str | None) -> datetime | None:
    """A GitHub ISO 8601 time (also as stored in job metadata), or None."""
    return datetime.fromisoformat(value) if value else None


@dataclass(frozen=True)
class GitHubUser:
    github_id: int
    login: str
    name: str
    bio: str
    avatar_url: str
    public_repos: int
    created_at: datetime | None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> GitHubUser:
        return cls(
            github_id=int(data["id"]),
            login=str(data["login"]),
            name=data.get("name") or "",
            bio=data.get("bio") or "",
            avatar_url=data.get("avatar_url") or "",
            public_repos=int(data.get("public_repos") or 0),
            created_at=parse_dt(data.get("created_at")),
        )


@dataclass(frozen=True)
class GitHubRepo:
    github_id: int
    owner_login: str
    name: str
    full_name: str
    description: str
    html_url: str
    default_branch: str
    stars: int
    forks: int
    open_issues: int
    primary_language: str
    license_spdx: str
    is_fork: bool
    is_archived: bool
    created_at: datetime | None
    updated_at: datetime | None
    pushed_at: datetime | None
    topics: tuple[str, ...]

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> GitHubRepo:
        license_info = data.get("license") or {}
        return cls(
            github_id=int(data["id"]),
            owner_login=str(data["owner"]["login"]),
            name=str(data["name"]),
            full_name=str(data["full_name"]),
            description=data.get("description") or "",
            html_url=str(data["html_url"]),
            default_branch=data.get("default_branch") or "",
            stars=int(data.get("stargazers_count") or 0),
            forks=int(data.get("forks_count") or 0),
            open_issues=int(data.get("open_issues_count") or 0),
            primary_language=data.get("language") or "",
            license_spdx=license_info.get("spdx_id") or "",
            is_fork=bool(data.get("fork")),
            is_archived=bool(data.get("archived")),
            created_at=parse_dt(data.get("created_at")),
            updated_at=parse_dt(data.get("updated_at")),
            pushed_at=parse_dt(data.get("pushed_at")),
            topics=tuple(data.get("topics") or ()),
        )


@dataclass(frozen=True)
class ContentEntry:
    """An entry of a repository directory listing."""

    name: str
    type: str  # "file", "dir", "symlink" or "submodule"
    size: int


@dataclass(frozen=True)
class RepositoryFile:
    """A regular file anywhere in a repository."""

    path: str
    size: int


@dataclass(frozen=True)
class PullRequestRef:
    """A merged pull request the user authored in a repository they do not own."""

    repo_full_name: str
    merged_at: datetime | None
    number: int


@dataclass(frozen=True)
class PushRef:
    """A public push by the user to a repository they do not own."""

    repo_full_name: str
    created_at: datetime | None


@dataclass(frozen=True)
class CommunityProfile:
    """Presence of community files (``/community/profile``)."""

    has_contributing: bool
    has_code_of_conduct: bool
    has_issue_template: bool
    has_pull_request_template: bool
    contributing_url: str = ""  # on github.com, or empty


@dataclass(frozen=True)
class PullSample:
    """Pull request counts over a window, from one page of recently updated PRs.
    ``capped`` is True when the page was full and older PRs in the window may be missing.
    ``occasional_mergers``: how many people outside the team, with few merged PRs in the page, had
    one merged in the window. ``issue_mentions``: issue number → last update of the open PRs that
    say they close it. No text and no account leaves the client."""

    opened: int
    merged: int
    capped: bool
    occasional_mergers: int
    issue_mentions: dict[int, datetime]


@dataclass(frozen=True)
class IssueData:
    """An open issue (never a pull request) of a repository, as GitHub sent it."""

    github_id: int
    number: int
    title: str
    body: str
    labels: tuple[str, ...]
    state: str
    is_locked: bool
    has_assignee: bool
    comments: int
    html_url: str
    created_at: datetime | None
    updated_at: datetime | None
    type_name: str = ""  # GitHub's issue type, "" when the issue has none
    opened_by_project: bool | None = None  # None when GitHub does not say

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> IssueData:
        association = data.get("author_association")
        return cls(
            github_id=int(data["id"]),
            number=int(data["number"]),
            title=str(data.get("title") or ""),
            body=data.get("body") or "",
            labels=tuple(
                str(label.get("name", "")) if isinstance(label, dict) else str(label)
                for label in data.get("labels") or ()
            ),
            state=str(data.get("state") or "open"),
            is_locked=bool(data.get("locked")),
            has_assignee=bool(data.get("assignee") or data.get("assignees")),
            comments=int(data.get("comments") or 0),
            html_url=str(data["html_url"]),
            created_at=parse_dt(data.get("created_at")),
            updated_at=parse_dt(data.get("updated_at")),
            type_name=str((data.get("type") or {}).get("name") or ""),
            opened_by_project=association in TEAM if association else None,
        )


@dataclass(frozen=True)
class IssuePage:
    issues: list[IssueData]
    truncated: bool


# Repository rows are shared by all users, so a private one is refused here, for every caller, even
# when a token may read it (``GITHUB_OAUTH_SCOPES``, a GitHub App's access).
# An answer without the field is an invalid response (``KeyError``), never taken as public.
def _public_repos(items: Iterable[dict[str, Any]]) -> list[GitHubRepo]:
    return [GitHubRepo.from_api(item) for item in items if not item["private"]]


def _public_repo(data: dict[str, Any]) -> GitHubRepo:
    """The repository; a private one is answered as GitHub does without access."""
    if data["private"]:
        raise GitHubNotFound("The repository is private")
    return GitHubRepo.from_api(data)


def _repo_from_api_url(url: str) -> str:
    """``https://api.github.com/repos/owner/name`` → ``owner/name``."""
    return "/".join(httpx.URL(url).path.split("/")[2:4])


@dataclass(frozen=True)
class Page:
    """Result of a paginated listing; ``truncated`` is True when the page cap stopped it,
    ``incomplete`` when GitHub's search timed out and answered with what it had."""

    items: list[dict[str, Any]]
    truncated: bool
    incomplete: bool = False


@dataclass(frozen=True)
class _Response:
    """A GitHub answer. ``text`` is the raw body (what the ETag cache keeps); callers read
    ``content`` or ``json()``, which are storable (spec "Stored GitHub text")."""

    status: int
    text: str
    link: str

    @property
    def content(self) -> str:
        return storable(self.text)

    def json(self) -> Any:
        return parse_json(self.text)


def _parses_response[**P, R](method: Callable[P, R]) -> Callable[P, R]:
    """Public API methods: a body that is not the JSON the method reads raises
    ``GitHubInvalidResponse``, so callers never see a bare ``KeyError`` or ``ValueError``
    from GitHub data and can tell a bad response from a bug in their own code."""

    @functools.wraps(method)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return method(*args, **kwargs)
        except (KeyError, ValueError, TypeError, IndexError, AttributeError) as exc:
            raise GitHubInvalidResponse(
                f"{method.__name__}: unexpected response ({type(exc).__name__})"
            ) from None

    return wrapper


class GitHubClient:
    def __init__(
        self, token: str | None = None, *, cache_scope: str, auth_header: str | None = None
    ) -> None:
        if (token is None) == (auth_header is None):
            raise ValueError("Pass exactly one of token or auth_header")
        self._auth = auth_header or f"Bearer {token}"
        self._token = token
        # Set by ``for_user``: whose token to renew when GitHub refuses it (``_get``).
        self._user_id: int | None = None
        self._usage = GitHubUsage()  # nobody reads it unless ``for_user`` was given a shared one
        self._scope = cache_scope
        # (user pk, cache generation) for a client writing to its user's own cache scope: set by
        # ``for_user``, checked after every cache write (``_still_current``, SVC-16).
        self._owner: tuple[int, int] | None = None
        self._http = httpx.Client(
            base_url=settings.GITHUB_API_BASE_URL,
            timeout=settings.GITHUB_HTTP_TIMEOUT,
            headers={"X-GitHub-Api-Version": API_VERSION, "User-Agent": "ContribFinder"},
        )

    @classmethod
    def for_user(
        cls, user: User, *, cache_scope: str | None = None, usage: GitHubUsage | None = None
    ) -> GitHubClient:
        """Build a client with the user's token, renewed when it is about to expire. Raises
        GitHubAuthError if the user has no connected GitHub account or must sign in again.

        ``cache_scope`` defaults to the user; pass ``PUBLIC_SCOPE`` for public repository
        endpoints so their ETags are shared with other users and the app client. ``usage`` counts
        the requests of every client it is given to."""
        credential = usable_credential(user.pk)
        own_scope = str(user.pk)
        client = cls(credential.token, cache_scope=cache_scope or own_scope)
        client._user_id = user.pk
        if usage is not None:
            client._usage = usage
        if client._scope == own_scope:
            client._owner = (user.pk, credential.cache_generation)
        return client

    @classmethod
    def for_app(cls) -> GitHubClient:
        """Client authenticated with the OAuth app's client credentials, for public data that
        belongs to no user (background repository refresh). Raises GitHubAuthError when the
        credentials are not configured."""
        if not has_app_credentials():
            raise GitHubAuthError("GitHub client credentials are not configured")
        client_id, secret = settings.GITHUB_CLIENT_ID, settings.GITHUB_CLIENT_SECRET
        basic = base64.b64encode(f"{client_id}:{secret}".encode()).decode()
        return cls(auth_header=f"Basic {basic}", cache_scope=PUBLIC_SCOPE)

    def __repr__(self) -> str:
        return f"<GitHubClient scope={self._scope}>"

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> GitHubClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # --- public API -----------------------------------------------------------

    @_parses_response
    def get_authenticated_user(self) -> GitHubUser:
        return GitHubUser.from_api(self._get("/user").json())

    @_parses_response
    def list_owned_repositories(self, login: str) -> tuple[list[GitHubRepo], bool]:
        page = self._paginate(f"/users/{login}/repos", {"type": "owner", "sort": "pushed"})
        return _public_repos(page.items), page.truncated

    @_parses_response
    def get_languages(self, full_name: str) -> dict[str, int]:
        data = self._get(f"/repos/{full_name}/languages").json()
        return {str(lang): int(count) for lang, count in data.items()}

    @_parses_response
    def get_profile_readme(self, login: str) -> str | None:
        return self.get_readme(f"{login}/{login}")

    @_parses_response
    def get_repository(self, full_name: str) -> GitHubRepo:
        return _public_repo(self._get(f"/repos/{full_name}").json())

    @_parses_response
    def get_repository_by_id(self, github_id: int) -> GitHubRepo:
        """The repository with this GitHub ID under its current name (renames, transfers)."""
        return _public_repo(self._get(f"/repositories/{int(github_id)}").json())

    def list_root_contents(self, full_name: str) -> list[ContentEntry]:
        """Top-level entries of the default branch; ``[]`` for an empty repository."""
        return self.list_contents(full_name, "")

    @_parses_response
    def list_contents(self, full_name: str, path: str) -> list[ContentEntry]:
        """Entries of a directory of the default branch (``""`` = root); ``[]`` when it does
        not exist or ``path`` is a file."""
        try:
            data = self._get(f"/repos/{full_name}/contents/{quote(path)}").json()
        except GitHubNotFound:
            return []
        if not isinstance(data, list):
            return []
        return [
            ContentEntry(str(e.get("name", "")), str(e.get("type", "")), int(e.get("size") or 0))
            for e in data
        ]

    @_parses_response
    def list_files(self, full_name: str) -> list[RepositoryFile] | None:
        """Every regular file of the default branch (no symlinks or submodules), or None when
        GitHub cut the list off."""
        try:
            data = self._get(f"/repos/{full_name}/git/trees/HEAD?recursive=1").json()
        except GitHubConflict:
            return []  # an empty repository
        if data.get("truncated"):
            return None
        return [
            RepositoryFile(str(entry["path"]), int(entry.get("size") or 0))
            for entry in data["tree"]
            if entry.get("type") == "blob" and entry.get("mode") != SYMLINK_MODE
        ]

    @_parses_response
    def get_file(self, full_name: str, path: str) -> str:
        return self._get(f"/repos/{full_name}/contents/{quote(path)}", accept=RAW).content

    @_parses_response
    def search_merged_pull_requests(
        self, login: str, limit: int | None = None
    ) -> tuple[list[PullRequestRef], bool, bool]:
        """Public merged PRs authored by ``login`` in repositories it does not own, most
        recently updated first, at most ``limit`` (default ``GITHUB_CONTRIB_MAX_PRS``); whether
        any are missing; and whether that is because GitHub's search timed out. Raises
        GitHubValidationError (422) when GitHub refuses to search the user."""
        query = f"type:pr author:{login} is:merged is:public -user:{login}"
        limit = limit or settings.GITHUB_CONTRIB_MAX_PRS
        page = self._paginate(
            "/search/issues",
            {"q": query, "sort": "updated", "order": "desc"},
            items_key="items",
            max_pages=max(1, -(-limit // PER_PAGE)),
        )
        refs = [
            PullRequestRef(
                repo_full_name=_repo_from_api_url(str(item["repository_url"])),
                merged_at=parse_dt((item.get("pull_request") or {}).get("merged_at")),
                number=int(item.get("number") or 0),
            )
            for item in page.items[:limit]
        ]
        cut_off = page.truncated or page.incomplete or len(page.items) > limit
        return refs, cut_off, page.incomplete

    @_parses_response
    def list_pull_request_files(self, full_name: str, number: int) -> tuple[list[str], bool]:
        """Paths of the files a pull request changed, and whether the list was cut off."""
        page = self._paginate(
            f"/repos/{full_name}/pulls/{number}/files",
            {},
            max_pages=PULL_FILES_MAX_PAGES,
            store=False,  # file names and patches are never kept
        )
        return [str(item["filename"]) for item in page.items], page.truncated

    @_parses_response
    def list_public_pushes(self, login: str) -> list[PushRef]:
        """Recent public pushes by ``login`` to repositories it does not own."""
        page = self._paginate(f"/users/{login}/events/public", {}, max_pages=EVENTS_MAX_PAGES)
        pushes = []
        for event in page.items:
            repo = str((event.get("repo") or {}).get("name", ""))
            owner = repo.split("/", 1)[0]
            if event.get("type") == "PushEvent" and repo and owner.lower() != login.lower():
                pushes.append(PushRef(repo, parse_dt(event.get("created_at"))))
        return pushes

    # --- candidate repositories (Phase 4) -------------------------------------------

    @_parses_response
    def search_repositories(self, query: str, limit: int) -> tuple[list[GitHubRepo], bool]:
        """First page (best match) of a repository search, at most ``limit`` (≤ 100) results,
        and whether GitHub's search timed out, so that some may be missing.
        Raises GitHubValidationError (422) for a query GitHub rejects."""
        params = urlencode({"q": query, "per_page": min(limit, PER_PAGE)})
        data = self._get(f"/search/repositories?{params}").json()
        found = _public_repos(data.get("items", [])[:limit])
        return found, bool(data.get("incomplete_results"))

    @_parses_response
    def get_readme(self, full_name: str) -> str | None:
        """The raw README, None without one. A README above ``REPO_README_MAX_BYTES`` comes cut
        a few bytes past that size: callers store only the limit."""
        try:
            return self._get(
                f"/repos/{full_name}/readme",
                accept=RAW,
                cut=settings.REPO_README_MAX_BYTES + CUT_MARGIN,
            ).content
        except GitHubNotFound:
            return None

    @_parses_response
    def get_community_profile(self, full_name: str) -> CommunityProfile:
        try:
            files = self._get(f"/repos/{full_name}/community/profile").json().get("files") or {}
        except GitHubNotFound:
            files = {}
        return CommunityProfile(
            has_contributing=bool(files.get("contributing")),
            has_code_of_conduct=bool(
                files.get("code_of_conduct_file") or files.get("code_of_conduct")
            ),
            has_issue_template=bool(files.get("issue_template")),
            has_pull_request_template=bool(files.get("pull_request_template")),
            contributing_url=_guide_url(files.get("contributing")),
        )

    @_parses_response
    def list_label_names(self, full_name: str) -> list[str]:
        page = self._paginate(f"/repos/{full_name}/labels", {}, max_pages=LABELS_MAX_PAGES)
        return [str(label.get("name", "")) for label in page.items]

    @_parses_response
    def list_open_issues(self, full_name: str, *, label: str | None = None) -> IssuePage:
        """Open issues, most recently updated first, up to ``ISSUES_MAX_PAGES`` pages. With
        ``label``, only issues carrying it, one page (GitHub's ``labels=a,b`` requires every
        label, so each entry label is its own request). Pull requests (which the issues listing
        includes) are dropped. A repository with issues disabled (410) has none."""
        params = {"state": "open", "sort": "updated", "direction": "desc"}
        if label is not None:
            params["labels"] = label
        try:
            page = self._paginate(
                f"/repos/{full_name}/issues",
                params,
                max_pages=settings.ISSUES_MAX_PAGES if label is None else 1,
            )
        except GitHubGone:
            return IssuePage(issues=[], truncated=False)
        issues = [IssueData.from_api(item) for item in page.items if "pull_request" not in item]
        return IssuePage(issues=issues, truncated=page.truncated)

    @_parses_response
    def list_issue_offers(self, full_name: str) -> dict[int, datetime]:
        """Issue number → newest offer to work on it, from the page of newest comments. Also
        holds pull request numbers. Comments of the project's own people and of bots do not
        count; texts and authors are never kept."""
        try:
            page = self._paginate(
                f"/repos/{full_name}/issues/comments",
                {"sort": "created", "direction": "desc"},
                max_pages=1,
                store=False,
            )
        except GitHubGone:
            return {}
        offers: dict[int, datetime] = {}
        for comment in page.items:
            outside = comment.get("author_association") not in TEAM
            if not outside or (comment.get("user") or {}).get("type") == "Bot":
                continue
            created = parse_dt(comment.get("created_at"))
            if created is None or not is_offer(comment.get("body") or ""):
                continue
            number = int(str(comment["issue_url"]).rsplit("/", 1)[1])
            offers[number] = max(created, offers.get(number, created))
        return offers

    @_parses_response
    def count_commits_since(self, full_name: str, since: datetime) -> int:
        """Default-branch commits since ``since`` (truncated to the UTC day, so the URL and
        its ETag are stable within a day). An empty repository (409) has 0."""
        day = since.astimezone(UTC).strftime("%Y-%m-%dT00:00:00Z")
        try:
            response = self._get(
                f"/repos/{full_name}/commits?{urlencode({'since': day, 'per_page': 1})}"
            )
        except GitHubConflict:
            return 0
        return _count_from_single_item_page(response)

    @_parses_response
    def count_contributors(self, full_name: str) -> int | None:
        """Contributors (anonymous included), or None when GitHub will not list them (403 for
        very large repositories)."""
        try:
            response = self._get(
                f"/repos/{full_name}/contributors?{urlencode({'per_page': 1, 'anon': 1})}"
            )
        except GitHubForbidden:
            return None
        if response.status == 204:  # empty repository
            return 0
        return _count_from_single_item_page(response)

    @_parses_response
    def recent_pull_requests(self, full_name: str, since: datetime) -> PullSample:
        params = urlencode(
            {"state": "all", "sort": "updated", "direction": "desc", "per_page": PER_PAGE}
        )
        # Texts and authors of pull requests are never stored, the ETag cache included.
        response = self._get(f"/repos/{full_name}/pulls?{params}", store=False)
        items: list[dict[str, Any]] = response.json()
        opened = merged = 0
        mentions: dict[int, datetime] = {}
        for pr in items:
            created, merged_at = parse_dt(pr.get("created_at")), parse_dt(pr.get("merged_at"))
            opened += bool(created and created >= since)
            merged += bool(merged_at and merged_at >= since)
            updated = parse_dt(pr.get("updated_at"))
            if pr.get("state") == "open" and updated:
                title, body = str(pr.get("title") or ""), str(pr.get("body") or "")
                for number in closed_issues(title, body, full_name):
                    mentions[number] = max(updated, mentions.get(number, updated))
        oldest = parse_dt(items[-1].get("updated_at")) if items else None
        capped = len(items) >= PER_PAGE and oldest is not None and oldest >= since
        return PullSample(
            opened=opened,
            merged=merged,
            capped=capped,
            occasional_mergers=_occasional_mergers(items, since),
            issue_mentions=mentions,
        )

    @_parses_response
    def get_latest_release_date(self, full_name: str) -> datetime | None:
        try:
            data = self._get(f"/repos/{full_name}/releases/latest").json()
        except GitHubNotFound:
            return None
        return parse_dt(data.get("published_at") or data.get("created_at"))

    @_parses_response
    def list_api_versions(self) -> list[str]:
        """The REST API versions GitHub supports."""
        return [str(version) for version in self._get("/versions").json()]

    # --- transport ------------------------------------------------------------

    def _paginate(
        self,
        path: str,
        params: dict[str, str],
        *,
        items_key: str | None = None,
        max_pages: int | None = None,
        store: bool = True,
    ) -> Page:
        """Follow ``Link: rel="next"`` up to ``max_pages`` (never more than
        ``GITHUB_MAX_PAGES``). ``items_key`` selects the list in object responses (search).
        ``store``: see ``_get``."""
        limit = min(max_pages or settings.GITHUB_MAX_PAGES, settings.GITHUB_MAX_PAGES)
        url: str | None = f"{path}?{urlencode({**params, 'per_page': PER_PAGE})}"
        items: list[dict[str, Any]] = []
        incomplete = False
        pages = 0
        while url is not None:
            if pages >= limit:
                return Page(items=items, truncated=True, incomplete=incomplete)
            response = self._get(url, store=store)
            data = response.json()
            items.extend(data[items_key] if items_key else data)
            incomplete |= bool(items_key and data.get("incomplete_results"))
            pages += 1
            url = _link(response.link, "next")
        return Page(items=items, truncated=False, incomplete=incomplete)

    def _cache_key(self, url: str, accept: str, cut: int | None) -> str:
        # A body cut at one size is never reused after the limit changes, nor a body of one API
        # version for another.
        parts = f"{API_VERSION} {accept} {url}" + ("" if cut is None else f" {cut}")
        digest = hashlib.sha256(parts.encode()).hexdigest()
        return f"github:etag:{self._scope}:{digest}"

    def _get(
        self, url: str, *, accept: str = JSON, cut: int | None = None, store: bool = True
    ) -> _Response:
        """GET ``url``. With ``cut``, a body above that many bytes is cut there; without, one
        above ``GITHUB_MAX_RESPONSE_BYTES`` raises ``GitHubResponseTooLarge``. Without ``store``
        the answer never enters the ETag cache."""
        key = self._cache_key(url, accept, cut)
        cached: dict[str, Any] | None = _cached(cache.get, key) if store else None
        headers = {"Accept": accept, "Authorization": self._auth}
        if cached:
            headers["If-None-Match"] = cached["etag"]

        path = httpx.URL(url).path
        response = self._send(url, headers, path, cut)
        if response.status_code == 401 and self._user_id is not None:
            # Another job may have renewed the token, which ends the old one: ask once more
            # with the current one. Raises GitHubAuthError when there is no other.
            self._token = usable_credential(self._user_id, refused=self._token).token
            self._auth = headers["Authorization"] = f"Bearer {self._token}"
            response = self._send(url, headers, path, cut)

        if response.status_code == 304 and cached:
            # Confirmed unchanged: keep the entry for another lifetime.
            _cached(cache.touch, key, settings.GITHUB_ETAG_TTL)
            return _Response(status=200, text=cached["body"], link=cached.get("link", ""))
        if response.status_code == 204:
            return _Response(status=204, text="", link="")
        if response.status_code == 200:
            result = _Response(200, response.text, response.headers.get("Link", ""))
            # A body above the cap is served but not cached: Redis also holds the broker (GHS-8).
            etag = response.headers.get("ETag")
            if store and etag and len(response.content) <= settings.GITHUB_ETAG_MAX_BYTES:
                _cached(
                    cache.set,
                    key,
                    {"etag": etag, "body": result.text, "link": result.link},
                    settings.GITHUB_ETAG_TTL,
                )
                if not self._still_current():
                    _cached(cache.delete, key)
            return result
        error = error_for_response(response, path)
        if isinstance(error, GitHubRateLimited):
            self._usage.count("rate_limited")
        raise error

    def _still_current(self) -> bool:
        """Whether no GitHub data deletion happened since ``for_user`` built this client. Read
        after the cache write: a deletion's purge either runs after the write and removes the
        entry, or commits before this read, which then sees the bumped generation (or no user,
        after account deletion) and the caller removes the entry (SVC-16). A failed read counts
        as stale: losing the entry costs one cache miss, keeping it could outlive a deletion."""
        if self._owner is None:
            return True
        user_id, generation = self._owner
        try:
            current = (
                User.objects.filter(pk=user_id)
                .values_list("github_cache_generation", flat=True)
                .first()
            )
        except DatabaseError as exc:
            logger.warning("GitHub cache generation check failed: %s", type(exc).__name__)
            return False
        return current == generation

    def _send(
        self, url: str, headers: dict[str, str], path: str, cut: int | None
    ) -> httpx.Response:
        """GET ``url``, sent once more after a short pause when it failed in transport or got a
        5xx: a single hiccup must not cost the job an attempt. Not when GitHub named a wait
        (``Retry-After``); a rate limit is never repeated."""
        try:
            response = self._follow(url, headers, path, cut)
        except GitHubTransientError:
            pass
        else:
            if response.status_code < 500 or "Retry-After" in response.headers:
                return response
        self._usage.count("repeats")
        time.sleep(settings.GITHUB_RETRY_PAUSE_SECONDS)
        return self._follow(url, headers, path, cut)

    def _follow(
        self, url: str, headers: dict[str, str], path: str, cut: int | None
    ) -> httpx.Response:
        """GET ``url``, following redirects (renamed or transferred repositories) up to
        ``MAX_REDIRECTS`` hops, and only to the API's own origin: the Authorization header
        goes with them."""
        target: httpx.URL | str = url
        cache_kind = "shared" if self._scope == PUBLIC_SCOPE else "own"
        for _ in range(MAX_REDIRECTS + 1):
            self._usage.count("requests")
            if "If-None-Match" in headers:
                self._usage.count(f"{cache_kind}_conditional")
            try:
                with self._http.stream("GET", target, headers=headers) as streamed:
                    response = _read(streamed, path, cut)
            except httpx.InvalidURL:
                raise GitHubClientError(f"GET {path}: invalid URL") from None
            except httpx.HTTPError as exc:  # transport and decoding errors
                raise GitHubTransientError(f"GET {path}: {type(exc).__name__}") from None
            self._usage.saw_quota(response.headers)
            if response.status_code == 304:
                self._usage.count(f"{cache_kind}_unchanged")
            if response.status_code not in REDIRECTS:
                return response
            location = response.headers.get("Location")
            if not location:
                raise GitHubClientError(f"GET {path} redirected without a location")
            # httpx has parsed it already: a malformed one raised RemoteProtocolError above.
            target = response.request.url.join(location)
            if not _api_origin(target):
                raise GitHubClientError(f"GET {path}: redirect points outside the GitHub API")
        raise GitHubClientError(f"GET {path}: too many redirects")


def _read(streamed: httpx.Response, path: str, cut: int | None) -> httpx.Response:
    """``streamed`` with its body read up to the limit, counted in decoded bytes: a small
    compressed body cannot unpack without bound. A longer body is cut (a README, an error
    answer) or raises ``GitHubResponseTooLarge``."""
    limit = settings.GITHUB_MAX_RESPONSE_BYTES if cut is None else cut
    body = bytearray()
    for chunk in streamed.iter_bytes():
        body += chunk
        if len(body) > limit:
            if cut is None and streamed.status_code == 200:
                raise GitHubResponseTooLarge(f"GET {path}: response above {limit} bytes")
            # Without final=True the decoder drops a character cut in half at the end.
            decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
            body = bytearray(decoder.decode(bytes(body[:limit])).encode())
            break
    headers = httpx.Headers(streamed.headers)
    for name in ("Content-Encoding", "Content-Length", "Transfer-Encoding"):
        headers.pop(name, None)  # of the body on the wire; this one is decoded
    return httpx.Response(
        streamed.status_code, headers=headers, content=bytes(body), request=streamed.request
    )


def _cached(call: Callable[..., Any], *args: Any) -> Any:
    """One ETag cache call, or None while the cache is failing in this process: the request
    is then sent without a condition and its result not stored."""
    return _cache_backoff.call(call, *args, fallback=lambda: None)


def _guide_url(guide: Any) -> str:
    """The guide's address when it can be shown as a link to GitHub, else empty."""
    url = str((guide or {}).get("html_url") or "")
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    trusted = parts.scheme == "https" and parts.netloc.lower() == "github.com"
    return url if trusted and len(url) <= GUIDE_URL_MAX_LENGTH else ""


def _occasional_mergers(pulls: Sequence[dict[str, Any]], since: datetime) -> int:
    """People (never bots) outside the repository's team who had a pull request merged since
    ``since`` and have at most ``OCCASIONAL_MERGES`` merged ones among ``pulls``."""
    merges: Counter[str] = Counter()
    recent: set[str] = set()
    for pr in pulls:
        author, merged_at = pr.get("user") or {}, parse_dt(pr.get("merged_at"))
        if merged_at is None or author.get("type") != "User":
            continue
        login = str(author.get("login"))
        merges[login] += 1
        if merged_at >= since and pr.get("author_association") not in TEAM:
            recent.add(login)
    return sum(merges[login] <= OCCASIONAL_MERGES for login in recent)


def _count_from_single_item_page(response: _Response) -> int:
    """Total items of a ``per_page=1`` listing: the page number of ``rel="last"``, or the
    number of items on the only page."""
    if last := _link(response.link, "last"):
        page = httpx.URL(last).params.get("page")
        if page and page.isdigit():
            return int(page)
    data = response.json() if response.text else []
    return len(data) if isinstance(data, list) else 0


def _api_origin(url: httpx.URL) -> bool:
    """Whether ``url`` has the API's scheme, host and port: the only place the token goes,
    never elsewhere or over plain HTTP (redirects and pagination links alike)."""
    base = httpx.URL(settings.GITHUB_API_BASE_URL)
    return (url.scheme, url.host, url.port) == (base.scheme, base.host, base.port)


def _link(link_header: str, rel: str) -> str | None:
    """The ``rel`` URL of a ``Link`` header, or None. Raises ``GitHubClientError`` for a URL
    that cannot be parsed or lies outside the API origin."""
    for part in link_header.split(","):
        section = part.split(";")
        if len(section) >= 2 and f'rel="{rel}"' in section[1]:
            url = section[0].strip().strip("<>")
            try:
                parsed = httpx.URL(url)
            except (httpx.InvalidURL, ValueError):
                raise GitHubClientError(f'Unreadable rel="{rel}" link') from None
            if not _api_origin(parsed):
                raise GitHubClientError(f'rel="{rel}" link points outside the GitHub API')
            return url
    return None
