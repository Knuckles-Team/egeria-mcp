# CONN-EGERIA-MCP-CONNECTOR-CONTENT — Quickstart

Governing spec: [spec.md](spec.md).

## Scenario: the served surface covers the OMAS universe

Rows: `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005` to
`CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1`.

```bash
pytest tests/test_runtime_coverage.py
```

Expected: every test passes (planned: the verification change adds
`tests/test_runtime_coverage.py`; the scenario is red until then). Every
operation of the pinned OMAS universe fixture is reachable through
exactly one served tool, and the test lists any uncovered operation.
