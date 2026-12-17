# CONN-EGERIA-MCP-CONNECTOR-CONTENT — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Proving test | Expected observation |
|---|---|---|---|
| T-001 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R001` | `tests/test_default_content_surfaces.py`, `tests/test_ontology_one_schema.py` | The listings include the packaged skills, ontology and prompts. |
| T-002 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006` | `tests/test_agent_rows.py` | The prompt `egeria-lineage-analyst` has exactly one row and the row names only tools the prompt holds. |
| T-003 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007` | `tests/test_agent_rows.py` | The prompt `egeria-operator` has exactly one row and the row names only tools the prompt holds. |
| T-004 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008` | `tests/test_agent_rows.py` | The prompt `governance_specialist` has exactly one row and the row names only tools the prompt holds. |
| T-005 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R009` | `tests/test_connector_declaration.py::test_the_declaration_names_only_what_the_connector_serves` | Test: every named tool and parameter is served. |

## Rows awaiting bound tests

- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002`: planned proof `tests/test_access_contracts.py::test_catalog_contracts_certified`. Expected: Rollup closes when `.1` to `.4` are verified. Root test: `tests/test_access_contracts.py::test_catalog_contracts_certified`.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.1`: planned proof `tests/test_instance_header.py::test_records_keep_guid_type_and_version`. Expected: Each mapped record holds the four header fields.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.2`: planned proof `tests/test_access_contracts.py::test_catalog_contracts_certified`. Expected: Each contract names an existing tool.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.3`: planned proof `tests/test_access_contracts.py::test_catalog_recordings_validate`. Expected: A recording without `version` fails certification.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.4`: planned proof `tests/test_ontology_rollup.py::test_catalog_classes_roll_up_to_engine_terms`. Expected: Every catalog class has one engine ancestor.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003`: planned proof `tests/test_catalog_write_sink.py::test_released_changes_apply_with_version_check`. Expected: Rollup closes when `.1` to `.3` are verified. Root test: `tests/test_catalog_write_sink.py::test_released_changes_apply_with_version_check`.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.1`: planned proof `tests/test_catalog_write_sink.py::test_released_changes_apply_with_version_check`. Expected: A released create and a released update each make one store call.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.2`: planned proof `tests/test_catalog_write_sink.py::test_version_conflict_refuses_without_write`. Expected: A version conflict makes no write call.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.3`: planned proof `tests/test_catalog_write_sink.py::test_registered_sink_round_trips_version`. Expected: The read-back version is one higher.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004`: planned proof `tests/test_egeria_63_contract.py::test_tools_round_trip_against_the_63_type_system`. Expected: Rollup closes when `.1` to `.3` are verified.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004.1`: planned proof `tests/test_egeria_63_contract.py::test_tools_round_trip_against_the_63_type_system`. Expected: Recorded 6.3 fixtures round-trip; a removed type yields `UNSUPPORTED_TYPE`.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004.2`: planned proof `tests/test_egeria_63_contract.py::test_older_platform_refuses_writes_and_names_versions`. Expected: A 5.x platform refuses writes with `PLATFORM_VERSION_UNSUPPORTED` and makes no write call.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004.3`: planned proof `tests/test_egeria_63_contract.py::test_docs_name_no_5x_platform`. Expected: No `egeria-platform:5.` reference remains in docs.

## Row test entries

- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1`: `tests/test_runtime_coverage.py::test_omas_universe_is_covered` (planned; the verification change adds the test): every operation of the pinned universe fixture maps to exactly one served tool, and the test fails while listing any uncovered operation.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R009`: `tests/test_tool_effects.py::test_every_served_tool_states_read_only_destructive_or_an_effect` — builds the real server and asserts every tool states its effect.


## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1` | n/a: the test validates the pinned universe fixture before it maps anything | n/a: the test input is the pinned universe fixture; a missing fixture refuses the verification before any claim is made | n/a: the verification is a single test pass over a static registry; no runtime state | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1` (a partially mapped surface fails the test; coverage is all-or-nothing) | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1` (the mapping is deterministic: same fixture and registry, same result) | n/a: no runtime limit; the fixture is bounded by the pinned universe | n/a: the tool surface is the boundary; the verification reads the registry, not the server | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1` (a new OMAS universe version re-records the fixture and re-proves the row) |
| `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006` | n/a: the declaration is authored code | n/a: it needs only the SDK | n/a: read once at start | n/a: built whole | n/a: deterministic | n/a: bounded | n/a: it gates certification only | n/a: older SDKs never import the module |
| `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R010` | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R010` (a served tool that states no effect fails the proving test) | n/a: the row declares a static table; it holds no runtime state | n/a: the row declares a static table; it holds no runtime state | n/a: the declaration and the served tools are read together by the proving test | n/a: reading a declaration is repeatable | n/a: the row sets no limit | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R010` (the effect declaration is what the caller's approval rules read) | n/a: removing the row restores the prior declaration |
