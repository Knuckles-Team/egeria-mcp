# CONN-EGERIA-MCP-SDK-CENTRALIZATION — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Level | Setup and input | Expected observation | Evidence |
|---|---|---|---|---|---|
| T-001 | FR-001 | Unit | Scan of `egeria_mcp/**/*.py`; call `governed_client("https://x.invalid")` | `tests/test_sdk_centralization.py::test_no_direct_httpx_client` must pass, and `governed_client` must return a client on the SDK governed transport. | `tests/test_sdk_centralization.py` |
| T-002 | FR-002 | Unit | `OPENBAO_TOKEN_REF=env://EGERIA_TEST_TOKEN` with the variable set | `tests/test_sdk_centralization.py::test_openbao_token_reference_is_resolved` must pass. | `tests/test_sdk_centralization.py` |
| T-003 | FR-003 | Unit | Parse `pyproject.toml` | `tests/test_sdk_centralization.py::test_database_driver_comes_from_sdk_extra` must pass. | `tests/test_sdk_centralization.py` |

## Negative and boundary cases

The tests make no network call.

## Quality and release proof

Run `pytest tests/test_sdk_centralization.py` and the full suite.

## Adoption of scion-sdk 0.10.0 (`CONN-EGERIA-MCP-SDK-CENTRALIZATION-R004`)

| Requirement | Test | Observation |
|---|---|---|
| `CONN-EGERIA-MCP-SDK-CENTRALIZATION-R004` | `tests/test_scion_sdk_0_10_imports.py::test_every_scion_sdk_import_resolves_on_the_pinned_release` | Every `scion_sdk` import resolves on the pinned release; a removed path fails the test. |

## Row test entries

- `CONN-EGERIA-MCP-SDK-CENTRALIZATION-R005`: `tests/test_scion_0_16.py::test_the_scion_sdk_0_16_line_is_served` — parses pyproject.toml, asserts every scion-sdk requirement holds >=0.16.0,<0.17, reads uv.lock for a resolved 0.16.x scion-sdk, and imports the SDK RefusalError the served refusals ride on.

## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-EGERIA-MCP-SDK-CENTRALIZATION-R005` | n/a: the row reads a manifest and a lock, it takes no input | n/a: the dependency set is fixed by pyproject.toml | n/a: resolution is single-threaded at build time | n/a: the manifest and the lock resolve whole or not at all | n/a: reading them is a pure read | n/a: no I/O beyond the local files | n/a: the row holds no credential | `CONN-EGERIA-MCP-SDK-CENTRALIZATION-R005` (the bound test fails when a pin leaves the 0.16 line or the lock resolves another line) |
