## Context

The catalog has 170 skills. The skill signal is the share of a project's technologies the user has shown, so every new skill lowers it for projects that use it and users who have not shown it.

Measured 2026-12-29 in memory on the one real profile with its 39 candidates: 8 scores change, no project leaves the list, and one falls from place 1 (0.79) to about place 10 (0.69), because it uses these technologies and the user has not shown them. With HTTPX as a skill of the user, one score rises and seven fall. No project of `benchmark-v1`, `holdout-v1` or `holdout-v2` uses any of the three, so those results cannot change and cannot judge this.

## Goals / Non-Goals

**Goals:** three clear gaps closed.

**Non-Goals:**
- Very common libraries such as `requests` (58 projects): a match would say little until rare skills count more (`ideas.md` §1).
- Build and format tools (`prettier`, `husky`): no skills people look for.
- A command that lists gaps: a short query was enough.

## Decisions

1. **Exact package names**: `httpx` and `aiohttp` on PyPI, `mcp` on PyPI and `@modelcontextprotocol/sdk` on npm. Their plug-ins do not count.
2. **"mcp" in a README is ambiguous** (Minecraft tools use it too), so it counts only as the listed kind of ambiguous name; "Model Context Protocol" counts always. The topic `mcp` counts, together with `mcp-server` and `model-context-protocol`.

## Risks / Trade-offs

- [The project rule wants a ranking change to win on the benchmark, which here can only stay the same] → The owner decides on the before-and-after list; without that decision the change is not released.
- [A topic `mcp` that means something else] → Check the 106 stored projects before the release.
