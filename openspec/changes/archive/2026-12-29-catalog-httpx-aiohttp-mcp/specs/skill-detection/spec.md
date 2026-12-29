## ADDED Requirements

### Requirement: HTTP clients and Model Context Protocol in the catalog
The skill catalog SHALL cover HTTPX, aiohttp and the Model Context Protocol, detected through their packages, topics and names like other skills. The bare word "mcp" in a README SHALL NOT be enough by itself where ambiguous names are not accepted.

#### Scenario: HTTP client as a dependency
- **WHEN** an owned repository's `pyproject.toml` lists `httpx`
- **THEN** HTTPX is among the user's skills with dependency evidence naming that repository

#### Scenario: MCP server project
- **WHEN** a candidate has the topic `mcp-server` and depends on `@modelcontextprotocol/sdk`
- **THEN** its technologies include the Model Context Protocol, from topic and dependency

#### Scenario: Plug-in package
- **WHEN** a repository depends on `pytest-httpx` but not on `httpx`
- **THEN** it gives no evidence for HTTPX
