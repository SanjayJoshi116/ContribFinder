"""Language or script of a repository's issue titles (spec: issue-ingestion). Pure."""

import pytest

from services.issues.language import issue_language

ENGLISH = "Fix the build"


@pytest.mark.parametrize(
    ("titles", "expected"),
    [
        (["修复构建错误"] * 28 + [ENGLISH] * 27, "chinese"),
        (["修复 TypeScript build error"] * 5, "chinese"),
        (["検索できない問題"] * 5, "japanese"),
        (["빌드 오류 修正"] * 5, "korean"),
        (["Ошибка сборки"] * 5, "cyrillic"),
        (["修复构建错误"] * 12 + [ENGLISH] * 70, ""),
        (["修复构建错误"] * 3 + [ENGLISH] * 7, "chinese"),  # exactly 30%
        (["λ calculus parser"] * 5, ""),
        (["修复构建错误"] * 4, ""),  # too few issues
        ([ENGLISH] * 5, ""),
        ([], ""),
    ],
)
def test_issue_language(titles: list[str], expected: str) -> None:
    assert issue_language(titles) == expected
