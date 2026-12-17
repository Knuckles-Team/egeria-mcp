# CONN-EGERIA-MCP-CONNECTOR-CONTENT — Implementation plan

Governing spec: [spec.md](spec.md). Rows: [requirements.md](requirements.md).

## Summary

`pyproject.toml` declares `egeria-mcp` as the connector identity. `create_mcp_server` resolves the packaged content of `egeria_mcp` from it.

## Technical Context

- **Language/Version**: Python 3.14 (floor 3.12)
- **Primary Dependencies**: scion-sdk, fastmcp
- **Storage**: N/A; the connector stores nothing
- **Testing**: pytest; the proof level each row names
- **Target Platform**: Linux containers
- **Project Type**: connector (MCP server)
- **Performance Goals**: N/A
- **Constraints**: one tool per API operation; shared capabilities come from the SDK
- **Scale/Scope**: 1 rows

## Constitution Check

- One owner per concept: pass. The connector owns one external system's calls, mappings and tools only.
- Connectors depend on the SDK and are called through arbora: pass.
- No ratchets: pass. The rows add no suppression.

## Project Structure

```text
pyproject.toml  existing
```

## Phase 0: Research

No unknowns. Each row names the code it touches.

## Phase 1: Design

The rows are delivered in place; the design is the caller chain below.

### Catalog record sources and the version-checked sink (R002, R003)

The engine catalog is the system of record and Egeria is a federated secondary. The connector serves glossary terms, data assets and lineage relationships with their instance header (GUID, type name, version) through access contracts. `CatalogWriteSink` executes released change sets; every update carries the expected version and refuses on a concurrent change.

## Phase 2: Task approach

`tasks.md` holds one task line per row, producer first.

## Complexity Tracking

None. The constitution check passed.

## Build contract

The repository pre-commit hooks apply: `ruff-format`, `connector-standard`, `secrets`, `tests-fast`. Each row names its proving test. No suppression and no duplicate implementation.

## Production caller chain

1. `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R001`: the egeria-mcp console script (scion_sdk.cli:serve) loads the scion_sdk.connector entry point egeria_mcp:connector (egeria_mcp/__init__.py:94), and the SDK build_server serves the packaged skills, ontology and prompts as resources and prompts.
2. `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006`: MCP `prompts/list` -> `egeria_mcp/prompts/egeria-lineage-analyst.json` served by the SDK from the package.
3. `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007`: MCP `prompts/list` -> `egeria_mcp/prompts/egeria-operator.json` served by the SDK from the package.
4. `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008`: MCP `prompts/list` -> `egeria_mcp/prompts/governance_specialist.json` served by the SDK from the package.

## Cross-repo seams

none. The cited owner rows are library capabilities the connector calls in process; spec.md names them.

### Egeria 6.3 platform support (R004)

Egeria 6.3 refactors the open-metadata type system and drops 5.x compatibility. The connector keeps one type-name table in the API client, verifies every request body, header field and type name against recorded 6.3 fixtures, refuses writes on a platform older than 6.2 with a typed refusal, and moves docs and examples to the current platform image. There is no 5.x fallback.
