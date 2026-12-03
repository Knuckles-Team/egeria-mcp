"""CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002: catalog records are declared as access contracts."""

import asyncio
import json
from importlib import resources
from pathlib import Path

import pytest
from fastmcp import Client
from scion_sdk.access_contract import parse_access_contracts
from scion_sdk.connector import build_server

ROOT = Path(__file__).resolve().parents[1]
CONNECTOR_NS = "https://knuckles-team.github.io/ontology/connector/egeria#"
CONTRACTS = {
    c.entity: c
    for c in parse_access_contracts(
        (ROOT / "egeria_mcp/ontology/access_contracts.ttl").read_text()
    )
}
ONTOLOGY = resources.files("egeria_mcp").joinpath("ontology", "egeria.ttl").read_text()
ENTITIES = {
    "glossary_term": "egeria_glossary_lookup",
    "data_asset": "egeria_find_data_assets",
    "lineage_relationship": "egeria_lineage_scan",
}
HEADER = ("typeName", "version", "updateTime", "properties")


@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002")
@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.2")
def test_catalog_contracts_certified():
    assert set(CONTRACTS) == set(ENTITIES)

    async def served():
        _, mcp = build_server("egeria_mcp", command_args=[])
        async with Client(mcp) as client:
            return {t.name for t in await client.list_tools()}

    tools = asyncio.run(served())
    for entity, operation in ENTITIES.items():
        contract = CONTRACTS[entity]
        assert contract.source_id == "egeria-mcp"
        assert contract.access_kind == "mcp_tool"
        assert contract.key_field == "guid"
        assert contract.operation == operation
        assert operation in tools
        assert contract.class_iri.startswith(CONNECTOR_NS)
        local = contract.class_iri.removeprefix(CONNECTOR_NS)
        assert f"\n:{local} a owl:Class" in ONTOLOGY
        assert {field for _, field in contract.predicates} == set(HEADER)
        for prop, _ in contract.predicates:
            assert f"\n:{prop.removeprefix(CONNECTOR_NS)} a owl:" in ONTOLOGY


@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.3")
def test_catalog_recordings_validate():
    for entity, contract in CONTRACTS.items():
        records = json.loads((ROOT / f"tests/recordings/{entity}.json").read_text())
        assert records
        for record in records:
            assert contract.key_field in record
            assert all(field in record for _, field in contract.predicates)
        without_version = {k: v for k, v in records[0].items() if k != "version"}
        assert not all(field in without_version for _, field in contract.predicates)
