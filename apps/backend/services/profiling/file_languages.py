"""Which catalog languages a changed file can belong to (spec: skill-detection "Contribution
evidence"). Imports nothing from ``services.github``: the sync uses it too."""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import PurePosixPath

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
_BY_KIND: defaultdict[str, set[str]] = defaultdict(set)
for _skill, _listed in EXTENSIONS.items():
    for _kind in _listed.split():
        _BY_KIND[_kind].add(_skill)
for _kind, _skill in NAMES.items():
    _BY_KIND[_kind].add(_skill)

# Anything else after the last dot can be part of a name.
_PLAIN_EXTENSION = re.compile(r"[a-z0-9+_-]{1,10}")


def file_kind(path: str) -> str | None:
    """What is stored of a changed file: its lower-case extension, or the known name of a file
    without a telling one. None when it has neither, so no other part of a name is kept."""
    name = PurePosixPath(path).name.lower()
    if name.startswith(("dockerfile.", "containerfile.")):
        return name.split(".", 1)[0]
    if name in NAMES:
        return name
    suffix = PurePosixPath(name).suffix[1:]
    return suffix if _PLAIN_EXTENSION.fullmatch(suffix) else None


def kind_skills(kind: str) -> set[str]:
    """The catalog skills whose language a kind of file can belong to; empty when none is known."""
    return _BY_KIND.get(kind, set())


def file_skills(path: str) -> set[str]:
    kind = file_kind(path)
    return kind_skills(kind) if kind else set()
