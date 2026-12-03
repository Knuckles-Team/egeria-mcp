"""Native medulla ingestion for Egeria open-metadata records.

CONCEPT:AU-KG.ingest.enterprise-source-extractor. The record-source twin of the
gitlab/media connectors: egeria-mcp natively pushes Egeria's metadata /
governance / lineage system-of-record into the ONE medulla engine as
**typed OWL nodes** (``:GlossaryTerm``, ``:GovernanceRule``, ``:DataAsset``,
``:GlossaryCategory``) plus ``:flowsTo`` / ``:dependsOn`` **lineage edges**, and
the term/policy definition text as ``:Document`` nodes (semantic-search fodder).

The txn write path is the ``scion_sdk.ingest`` facade. Node ids follow
``egeria:<class>:<guid>``; ``node_type`` on each entity
matches a class federated by ``egeria_mcp.ontology`` (``egeria.ttl``).
"""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path
from typing import Any

from scion_sdk.ingest import (
    ContractSource,
    ChangeSet,
    Document,
    Entity,
    IngestError,
    KnowledgeIngest,
    Relationship,
    current_ingest,
)

logger = logging.getLogger("egeria_mcp.kg")

#: The local declaration the engine must have accepted: the connector's mappings.
_DECLARATION = Path(__file__).parent / "ontology" / "mappings" / "source.yaml"

#: The contract every binding of this connector runs under; its digest is the
#: SHA-256 of the shipped mapping declaration, so a changed declaration is
#: refused (``contract_not_accepted``) until the engine accepts the new one.
CONTRACT = ContractSource(digest=hashlib.sha256(_DECLARATION.read_bytes()).hexdigest())

_ENTITY_BINDING = CONTRACT.bind("egeria-mcp", "egeria")
_DOCUMENT_BINDING = CONTRACT.bind("egeria-mcp", "egeria-documents")


def _to_entity(record: dict[str, Any]) -> Entity:
    return Entity(
        id=record.get("id"),
        node_type=record.get("node_type"),
        properties={k: v for k, v in record.items() if k not in ("id", "node_type")},
    )


def _to_relationship(record: dict[str, Any]) -> Relationship:
    props = {
        k: v for k, v in record.items() if k not in ("source", "target", "relationship")
    }
    return Relationship(
        source=record["source"],
        target=record["target"],
        relationship=record["relationship"],
        properties=props or None,
    )


async def ingest_entities(
    entities: list[dict[str, Any]],
    relationships: list[dict[str, Any]] | None = None,
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Write canonical typed nodes and relationships through the SDK ingest facade."""
    if not entities:
        raise IngestError("ingest_entities needs at least one entity")
    change_set = ChangeSet(
        entities=tuple(_to_entity(e) for e in entities),
        relationships=tuple(_to_relationship(r) for r in relationships or ()),
    )
    service = ingest or current_ingest()
    receipt = await service.submit(_ENTITY_BINDING, change_set)
    return {"nodes": receipt.affected_count, "edges": receipt.relationship_count}


async def ingest_documents(
    documents: list[dict[str, Any]],
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """Write text records as ``:Document`` nodes (semantic-search fodder).

    Each doc: ``{"id":..., "text":..., "title"?:..., "source_uri"?:..., ...props}``.
    Validation and transport failures are surfaced as ``IngestError``.
    """
    if not documents:
        return {"nodes": 0, "edges": 0}
    change_set = ChangeSet(
        documents=tuple(
            Document(
                id=d["id"],
                text=d["text"],
                title=d.get("title"),
                source_uri=d.get("source_uri"),
                properties={
                    k: v
                    for k, v in d.items()
                    if k not in ("id", "text", "title", "source_uri")
                },
            )
            for d in documents
        ),
    )
    service = ingest or current_ingest()
    receipt = await service.submit(_DOCUMENT_BINDING, change_set)
    return {"nodes": receipt.affected_count, "edges": receipt.relationship_count}


# ── record → entity/document mappers ─────────────────────────────────────────
def _asset_id(guid: str | None) -> str | None:
    return f"egeria:DataAsset:{guid}" if guid else None


def map_glossary_terms(
    terms: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Egeria glossary-term records → ``:GlossaryTerm`` entities + definition docs."""
    entities: list[dict[str, Any]] = []
    docs: list[dict[str, Any]] = []
    for t in terms or []:
        guid = t.get("guid")
        if not guid:
            continue
        nid = f"egeria:GlossaryTerm:{guid}"
        name = t.get("displayName") or t.get("qualifiedName")
        summary = t.get("summary") or t.get("description")
        entities.append(
            {
                "id": nid,
                "node_type": "GlossaryTerm",
                "name": name,
                "qualifiedName": t.get("qualifiedName"),
                "summary": summary,
                "externalToolId": str(guid),
            }
        )
        if summary:
            docs.append(
                {
                    "id": f"{nid}:def",
                    "text": f"{name}: {summary}" if name else summary,
                    "title": name,
                    "doc_type": "glossary_term",
                    "externalToolId": str(guid),
                }
            )
    return entities, docs


def map_glossary_categories(
    categories: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Egeria glossary-category records → ``:GlossaryCategory`` entities."""
    out: list[dict[str, Any]] = []
    for c in categories or []:
        guid = c.get("guid")
        if not guid:
            continue
        out.append(
            {
                "id": f"egeria:GlossaryCategory:{guid}",
                "node_type": "GlossaryCategory",
                "name": c.get("displayName") or c.get("qualifiedName"),
                "qualifiedName": c.get("qualifiedName"),
                "summary": c.get("summary"),
                "externalToolId": str(guid),
            }
        )
    return out


def map_governance(
    definitions: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Egeria governance-definition records → ``:GovernanceRule`` entities + docs."""
    entities: list[dict[str, Any]] = []
    docs: list[dict[str, Any]] = []
    for d in definitions or []:
        guid = d.get("guid")
        if not guid:
            continue
        nid = f"egeria:GovernanceRule:{guid}"
        name = d.get("displayName") or d.get("qualifiedName")
        summary = d.get("summary") or d.get("description")
        entities.append(
            {
                "id": nid,
                "node_type": "GovernanceRule",
                "name": name,
                "qualifiedName": d.get("qualifiedName"),
                "summary": summary,
                "typeName": d.get("typeName"),
                "domain": d.get("domainIdentifier") or d.get("domain"),
                "externalToolId": str(guid),
            }
        )
        if summary:
            docs.append(
                {
                    "id": f"{nid}:def",
                    "text": f"{name}: {summary}" if name else summary,
                    "title": name,
                    "doc_type": "governance_rule",
                    "externalToolId": str(guid),
                }
            )
    return entities, docs


def map_assets(assets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Egeria asset records → ``:DataAsset`` entities."""
    out: list[dict[str, Any]] = []
    for a in assets or []:
        guid = a.get("guid")
        if not guid:
            continue
        out.append(
            {
                "id": _asset_id(guid),
                "node_type": "DataAsset",
                "name": a.get("displayName") or a.get("qualifiedName"),
                "qualifiedName": a.get("qualifiedName"),
                "typeName": a.get("typeName"),
                "summary": a.get("summary"),
                "confidentialityLevel": a.get("confidentialityLevel"),
                "externalToolId": str(guid),
            }
        )
    return out


def map_lineage(
    flows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Egeria DataFlow edge records → lightweight ``:DataAsset`` endpoints + ``:flowsTo`` edges.

    Each flow: ``{source, target, label, sourceName, targetName, sourceType, targetType}``
    with GUIDs in ``source``/``target`` (see ``EgeriaApi.list_data_flows``).
    """
    endpoints: dict[str, dict[str, Any]] = {}
    rels: list[dict[str, Any]] = []
    for f in flows or []:
        s_guid, t_guid = f.get("source"), f.get("target")
        if not s_guid or not t_guid:
            continue
        s_id, t_id = _asset_id(s_guid), _asset_id(t_guid)
        endpoints.setdefault(
            s_id,
            {
                "id": s_id,
                "node_type": "DataAsset",
                "name": f.get("sourceName"),
                "typeName": f.get("sourceType"),
                "externalToolId": str(s_guid),
            },
        )
        endpoints.setdefault(
            t_id,
            {
                "id": t_id,
                "node_type": "DataAsset",
                "name": f.get("targetName"),
                "typeName": f.get("targetType"),
                "externalToolId": str(t_guid),
            },
        )
        rels.append({"source": s_id, "target": t_id, "relationship": "flowsTo"})
    return list(endpoints.values()), rels


# ── high-level ingest entry points (Wire-First + default-on) ─────────────────
async def ingest_catalog(
    api: Any,
    *,
    ingest: KnowledgeIngest | None = None,
) -> dict[str, int]:
    """List the Egeria catalog via ``api`` and push it into the KG (typed + docs + lineage).

    Pulls glossary terms/categories, governance definitions, assets, and DataFlow
    lineage edges, maps them to OWL nodes/edges/documents, and writes them. Every
    Individual source reads may degrade to ``[]``; native write failures propagate.
    """
    entities: list[dict[str, Any]] = []
    relationships: list[dict[str, Any]] = []
    documents: list[dict[str, Any]] = []

    def _safe(fn: Any) -> list[dict[str, Any]]:
        try:
            return fn() or []
        except Exception as e:  # noqa: BLE001 — one source empty must not abort
            logger.debug("KG ingest source failed: error_type=%s", type(e).__name__)
            return []

    term_ents, term_docs = map_glossary_terms(_safe(api.list_glossary_terms))
    entities += term_ents
    documents += term_docs
    entities += map_glossary_categories(_safe(api.list_glossary_categories))
    gov_ents, gov_docs = map_governance(_safe(api.list_governance_definitions))
    entities += gov_ents
    documents += gov_docs
    entities += map_assets(_safe(api.list_assets))
    flow_ents, flow_rels = map_lineage(_safe(api.list_data_flows))
    entities += flow_ents
    relationships += flow_rels

    # A lineage endpoint may re-reference an asset already listed by
    # list_assets(); the ChangeEnvelope write path rejects duplicate node ids,
    # so keep the first (richer, directly-catalogued) record per id.
    seen_ids: set[str] = set()
    deduped_entities: list[dict[str, Any]] = []
    for entity in entities:
        entity_id = entity.get("id")
        if entity_id in seen_ids:
            continue
        seen_ids.add(entity_id)
        deduped_entities.append(entity)
    entities = deduped_entities

    node_res = await ingest_entities(entities, relationships, ingest=ingest)
    doc_res = (
        await ingest_documents(documents, ingest=ingest) if documents else {"nodes": 0}
    )
    return {
        "nodes": node_res["nodes"],
        "edges": node_res["edges"],
        "documents": doc_res["nodes"],
    }


# ── KG node id → Egeria GUID (reverse of the GUID→node-id mapping above) ─────
def asset_for_kg_node(api: Any, node_id: str) -> dict[str, Any]:
    """Resolve a KG node id to its Egeria GUID.

    CONCEPT:EA-KG.compute.kg-node-egeria-guid-lookup — KG Node → Egeria GUID.
    The reverse direction of this module's ``egeria:<class>:<guid>`` mapping
    (``_asset_id`` et al, used by :func:`map_assets`/:func:`map_lineage`): every
    KG node id here follows ``<domain>:<class>:<externalId>`` (baseline's
    Wire-First convention). When ``domain == "egeria"``, ``externalId`` already
    IS the Egeria GUID (this module's own convention) and is confirmed to exist
    via :meth:`EgeriaApi.get_element`. Otherwise ``externalId`` is treated as a
    qualifiedName — e.g. ``DEC-CA-05``'s ``iceberg://<catalog>/<ns>/<table>@
    <snapshot>`` dataset-naming rule, the node-id convention this package
    proposes (shared with, not binding on, CA-25/CA-30/CA-40; see
    ``egeria_mcp.connector_sources``'s ``review_todos``) — and resolved via
    :meth:`EgeriaApi.find_asset` (exact qualifiedName match). Read-only.
    """
    parts = (node_id or "").split(":", 2)
    if len(parts) != 3 or not all(parts):
        return {
            "error": "malformed_node_id",
            "node_id": node_id,
            "expected_format": "<domain>:<class>:<externalId>",
        }
    domain, node_class, external_id = parts

    if domain == "egeria":
        el = api.get_element(external_id) or {}
        if not el or el.get("error") or el.get("httpCode") not in (None, 200):
            return {"error": "not_found", "node_id": node_id, "guid": None}
        return {
            "node_id": node_id,
            "node_class": node_class,
            "guid": external_id,
            "qualifiedName": el.get("qualifiedName"),
        }

    guid = api.find_asset(external_id)
    if not guid:
        return {
            "error": "not_found",
            "node_id": node_id,
            "qualifiedName": external_id,
            "guid": None,
        }
    return {
        "node_id": node_id,
        "node_class": node_class,
        "guid": guid,
        "qualifiedName": external_id,
    }
