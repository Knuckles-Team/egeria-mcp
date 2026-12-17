# CONN-EGERIA-MCP-CONNECTOR-CONTENT — The connector serves its packaged content

Part: conn.data.egeria-mcp — egeria-mcp

Owner: egeria-mcp. Cross-repo IDs: `SCION-CONNECTOR-CONTROL-R071`, `SCION-CONNECTOR-CONTROL-R073`.

## Purpose and user stories

The `egeria-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

## Why a new spec

The specs of this repository were read; none owns this capability. This spec states it for this connector only.

## Scope and interfaces

In scope: the rows of [requirements.md](requirements.md). Out of scope: the SDK modules and the engine, which own the shared capabilities.

## User Scenarios & Testing

### User Story 1 - The connector serves its packaged content (Priority: P1)

The `egeria-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

**Acceptance Scenarios**:

1. **Given** the connector is configured, **When** the behaviour of row `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R001` (default content) is exercised, **Then** `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt.

### User Story 2 - The engine syncs this system as a federated secondary (Priority: P2)

The engine reads this system's documents or records through the connector and sends governed changes back.

**Acceptance Scenarios**:

1. **Given** the connector is configured, **When** the behaviour of row `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002` is exercised, **Then** its rollup test passes.
2. **Given** the connector is configured, **When** the behaviour of row `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003` is exercised, **Then** its rollup test passes.

### Edge Cases

- If `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R001` is not met, its proving test fails: default content.

## Requirements

- **FR-001**: Default content. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R001`.
- **FR-002**: Glossary, asset and lineage records as federated pack sources. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002`.
- **FR-003**: Version-checked write sink for catalog changes. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003`.
- **FR-004**: Egeria 6.3 is the supported platform. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004`.
- **FR-005**: Egeria lineage analyst agent. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006`.
- **FR-006**: Egeria operator agent. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007`.
- **FR-007**: Egeria Open-Metadata Governance Specialist agent. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008`.

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R001`.
- **SC-002**: The prompt `egeria-lineage-analyst` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006`.
- **SC-003**: The prompt `egeria-operator` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007`.
- **SC-004**: The prompt `governance_specialist` is named by exactly one row that states its outcome, tools, changes, approvals and refusals. Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008`.

## Assumptions

- The external system is reachable with operator-supplied credentials.
- The SDK and engine contracts the rows cite are at the floors declared in `pyproject.toml`.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R001` | [plan.md](plan.md) | T-001 | [test-spec.md](test-spec.md) |
| FR-005 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006` | [plan.md](plan.md) | T-002 | [test-spec.md](test-spec.md) |
| FR-006 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007` | [plan.md](plan.md) | T-003 | [test-spec.md](test-spec.md) |
| FR-007 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008` | [plan.md](plan.md) | T-004 | [test-spec.md](test-spec.md) |
