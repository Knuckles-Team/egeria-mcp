"""CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.4: catalog classes roll up to engine terms."""

from pathlib import Path

import pytest

rdflib = pytest.importorskip("rdflib")
from rdflib.namespace import OWL, RDF, RDFS  # noqa: E402

CORE = "https://knuckles-team.github.io/ontology/core#"
CONNECTOR = "https://knuckles-team.github.io/ontology/connector/egeria#"
TTL = Path(__file__).resolve().parents[1] / "egeria_mcp/ontology/egeria.ttl"
CATALOG = {
    "CatalogGlossaryTerm": "GlossaryTerm",
    "CatalogDataAsset": "DataAsset",
    "CatalogLineageRelationship": "Concept",
}


@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.4")
def test_catalog_classes_roll_up_to_engine_terms():
    text = TTL.read_text()
    assert "owl:imports" not in text
    graph = rdflib.Graph()
    graph.parse(TTL)
    for name, ancestor in CATALOG.items():
        cls = rdflib.URIRef(CONNECTOR + name)
        assert (cls, RDF.type, OWL.Class) in graph
        parents = set(graph.objects(cls, RDFS.subClassOf))
        assert rdflib.URIRef(CORE + ancestor) in parents
