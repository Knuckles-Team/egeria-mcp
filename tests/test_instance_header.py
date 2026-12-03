"""CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.1: records keep the open metadata instance header."""

import pytest

from egeria_mcp.api.api_client_egeria import _norm

ELEMENT = {
    "elementHeader": {
        "guid": "g-1",
        "type": {"typeName": "GlossaryTerm"},
        "versions": {"version": 7, "updateTime": "2026-11-02T10:15:00.000+00:00"},
    },
    "properties": {"displayName": "Customer", "qualifiedName": "Term::Customer"},
}


@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.1")
def test_records_keep_guid_type_and_version():
    record = _norm(ELEMENT)
    assert record["guid"] == "g-1"
    assert record["typeName"] == "GlossaryTerm"
    assert record["version"] == 7
    assert record["updateTime"] == "2026-11-02T10:15:00.000+00:00"


@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.1")
def test_header_values_are_never_defaulted():
    bare = {"elementHeader": {"guid": "g-2"}, "properties": {"displayName": "x"}}
    record = _norm(bare)
    assert "version" not in record
    assert "updateTime" not in record
