# Egeria

[Pages](https://knuckles-team.github.io/egeria-mcp/) | [Canopy](https://knuckles-team.github.io/architecture/#repo=egeria-mcp) | [Organization](https://knuckles-team.github.io/)

[![PyPI](https://img.shields.io/pypi/v/egeria-mcp)](https://pypi.org/project/egeria-mcp/) [![License](https://img.shields.io/pypi/l/egeria-mcp)](LICENSE) [![CI](https://github.com/Knuckles-Team/egeria-mcp/actions/workflows/connector.yml/badge.svg)](https://github.com/Knuckles-Team/egeria-mcp/actions/workflows/connector.yml)

Search and maintain an Apache Egeria open-metadata catalog: assets, glossaries, governance and data lineage, and fill it from your own systems.

## What you can ask

- Find the data assets in the catalog whose name contains customer.
- Show the lineage upstream and downstream of the orders table.
- Which glossary terms are defined for the Finance glossary, and what confidentiality level applies to the payroll asset?

## Use it through Arbora

```bash
arbora plugin install --harness <harness>
```

`<harness>` is one of `claude-code`, `opencode`, `codex`, `grok`. Then ask your harness to find the tools: `find(intent="Egeria tools")`. Arbora serves this connector as the fleet server `egeria-mcp`.

If `find` does not list the tools, the connector is not enabled in your Arbora yet. Ask the operator of your Arbora to enable `egeria-mcp`, or start it yourself as below.

Without Arbora, install the package and start the server yourself:

```bash
pip install egeria-mcp
EGERIA_PLATFORM_URL=https://egeria.example.com:9443 EGERIA_USER=analyst EGERIA_USER_PASSWORD=<your-password> egeria-mcp --transport stdio
```

## Example

Returns the assets in the catalog; nothing in the catalog changes.

```python
act(
    op="fleet.call",
    params={
        "server": "egeria-mcp",
        "tool": "egeria_list_assets",
        "arguments": {},
    },
)
```

## Tools by purpose

76 tools; 47 only read and change nothing. The last column names every tool that changes or removes data.

| Purpose | What you can do | Tools that change or remove data |
|---|---|---|
| Find and read | Search the catalog for assets and every other kind of metadata element, and read one by its GUID. | none |
| Lineage | Read the lineage graph of an asset, list data flows, and record new flows between assets. | `egeria_assert_lineage`, `egeria_link_data_flow`, `egeria_reconcile_openlineage_asset` |
| Glossary | Read glossaries, their categories and terms, and create glossaries and terms. | `egeria_create_glossary`, `egeria_create_term` |
| Governance | Read governance definitions and policies, see the classifications that apply to an element, and get a policy-aware routing decision for acting on an asset. | none |
| Create and classify | Create assets, collections and projects, apply classifications and confidentiality levels, and delete elements. | `egeria_classify`, `egeria_create_asset`, `egeria_create_collection`, `egeria_create_project`, `egeria_delete_element`, `egeria_set_classification`, `egeria_set_confidentiality` |
| Harvest and audit | Catalog your own systems (data stores, containers, repositories, identity, finance, CRM and more) into Egeria, link the layers together and audit the result. | `egeria_harvest`, `egeria_harvest_archer`, `egeria_harvest_aris`, `egeria_harvest_containers`, `egeria_harvest_crm`, `egeria_harvest_datastores`, `egeria_harvest_erpnext`, `egeria_harvest_finance`, `egeria_harvest_github`, `egeria_harvest_identity`, `egeria_harvest_odoo`, `egeria_harvest_processes`, `egeria_harvest_projects`, `egeria_harvest_repositories`, `egeria_harvest_servicenow`, `egeria_reconcile` |
| Knowledge graph | Load the catalog into the knowledge graph as typed nodes and map a graph node back to its catalog GUID. | `egeria_ingest_catalog` |

## Settings

| Setting | Required | What it does |
|---|---|---|
| `EGERIA_PLATFORM_URL` | yes | URL of the Egeria platform (default https://localhost:9443). |
| `EGERIA_USER` | yes | User id to sign in to the platform with. |
| `EGERIA_USER_PASSWORD` | yes | Password for that user. |
| `EGERIA_VIEW_SERVER` | no | Name of the view server to use (default qs-view-server). |
| `EGERIA_ENABLE_WRITE` | no | Set to true to let the tools that create, classify or link catalog elements run. |
| `EGERIA_TLS_PROFILE` | no | Name of the TLS profile used to verify the platform certificate. |

Transport, port, TLS profile and telemetry settings that every connector shares come from the SDK (`SCION_*` and `MCP_*`; see the scion-sdk documentation). Secrets are never written to logs.

## Development

```bash
scripts/bootstrap.sh
uv run pytest
```

Architecture and the full environment-variable reference are in [`docs/`](docs/).

## License

MIT. See [LICENSE](LICENSE).
