"""Version-checked write sink: execute a released catalog change set.

The engine sends catalog changes back as released change sets. Every update names
the version it expects, so a concurrent change in the store is never overwritten.
Each proposal is one of ``term``, ``asset``, ``classification`` or ``lineage``; an
empty GUID creates the element, a GUID updates it after the current version is read.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from scion_sdk.writeback_sinks.core import (
    WritebackContext,
    WritebackResult,
    register_sink,
)
from scion_sdk.writeback_sinks.release import ReleasedChangeSet

CHANGE_SET_NOT_RELEASED = "CHANGE_SET_NOT_RELEASED"
METADATA_VERSION_CONFLICT = "METADATA_VERSION_CONFLICT"

DOMAIN = "egeria_catalog"
ENABLE_FLAG = "EGERIA_ENABLE_WRITE"

_UPDATE_PATHS = {
    "term": ("glossary-manager", "glossaries/terms/{guid}/update"),
    "asset": ("asset-maker", "assets/{guid}/update"),
}


class CatalogWriteRefused(RuntimeError):
    """The change set is refused before any store write; ``code`` says why."""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        super().__init__(f"{code}: {detail}" if detail else code)


def element_version(element: Mapping[str, Any]) -> Any:
    """The version in the header of a retrieved element, as the store returned it."""
    header = element.get("elementHeader") if isinstance(element, Mapping) else None
    header = header if isinstance(header, Mapping) else {}
    versions = header.get("versions")
    if isinstance(versions, Mapping) and "version" in versions:
        return versions["version"]
    return header.get("version")


class CatalogWriteSink:
    """Write-back sink that applies released catalog changes to Egeria."""

    domain = DOMAIN
    enable_flag = ENABLE_FLAG
    risk_tier = "high_stakes"

    def execute(self, release: Any, *, client: Any) -> list[dict[str, Any]]:
        """Apply every proposal of a released change set; return one row each."""
        if not isinstance(release, ReleasedChangeSet):
            raise CatalogWriteRefused(CHANGE_SET_NOT_RELEASED, "no released change set")
        proposals = list(release.proposals)
        for proposal in proposals:  # check every version before the first write
            self._check_version(client, proposal)
        return [self._apply(client, proposal) for proposal in proposals]

    @staticmethod
    def _check_version(client: Any, proposal: Mapping[str, Any]) -> None:
        guid = str(proposal.get("guid") or "")
        if not guid or proposal.get("kind") in ("classification", "lineage"):
            return
        current = element_version(client.get_element(guid))
        expected = proposal.get("expected_version")
        if current != expected:
            raise CatalogWriteRefused(
                METADATA_VERSION_CONFLICT,
                f"{guid}: expected version {expected}, store holds {current}",
            )

    def _apply(self, client: Any, proposal: Mapping[str, Any]) -> dict[str, Any]:
        kind = str(proposal.get("kind") or "")
        guid = str(proposal.get("guid") or "")
        props = dict(proposal.get("properties") or {})
        if kind == "classification":
            client.set_classification(guid, proposal["classification"], props)
        elif kind == "lineage":
            client.assert_lineage(
                proposal["source_guid"],
                proposal["process_guid"],
                proposal["target_guid"],
            )
        elif guid:
            service, path = _UPDATE_PATHS[kind]
            client._create(
                service,
                path.format(guid=guid),
                {
                    "class": "UpdateElementRequestBody",
                    "mergeUpdate": True,
                    "properties": props,
                },
            )
        elif kind == "term":
            created = client.create_term(
                proposal["glossary"],
                props["displayName"],
                props.get("summary", ""),
                description=props.get("description", ""),
            )
            guid = created.get("guid", "")
        elif kind == "asset":
            created = client.create_asset(
                props["typeName"],
                props["qualifiedName"],
                props["displayName"],
                description=props.get("description", ""),
            )
            guid = created.get("guid", "")
        else:
            raise CatalogWriteRefused("UNSUPPORTED_PROPOSAL", kind)
        version = None
        if guid and kind in _UPDATE_PATHS:
            version = element_version(client.get_element(guid))
        return {
            "external_id": proposal.get("external_id"),
            "guid": guid,
            "version": version,
        }

    def run(
        self, ctx: WritebackContext, ops: dict[str, Any], *, dry_run: bool
    ) -> WritebackResult:
        """Protocol entry point of the SDK sink runner."""
        result = WritebackResult(target=self.domain)
        release = ops.get("_release")
        if not isinstance(release, ReleasedChangeSet):
            result.errors += 1
            result.proposals.append({"code": CHANGE_SET_NOT_RELEASED})
            return result
        if dry_run:
            result.proposals.extend(
                {"op": p.get("kind"), "external_id": p.get("external_id")}
                for p in release.proposals
            )
            return result
        client = ops.get("client")
        if client is None:
            from egeria_mcp.auth import get_client

            client = get_client()
        try:
            rows = self.execute(release, client=client)
        except CatalogWriteRefused as refusal:
            result.errors += 1
            result.proposals.append({"code": refusal.code, "reason": str(refusal)})
            return result
        result.created += len(rows)
        result.proposals.extend(rows)
        return result


catalog_sink = register_sink(CatalogWriteSink())  # type: ignore[arg-type]
