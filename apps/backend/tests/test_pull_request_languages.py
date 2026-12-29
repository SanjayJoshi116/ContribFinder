"""measure-pull-request-languages: do merged pull requests touch the languages they count for."""

import json
from io import StringIO
from pathlib import Path
from typing import Any

import pytest
import respx
from django.core.management import call_command
from django.core.management.base import CommandError

from services.profiling.file_languages import EXTENSIONS, NAMES, file_kind, file_skills
from services.profiling.taxonomy import SKILLS, SKILLS_BY_SLUG

from .repo_fixtures import API, repo_payload
from .test_github_client_profile import pr_item

LOGIN = "secret-login"
RUST = "secret-owner/secret-rust"


@pytest.fixture(autouse=True)
def token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "ghs_measure_secret")


def github(
    respx_mock: respx.MockRouter,
    pulls: list[tuple[str, list[str] | int]],
    languages: dict[str, int] | None = None,
    **repository: Any,
) -> None:
    """The account's merged pull requests: (repository, changed files or an error status)."""
    items = []
    for number, (name, files) in enumerate(pulls, start=1):
        items.append({**pr_item(name), "number": number})
        route = respx_mock.get(f"{API}/repos/{name}/pulls/{number}/files")
        if isinstance(files, int):
            route.respond(files)
        else:
            route.respond(200, json=[{"filename": f} for f in files])
        respx_mock.get(f"{API}/repos/{name}/languages").respond(
            200, json={"Rust": 100} if languages is None else languages
        )
        payload = repo_payload(name, 1, **{"language": "Rust", **repository})
        respx_mock.get(f"{API}/repos/{name}").respond(200, json=payload)
    respx_mock.get(f"{API}/search/issues").respond(200, json={"items": items})


def run(*args: str) -> str:
    out = StringIO()
    call_command("pull_request_language_report", "--login", LOGIN, *args, stdout=out)
    return out.getvalue()


def report(tmp_path: Path, *args: str) -> dict[str, Any]:
    path = tmp_path / "report.json"
    printed = run("--json", str(path), *args).replace(str(path), "")
    written = path.read_text(encoding="utf-8")
    assert "secret" not in written + printed
    found: dict[str, Any] = json.loads(written)
    return found


pytestmark = pytest.mark.respx(assert_all_called=False)


def test_documentation_fix(respx_mock, tmp_path: Path) -> None:
    github(respx_mock, [(RUST, ["README.md", "docs/secret-page.md"])])
    found = report(tmp_path)
    assert (found["pairs"], found["pairs_not_touched"], found["pairs_unclear"]) == (1, 1, 0)
    assert (found["pull_requests_read"], found["pull_requests_not_touching"]) == (1, 1)
    assert found["unknown_extensions"] == {"md": 2}


def test_one_of_several_touches_it(respx_mock, tmp_path: Path) -> None:
    pulls: list[tuple[str, list[str] | int]] = [
        (RUST, ["README.md"]),
        (RUST, ["src/lib.rs"]),
        (RUST, ["Cargo.toml"]),
    ]
    github(respx_mock, pulls)
    found = report(tmp_path)
    assert (found["pairs"], found["pairs_not_touched"]) == (1, 0)
    assert found["pull_requests_not_touching"] == 2


def test_a_shared_extension_touches_each_language(respx_mock, tmp_path: Path) -> None:
    github(respx_mock, [(RUST, ["include/a.h"])], {"C": 50, "C++": 50}, language="C")
    found = report(tmp_path)
    assert (found["pairs"], found["pairs_not_touched"]) == (2, 0)


def test_a_pull_request_that_cannot_be_read(respx_mock, tmp_path: Path) -> None:
    github(respx_mock, [(RUST, ["README.md"]), (RUST, 404)])
    found = report(tmp_path)
    assert (found["pull_requests_read"], found["pull_requests_left_out"]) == (1, 1)
    assert (found["pairs_not_touched"], found["pairs_unclear"]) == (0, 1)


def test_a_file_list_that_was_cut_off(respx_mock, tmp_path: Path) -> None:
    github(respx_mock, [(RUST, [])])
    url = f"{API}/repos/{RUST}/pulls/1/files"
    respx_mock.get(url).respond(
        200, json=[{"filename": "README.md"}], headers={"Link": f'<{url}?page=2>; rel="next"'}
    )
    found = report(tmp_path)
    assert (found["pull_requests_left_out"], found["pull_requests_not_touching"]) == (1, 0)
    assert (found["pairs_not_touched"], found["pairs_unclear"]) == (0, 1)


def test_an_unreadable_repository(respx_mock, tmp_path: Path) -> None:
    github(respx_mock, [(RUST, ["README.md"])])
    respx_mock.get(f"{API}/repos/{RUST}").respond(404)
    found = report(tmp_path)
    assert (found["pull_requests_left_out"], found["pairs"]) == (1, 0)


def test_forks_are_left_out(respx_mock, tmp_path: Path) -> None:
    github(respx_mock, [(RUST, ["README.md"])], fork=True)
    found = report(tmp_path)
    assert (found["pull_requests_read"], found["pairs"]) == (0, 0)


def test_an_account_without_pull_requests(respx_mock, tmp_path: Path) -> None:
    github(respx_mock, [])
    found = report(tmp_path)
    assert (found["accounts"], found["accounts_without_pull_requests"]) == (1, 1)


def test_an_account_cut_off_by_the_limit(respx_mock, tmp_path: Path) -> None:
    github(respx_mock, [(RUST, ["src/lib.rs"]), (RUST, ["README.md"])])
    found = report(tmp_path, "--limit", "1")
    assert (found["accounts_cut_off"], found["pull_requests_read"]) == (1, 1)


@pytest.mark.parametrize(
    ("path", "status", "headers", "says"),
    [
        ("pulls/1/files", 429, {"Retry-After": "60"}, "limits the requests"),
        ("languages", 401, {}, "refused the token"),
        ("languages", 503, {}, "could not be reached"),
    ],
)
def test_no_figures_after_a_failure(
    respx_mock, path: str, status: int, headers: dict[str, str], says: str
) -> None:
    github(respx_mock, [(RUST, ["README.md"])])
    respx_mock.get(f"{API}/repos/{RUST}/{path}").respond(status, headers=headers)
    with pytest.raises(CommandError, match=says) as raised:
        run()
    assert "secret" not in str(raised.value)


def test_an_account_github_does_not_search(respx_mock) -> None:
    respx_mock.get(f"{API}/search/issues").respond(422)
    with pytest.raises(CommandError, match="Check the logins"):
        run()


def test_the_map_covers_the_catalog() -> None:
    assert set(EXTENSIONS) == {skill.slug for skill in SKILLS if skill.linguist}
    assert set(NAMES.values()) <= set(SKILLS_BY_SLUG)


@pytest.mark.parametrize(
    ("path", "skills"),
    [
        ("src/App.TSX", {"typescript"}),
        ("deploy/Dockerfile.dev", {"docker"}),
        ("types/index.d.ts", {"typescript"}),
        ("a.m", {"objective-c", "matlab"}),
        (".gitignore", set()),
        ("LICENSE", set()),
    ],
)
def test_file_skills(path: str, skills: set[str]) -> None:
    assert file_skills(path) == skills


@pytest.mark.parametrize(
    ("path", "kind"),
    [
        ("src/secret_plan.PY", "py"),
        ("deploy/Dockerfile.secret", "dockerfile"),
        ("Gemfile", "gemfile"),
        ("notes.my-secret-client", None),
        ("LICENSE", None),
        (".gitignore", None),
    ],
)
def test_file_kind_keeps_no_name(path: str, kind: str | None) -> None:
    assert file_kind(path) == kind
