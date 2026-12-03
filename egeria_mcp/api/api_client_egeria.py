"""Raw-REST Egeria client facade (no pyegeria runtime dependency).

``EgeriaApi`` talks to the Apache Egeria OMAG platform's View Server (OMVS) REST
surface directly with ``httpx`` — a deliberate choice over the ``pyegeria`` client
because pyegeria 6.0.x's synchronous wrappers rely on ``asyncio.get_event_loop()``,
which **raises on Python 3.14** (no implicit loop), breaking every call. Plain
``httpx`` works identically on 3.11 and 3.14, so this facade is runtime-robust.

Endpoints (verified against Egeria 6.2 and 6.3, see ``tests/fixtures/egeria_63.json``):
* token  ``POST {platform}/api/token``  → bearer JWT (body ``{userId,password}``)
* OMVS   ``{platform}/servers/{view_server}/api/open-metadata/{service}/...``
* search ``.../{service}/.../by-search-string?startFrom&pageSize`` with a
  ``SearchStringRequestBody`` — note ``searchString`` is a **regex** (use ``.*``).

It exposes the normalized ``list_*`` methods the KG ``egeria`` extractor consumes
and the granular query/write methods the MCP tools call. A failing call raises a
typed ``EgeriaUnavailableError`` / ``EgeriaApiError`` (a ``ToolError``); only a
genuine empty result returns ``[]``.
"""

from __future__ import annotations

import json as _json
import re
from typing import Any

from fastmcp.exceptions import ToolError
from scion_sdk.tls.profile import ResolvedTLSProfile
from scion_sdk.tls.resolve import resolve_tls_profile

from egeria_mcp.governed_http import governed_client

# Back-compat flag some callers/tests import; REST path needs no pyegeria.
PYEGERIA_AVAILABLE = False


class EgeriaError(ToolError):
    """Base for Egeria call failures; a ``ToolError`` so MCP clients get isError=true."""


class EgeriaUnavailableError(EgeriaError):
    """The Egeria platform is unreachable, timed out, or answered 5xx/503."""


class EgeriaApiError(EgeriaError):
    """Egeria answered but reported an error (HTTP non-2xx or in-body failure).

    Egeria REST often returns HTTP 200 with ``relatedHTTPCode`` != 200 and an
    ``exceptionClassName`` / ``exceptionErrorMessage`` in the JSON body.
    """

    def __init__(self, message: str, *, related_http_code: int | None = None):
        super().__init__(message)
        self.related_http_code = related_http_code


class EgeriaUnsupportedTypeError(EgeriaError):
    """The platform's type system does not serve this open-metadata type.

    Refusal code ``UNSUPPORTED_TYPE``; the message names the type.
    """

    code = "UNSUPPORTED_TYPE"


class EgeriaPlatformVersionError(EgeriaError):
    """The platform is older than the supported floor; writes are refused.

    Refusal code ``PLATFORM_VERSION_UNSUPPORTED``.
    """

    code = "PLATFORM_VERSION_UNSUPPORTED"


class EgeriaWriteDisabled(RuntimeError):
    """Raised when a write method is called but EGERIA_ENABLE_WRITE is false."""


# Oldest platform line the connector writes to; Egeria 6.3 refactored the type
# system and is not 5.x compatible, so there is no 5.x fallback.
SUPPORTED_FLOOR = (6, 2)
_ORIGIN_PATH = "/open-metadata/platform-services/server-platform/origin"
_VERSION_RE = re.compile(r"version\s+(\d+)\.(\d+)")
# 6.x answers an unknown type name on create with this message id.
_UNKNOWN_TYPE_MESSAGE_ID = "OMAG-COMMON-400-018"

# The one type-name table. ``TYPE_RENAMES`` maps a name an older type system
# used to the name the 6.3 type system serves (applied before the call);
# ``REMOVED_TYPES`` are names 6.3 no longer serves and fail with a typed
# ``UNSUPPORTED_TYPE`` refusal naming the type, never an empty result.
TYPE_RENAMES: dict[str, str] = {
    "KafkaTopic": "Topic",
    "DatabaseServer": "SoftwareServer",
}
REMOVED_TYPES: frozenset[str] = frozenset({"APIEndpoint"})


def resolve_type_name(type_name: str) -> str:
    """The type name the platform serves for ``type_name`` (renames applied).

    Raises :class:`EgeriaUnsupportedTypeError` for a removed type.
    """
    if type_name in REMOVED_TYPES:
        raise EgeriaUnsupportedTypeError(
            f"UNSUPPORTED_TYPE: Egeria 6.3 does not serve the type {type_name}"
        )
    return TYPE_RENAMES.get(type_name, type_name)


_SEARCH_ALL = (
    ""  # Egeria by-search-string: EMPTY string = match-all (".*" matches nothing)
)


def _slug(name: str) -> str:
    """Stable qualifiedName fragment from a display name (deterministic)."""
    return "".join(ch if ch.isalnum() else "" for ch in name.strip().title())


def _as_dict(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _element_header(el: dict) -> dict:
    return _as_dict(el.get("elementHeader"))


def _element_properties(el: dict) -> dict:
    return _as_dict(el.get("properties") or el.get("glossaryProperties") or {})


def _core_fields(el: dict, header: dict, props: dict) -> dict[str, Any]:
    """The well-known fields every flattened element carries, header values as the store returned them."""
    type_info = _as_dict(header.get("type"))
    versions = _as_dict(header.get("versions"))
    return {
        "guid": el.get("guid") or header.get("guid") or header.get("GUID"),
        "typeName": props.get("typeName")
        or type_info.get("typeName")
        or el.get("typeName"),
        "version": versions.get("version", header.get("version")),
        "updateTime": versions.get("updateTime", header.get("updateTime")),
        "displayName": props.get("displayName") or props.get("name"),
        "qualifiedName": props.get("qualifiedName"),
        "summary": props.get("summary") or props.get("description"),
    }


def _norm(el: dict) -> dict:
    """Flatten an Egeria OMVS element envelope into a flat record."""
    if not isinstance(el, dict):
        return {}
    header = _element_header(el)
    props = _element_properties(el)
    flat = _core_fields(el, header, props)
    for k, v in props.items():
        flat.setdefault(k, v)
    # surface classifications (for governance/confidentiality props downstream)
    cls = header.get("classifications")
    if cls:
        flat["classifications"] = cls
    return {k: v for k, v in flat.items() if v is not None}


class EgeriaApi:
    """Tolerant raw-REST facade over Egeria's OMVS for the MCP tools + KG extractor.

    CONCEPT:EA-KG.compute.raw-rest-omvs-facade — Raw-REST OMVS Facade. A tolerant httpx client over the View
    Server; no ``pyegeria`` runtime dep (its ``asyncio.get_event_loop()`` raises on
    3.14). Failures raise typed tool errors; only a genuine empty result is ``[]``.
    """

    def __init__(
        self,
        platform_url: str = "https://localhost:9443",
        view_server: str = "view-server",
        user_id: str | None = None,
        user_pwd: str | None = None,
        *,
        tls_profile: ResolvedTLSProfile | None = None,
        enable_write: bool = False,
        timeout: float = 120.0,
    ) -> None:
        self.platform_url = platform_url.rstrip("/")
        self.view_server = view_server
        if not user_id or not user_pwd:
            raise ValueError("Egeria user credentials are required")
        self.user_id = user_id
        self.user_pwd = user_pwd
        self.tls_profile = tls_profile or resolve_tls_profile("EGERIA")
        self.enable_write = enable_write
        self.timeout = timeout
        self._client: Any = None
        self._token: str | None = None
        self._version_cache: tuple[int, int] | None = None

    # ── HTTP plumbing ────────────────────────────────────────────────────────
    def _http(self) -> Any:
        if self._client is None:
            self._client = governed_client(
                self.platform_url,
                timeout=self.timeout,
                tls_profile=self.tls_profile,
            )
        return self._client

    def _transport_error(self, e: Exception) -> EgeriaUnavailableError:
        """Typed error for a transport failure; a timeout is reported as such."""
        err: BaseException | None = e
        while err is not None:
            if "Timeout" in type(err).__name__:
                return EgeriaUnavailableError(
                    f"Egeria platform did not answer within {self.timeout:g}s"
                )
            err = err.__cause__ or err.__context__
        return EgeriaUnavailableError(
            f"Egeria platform unreachable at {self.platform_url}: {type(e).__name__}"
        )

    def _bearer(self) -> str:
        """Fetch (and cache) a bearer token from the platform token endpoint."""
        if self._token:
            return self._token
        try:
            r = self._http().post(
                f"{self.platform_url}/api/token",
                json={"userId": self.user_id, "password": self.user_pwd},
            )
        except Exception as e:
            raise self._transport_error(e) from e
        if r.status_code >= 500:
            raise EgeriaUnavailableError(
                f"Egeria platform unavailable (token endpoint HTTP {r.status_code})"
            )
        if r.status_code >= 400:
            raise EgeriaApiError(
                f"Egeria token request rejected (HTTP {r.status_code})",
                related_http_code=r.status_code,
            )
        self._token = r.text.strip()
        return self._token

    def _platform_version(self) -> tuple[int, int]:
        """The platform's ``(major, minor)``, read once beside the token fetch."""
        if self._version_cache is not None:
            return self._version_cache
        tok = self._bearer()
        try:
            r = self._http().get(
                f"{self.platform_url}{_ORIGIN_PATH}",
                headers={"Authorization": f"Bearer {tok}"},
            )
        except Exception as e:
            raise self._transport_error(e) from e
        self._check_response(r)
        m = _VERSION_RE.search(r.text or "")
        if not m:
            raise EgeriaApiError("Egeria platform origin did not report a version")
        self._version_cache = (int(m.group(1)), int(m.group(2)))
        return self._version_cache

    def _platform_status(self) -> dict[str, Any]:
        """Platform version, the supported floor and whether writes are allowed."""
        found = self._platform_version()
        return {
            "platformVersion": f"{found[0]}.{found[1]}",
            "supportedFloor": f"{SUPPORTED_FLOOR[0]}.{SUPPORTED_FLOOR[1]}",
            "writeEnabled": self.enable_write,
            "writesAllowed": self.enable_write and found >= SUPPORTED_FLOOR,
        }

    @staticmethod
    def _check_response(r: Any) -> None:
        """Raise a typed error for non-2xx or an in-body Egeria failure.

        The single chokepoint every OMVS call passes through: 5xx -> unavailable,
        other non-2xx -> API error, and HTTP 200 with ``relatedHTTPCode`` != 200 or
        ``exceptionClassName`` in the body -> API error (503 -> unavailable).
        """
        code = r.status_code
        if code >= 500:
            raise EgeriaUnavailableError(f"Egeria platform unavailable (HTTP {code})")
        if code >= 300:
            raise EgeriaApiError(
                f"Egeria request failed (HTTP {code})", related_http_code=code
            )
        try:
            data = r.json()
        except Exception:
            return
        if not isinstance(data, dict):
            return
        related = data.get("relatedHTTPCode")
        if (isinstance(related, int) and related != 200) or data.get(
            "exceptionClassName"
        ):
            msg = (
                data.get("exceptionErrorMessage")
                or data.get("exceptionClassName")
                or "Egeria reported an error"
            )
            if isinstance(related, int) and related >= 500:
                raise EgeriaUnavailableError(f"Egeria reported HTTP {related}: {msg}")
            raise EgeriaApiError(
                f"Egeria error (relatedHTTPCode={related}): {msg}",
                related_http_code=related if isinstance(related, int) else None,
            )

    def _request(
        self, url: str, body: dict, *, check: bool = True, params: str = ""
    ) -> Any:
        """Authenticated POST; raises typed errors instead of swallowing failures."""
        tok = self._bearer()
        try:
            r = self._http().post(
                f"{url}{params}",
                headers={
                    "Authorization": f"Bearer {tok}",
                    "Content-Type": "application/json",
                },
                content=_json.dumps(body),
            )
        except Exception as e:
            raise self._transport_error(e) from e
        if check:
            self._check_response(r)
        return r

    def _omvs(self, service: str, sub_path: str) -> str:
        return (
            f"{self.platform_url}/servers/{self.view_server}"
            f"/api/open-metadata/{service}/{sub_path.lstrip('/')}"
        )

    # OMVS find responses usually key the hits as ``elements``; a few view
    # services use a typed key (``elementList``/``element``) instead.
    _ELEMENT_KEYS = ("elements", "elementList", "element")

    def _elements(self, resp: Any) -> list[dict]:
        try:
            data = resp.json()
        except Exception:
            return []
        if not isinstance(data, dict):
            return []
        for key in self._ELEMENT_KEYS:
            els = data.get(key)
            if isinstance(els, list):
                return [_norm(e) for e in els]
            if isinstance(els, dict):  # single-element envelope
                return [_norm(els)]
        return []

    def _search(
        self,
        service: str,
        sub_path: str,
        search: str = _SEARCH_ALL,
        page_size: int = 100,
        start_from: int = 0,
    ) -> list[dict]:
        """POST an OMVS by-search-string query, returning normalized records.

        Raises :class:`EgeriaUnavailableError` / :class:`EgeriaApiError` on failure;
        only a genuine empty result returns ``[]``.
        """
        url = self._omvs(service, sub_path)
        # Egeria by-search-string: empty searchString = match-all; a non-empty value
        # is a contains/regex match. The startsWith/endsWith/ignoreCase flags break
        # the empty-string match-all, so keep the body minimal.
        body: dict[str, Any] = {
            "class": "SearchStringRequestBody",
            "searchString": search or "",
        }
        if search:
            body["ignoreCase"] = True
        r = self._request(
            url, body, params=f"?startFrom={start_from}&pageSize={page_size}"
        )
        return self._elements(r)

    def _post(self, url: str, body: dict) -> Any:
        return self._request(url, body, check=False)

    # ── normalized list methods (consumed by the KG extractor) ───────────────
    def list_assets(self) -> list[dict]:
        # The asset-catalog in-domain search rejects an empty searchString (unlike
        # glossary-manager), so union a handful of broad substrings and dedupe by
        # GUID to approximate "all assets".
        seen: dict[str, dict] = {}
        # A few broad terms balance coverage vs. the view-server's per-query
        # latency (each by-search-string is a separate OMVS round-trip).
        for term in ("Server", "Data", "Coco"):
            for a in self._search(
                "asset-catalog", "assets/in-domain/by-search-string", search=term
            ):
                g = a.get("guid")
                if g and g not in seen:
                    seen[g] = a
        return list(seen.values())

    def list_glossary_terms(self) -> list[dict]:
        return self._search("glossary-manager", "glossaries/terms/by-search-string")

    def list_glossary_categories(self) -> list[dict]:
        return self._search(
            "glossary-manager", "glossaries/categories/by-search-string"
        )

    def list_governance_definitions(self) -> list[dict]:
        return self._search(
            "governance-officer", "governance-definitions/by-search-string"
        )

    def list_software_servers(self) -> list[dict]:
        # Software servers surface as assets of a server type in the catalog.
        return [
            a
            for a in self.list_assets()
            if "server" in str(a.get("typeName", "")).lower()
        ]

    def list_connections(self) -> list[dict]:
        return self._search(
            "asset-catalog", "assets/in-domain/by-search-string", search="Connection"
        )

    def list_data_flows(self) -> list[dict]:
        """Enumerate ``DataFlow`` lineage edges across the catalogue.

        CONCEPT:EA-KG.compute.bidirectional-kg-federation-powers — Bidirectional KG Federation. Powers KG federation: the
        ``egeria`` extractor turns these into ``flowsTo`` /
        ``dependsOn`` edges. Each record is ``{source, target, label, sourceName,
        targetName, sourceType, targetType}`` (GUIDs in source/target). Scans the
        low-cardinality hubs, so it captures every cross-layer edge without walking
        all assets.
        """
        from egeria_mcp.lineage_scan import catalog_lineage_edges

        return catalog_lineage_edges(self)

    # ── comprehensive OMVS coverage (find by-search-string per service) ───────
    # Each method targets a confirmed (view-service marker, noun) pair. They share
    # the tolerant ``_search`` plumbing (empty ``search`` = match-all), so an
    # unseeded/locked catalog degrades to ``[]`` rather than raising.
    #
    # asset-catalog — assets, connections, infrastructure, technology
    def find_data_assets(self, search: str = "") -> list[dict]:
        return self._search("asset-catalog", "data-assets/by-search-string", search)

    def find_connections(self, search: str = "") -> list[dict]:
        return self._search("asset-catalog", "connections/by-search-string", search)

    def find_connector_types(self, search: str = "") -> list[dict]:
        return self._search("asset-catalog", "connector-types/by-search-string", search)

    def find_endpoints(self, search: str = "") -> list[dict]:
        return self._search("asset-catalog", "endpoints/by-search-string", search)

    def find_infrastructure_assets(self, search: str = "") -> list[dict]:
        return self._search(
            "asset-catalog", "infrastructure-assets/by-search-string", search
        )

    def find_technology_types(self, search: str = "") -> list[dict]:
        return self._search(
            "asset-catalog", "technology-types/by-search-string", search
        )

    # asset-maker / data-designer — schema + data design
    def find_schema_types(self, search: str = "") -> list[dict]:
        return self._search("asset-maker", "schema-types/by-search-string", search)

    def find_schema_attributes(self, search: str = "") -> list[dict]:
        return self._search("asset-maker", "schema-attributes/by-search-string", search)

    def find_data_structures(self, search: str = "") -> list[dict]:
        return self._search("data-designer", "data-structures/by-search-string", search)

    def find_data_fields(self, search: str = "") -> list[dict]:
        return self._search("data-designer", "data-fields/by-search-string", search)

    def find_data_value_specifications(self, search: str = "") -> list[dict]:
        return self._search(
            "data-designer", "data-value-specifications/by-search-string", search
        )

    # collection-manager — collections + digital products
    def find_collections(self, search: str = "Collection") -> list[dict]:
        # Empty match-all on collections is slow/times out — default to a term.
        return self._search(
            "collection-manager", "collections/by-search-string", search
        )

    def find_digital_products(self, search: str = "") -> list[dict]:
        return self._search(
            "collection-manager", "digital-products/by-search-string", search
        )

    # governance-officer — governance defs + external references
    def find_external_references(self, search: str = "") -> list[dict]:
        return self._search(
            "governance-officer", "external-references/by-search-string", search
        )

    # solution-architect — supply chains, blueprints, components
    def find_information_supply_chains(self, search: str = "") -> list[dict]:
        return self._search(
            "solution-architect", "information-supply-chains/by-search-string", search
        )

    def find_solution_blueprints(self, search: str = "") -> list[dict]:
        return self._search(
            "solution-architect", "solution-blueprints/by-search-string", search
        )

    def find_solution_components(self, search: str = "") -> list[dict]:
        return self._search(
            "solution-architect", "solution-components/by-search-string", search
        )

    # my-profile — actors, roles, identities
    def find_actor_profiles(self, search: str = "") -> list[dict]:
        return self._search("my-profile", "actor-profiles/by-search-string", search)

    def find_actor_roles(self, search: str = "") -> list[dict]:
        return self._search("my-profile", "actor-roles/by-search-string", search)

    def find_user_identities(self, search: str = "") -> list[dict]:
        return self._search("my-profile", "user-identities/by-search-string", search)

    # project-manager / community-matters / location-arena
    def find_projects(self, search: str = "") -> list[dict]:
        return self._search("project-manager", "projects/by-search-string", search)

    def find_communities(self, search: str = "") -> list[dict]:
        return self._search("community-matters", "communities/by-search-string", search)

    def find_locations(self, search: str = "") -> list[dict]:
        return self._search("location-arena", "locations/by-search-string", search)

    # reference-data — valid value definitions
    def find_valid_values(self, search: str = "") -> list[dict]:
        return self._search(
            "reference-data", "valid-value-definitions/by-search-string", search
        )

    # runtime-manager — registered metadata cohorts
    def find_cohorts(self, search: str = "") -> list[dict]:
        return self._search(
            "runtime-manager", "metadata-repository-cohorts/by-search-string", search
        )

    # generic full-coverage catch-all: any open-metadata element type
    def find_metadata_elements(self, search: str = "") -> list[dict]:
        """Search across all open-metadata element types (generic find)."""
        return self._search(
            "asset-catalog", "metadata-elements/by-search-string", search
        )

    def get_element(self, guid: str) -> dict:
        """Retrieve any element by GUID (with its classifications)."""
        return self._retrieve_element(guid)

    # ── granular query methods (back the MCP read tools) ─────────────────────
    def asset_search(self, query: str, type_filter: str = "") -> list[dict]:
        recs = self._search(
            "asset-catalog",
            "assets/in-domain/by-search-string",
            search=query or _SEARCH_ALL,
        )
        if type_filter:
            tf = type_filter.lower()
            recs = [r for r in recs if tf in str(r.get("typeName", "")).lower()]
        return recs

    def glossary_lookup(self, term: str, glossary: str = "") -> list[dict]:
        return self._search(
            "glossary-manager",
            "glossaries/terms/by-search-string",
            search=term or _SEARCH_ALL,
        )

    def glossary_categories(self) -> list[dict]:
        return self.list_glossary_categories()

    def lineage(self, asset_guid: str, direction: str = "both", depth: int = 2) -> dict:
        """Return the asset lineage graph (``AssetLineageGraph``) for a GUID.

        Unwraps the response envelope to the inner graph element, which carries
        the connected edges in ``lineageLinkage`` (and ``lineageRelationships``).
        """
        url = self._omvs("asset-catalog", f"assets/{asset_guid}/as-lineage-graph")
        # Egeria's AssetLineageGraphRequestBody rejects unknown fields; send the
        # minimal valid body (it defaults effective time / traversal itself).
        r = self._request(url, {"class": "AssetLineageGraphRequestBody"})
        el = (r.json() or {}).get("element") or {}
        el.setdefault("guid", asset_guid)
        return el

    def _retrieve_element(self, guid: str) -> dict:
        """Retrieve a full asset element (incl. its classifications).

        ``asset-maker``'s retrieve is the endpoint that surfaces applied
        classifications; Egeria attaches each as a *named* ``elementHeader``
        entry (``elementHeader.confidentiality`` …), an ``ElementClassification``
        — not a ``classifications`` list.
        """
        r = self._request(
            self._omvs("asset-maker", f"assets/{guid}/retrieve"),
            {"class": "AnyTimeRequestBody"},
        )
        try:
            return (r.json() or {}).get("element") or {}
        except Exception:
            return {}

    @staticmethod
    def _classification_entry(key: str, val: dict) -> tuple[dict, int] | None:
        """One ``ElementClassification`` header entry -> (entry, conf_level).

        Returns ``None`` for a non-classification value or a structural anchor
        (not a governance classification). ``conf_level`` is ``None`` unless this
        entry is the Confidentiality classification carrying a level.
        """
        if not isinstance(val, dict) or val.get("class") != "ElementClassification":
            return None
        name = val.get("classificationName") or key
        if name.lower() in ("anchors", "anchor"):
            return None
        props = val.get("classificationProperties") or {}
        entry: dict[str, Any] = {"name": name}
        conf_level = None
        if "confidentialityLevel" in props:
            entry["level"] = props["confidentialityLevel"]
            if name.lower().startswith("confidential"):
                conf_level = props["confidentialityLevel"]
        return entry, conf_level

    @classmethod
    def _classifications_and_confidentiality(
        cls, header: dict
    ) -> tuple[list[dict], int | None]:
        """Flatten an ``elementHeader`` into ``([{name, level?}], confidentialityLevel)``."""
        classifications: list[dict] = []
        conf_level: int | None = None
        for key, val in header.items():
            parsed = cls._classification_entry(key, val)
            if parsed is None:
                continue
            entry, level = parsed
            classifications.append(entry)
            if level is not None:
                conf_level = level
        return classifications, conf_level

    def governance_for(self, element_guid: str) -> dict:
        """Return classifications + confidentiality level applying to an element.

        Flattens the named ``elementHeader`` classification entries into a simple
        ``[{name, level?}]`` list and surfaces the integer ``confidentialityLevel``
        (Egeria scale: 0 Unclassified, 1 Internal, 2 Confidential, 3 Sensitive,
        4 Restricted) that :func:`governed_route` thresholds on.
        """
        el = self._retrieve_element(element_guid)
        if not isinstance(el, dict) or "elementHeader" not in el:
            return {
                "guid": element_guid,
                "classifications": [],
                "confidentialityLevel": None,
                "httpCode": el.get("httpCode") if isinstance(el, dict) else None,
            }
        classifications, conf_level = self._classifications_and_confidentiality(
            el.get("elementHeader") or {}
        )
        return {
            "guid": element_guid,
            "classifications": classifications,
            "confidentialityLevel": conf_level,
            "httpCode": 200,
        }

    def list_policies(self, domain: str = "") -> list[dict]:
        recs = [
            r
            for r in self.list_governance_definitions()
            if "principle" not in str(r.get("typeName", "")).lower()
        ]
        if domain:
            dl = domain.lower()
            recs = [r for r in recs if dl in str(r.get("domain", "")).lower()]
        return recs

    # ── idempotency finders (match by qualifiedName) ─────────────────────────
    def find_glossary(self, qualified_name: str) -> str | None:
        """Return the GUID of an existing glossary by qualifiedName, or None."""
        for el in self._search(
            "collection-manager", "collections/by-search-string", search=qualified_name
        ):
            if el.get("qualifiedName") == qualified_name:
                return el.get("guid")
        return None

    def find_term(self, qualified_name: str) -> str | None:
        """Return the GUID of an existing glossary term by qualifiedName, or None."""
        for el in self._search(
            "glossary-manager",
            "glossaries/terms/by-search-string",
            search=qualified_name,
        ):
            if el.get("qualifiedName") == qualified_name:
                return el.get("guid")
        return None

    def find_asset(self, qualified_name: str) -> str | None:
        """Return the GUID of an existing asset by qualifiedName, or None."""
        for el in self._search(
            "asset-catalog", "assets/in-domain/by-search-string", search=qualified_name
        ):
            if el.get("qualifiedName") == qualified_name:
                return el.get("guid")
        return None

    # ── write methods (gated by enable_write) ────────────────────────────────
    def _require_write(self) -> None:
        if not self.enable_write:
            raise EgeriaWriteDisabled(
                "Egeria writes are disabled — set EGERIA_ENABLE_WRITE=true to enable."
            )
        found = self._platform_version()
        if found < SUPPORTED_FLOOR:
            raise EgeriaPlatformVersionError(
                f"PLATFORM_VERSION_UNSUPPORTED: found Egeria {found[0]}.{found[1]}, "
                f"required {SUPPORTED_FLOOR[0]}.{SUPPORTED_FLOOR[1]} or newer"
            )

    def _create(self, service: str, sub_path: str, body: dict) -> dict:
        """POST a create request; return ``{guid?, httpCode, error?}``."""
        self._require_write()
        r = self._post(self._omvs(service, sub_path), body)
        if r.status_code >= 500:
            self._check_response(r)  # platform down -> typed error, not a dict
        out: dict[str, Any] = {"httpCode": r.status_code}
        try:
            j = r.json() or {}
        except Exception:
            out["body"] = r.text[:300]
            return out
        if j.get("exceptionErrorMessageId") == _UNKNOWN_TYPE_MESSAGE_ID:
            params = j.get("exceptionErrorMessageParameters") or ["?"]
            raise EgeriaUnsupportedTypeError(
                f"UNSUPPORTED_TYPE: the platform does not serve the type {params[0]}"
            )
        if j.get("guid"):
            out["guid"] = j["guid"]
        if j.get("exceptionErrorMessage"):
            out["error"] = j["exceptionErrorMessage"]
        return out

    def create_glossary(
        self,
        display_name: str,
        description: str = "",
        *,
        usage: str = "",
        language: str = "English",
    ) -> dict:
        """Create (or reuse) a business glossary; returns ``{guid, reused?}``."""
        qn = f"Glossary::{_slug(display_name)}"
        self._require_write()  # refuse before any read when writes are off
        existing = self.find_glossary(qn)
        if existing:
            return {"guid": existing, "httpCode": 200, "reused": True}
        res = self._create(
            "collection-manager",
            "collections",
            {
                "class": "NewElementRequestBody",
                "isOwnAnchor": True,
                "properties": {
                    "class": "GlossaryProperties",
                    "displayName": display_name,
                    "qualifiedName": qn,
                    "description": description,
                    "usage": usage,
                    "language": language,
                },
            },
        )
        res["qualifiedName"] = qn
        return res

    def create_term(
        self, glossary: str, name: str, definition: str = "", *, description: str = ""
    ) -> dict:
        """Create (or reuse) a glossary term anchored to ``glossary`` (its GUID).

        ``definition`` populates the term ``summary``; ``description`` the longer
        prose. Returns ``{guid, reused?}``.
        """
        qn = f"Term::{_slug(name)}"
        self._require_write()  # refuse before any read when writes are off
        existing = self.find_term(qn)
        if existing:
            return {"guid": existing, "httpCode": 200, "reused": True}
        res = self._create(
            "glossary-manager",
            "glossaries/terms",
            {
                "class": "NewElementRequestBody",
                "parentGUID": glossary,
                "parentRelationshipTypeName": "CollectionMembership",
                "isOwnAnchor": True,
                "parentAtEnd1": True,
                "properties": {
                    "class": "GlossaryTermProperties",
                    "qualifiedName": qn,
                    "displayName": name,
                    "summary": definition,
                    "description": description,
                },
            },
        )
        res["qualifiedName"] = qn
        return res

    def create_asset(
        self,
        type_name: str,
        qualified_name: str,
        display_name: str,
        *,
        description: str = "",
        deployed_implementation_type: str = "",
        confidentiality_level: int | None = None,
        additional_properties: dict | None = None,
    ) -> dict:
        """Create (or reuse) a data asset, optionally classified at creation.

        ``type_name`` is an Egeria open-metadata asset type (e.g.
        ``SoftwareServer``, ``RelationalDatabase``, ``DeployedDatabaseSchema``,
        ``Topic``). When ``confidentiality_level`` is given the asset is born
        with a ``Confidentiality`` classification at that level. Returns
        ``{guid, reused?}``.
        """
        self._require_write()  # refuse before any read when writes are off
        type_name = resolve_type_name(type_name)
        existing = self.find_asset(qualified_name)
        if existing:
            if confidentiality_level is not None:
                self.set_confidentiality(existing, confidentiality_level)
            return {"guid": existing, "httpCode": 200, "reused": True}
        props: dict[str, Any] = {
            "class": "AssetProperties",
            "typeName": type_name,
            "qualifiedName": qualified_name,
            "displayName": display_name,
            "description": description,
        }
        if deployed_implementation_type:
            props["deployedImplementationType"] = deployed_implementation_type
        if additional_properties:
            # Free-form map on Referenceable — accepted for any type (unlike
            # extendedProperties, which Egeria validates against the type def).
            props["additionalProperties"] = {
                k: str(v) for k, v in additional_properties.items()
            }
        body: dict[str, Any] = {
            "class": "NewElementRequestBody",
            "isOwnAnchor": True,
            "properties": props,
        }
        if confidentiality_level is not None:
            body["initialClassifications"] = {
                "Confidentiality": {
                    "class": "ConfidentialityProperties",
                    "confidentialityLevel": confidentiality_level,
                    "confidence": 100,
                    "statusIdentifier": 1,
                }
            }
        res = self._create("asset-maker", "assets", body)
        res["qualifiedName"] = qualified_name
        return res

    def set_confidentiality(self, element_guid: str, level: int) -> dict:
        """Apply/refresh a ``Confidentiality`` classification at ``level`` (0–4)."""
        res = self._create(
            "classification-explorer",
            f"elements/{element_guid}/confidentiality",
            {
                "class": "NewClassificationRequestBody",
                "properties": {
                    "class": "ConfidentialityProperties",
                    "confidentialityLevel": level,
                    "confidence": 100,
                    "statusIdentifier": 1,
                },
            },
        )
        res["level"] = level
        return res

    # Back-compat alias for the generic MCP classify tool.
    def classify(self, element_guid: str, classification: str, properties: dict) -> Any:
        if classification.lower().startswith("confidential"):
            level = int((properties or {}).get("confidentialityLevel", 0))
            return self.set_confidentiality(element_guid, level)
        return self._create(
            "classification-explorer",
            f"elements/{element_guid}/{classification.lower()}",
            {"class": "NewClassificationRequestBody", "properties": properties or {}},
        )

    def link_data_flow(
        self,
        source_guid: str,
        target_guid: str,
        *,
        label: str = "",
        description: str = "",
    ) -> dict:
        """Create a ``DataFlow`` lineage edge ``source → target``."""
        sub = (
            f"from-elements/{source_guid}/via/DataFlow/to-elements/{target_guid}/attach"
        )
        props: dict[str, Any] = {"class": "DataFlowProperties"}
        if label:
            props["label"] = label
        if description:
            props["description"] = description
        return self._create(
            "lineage-linker",
            sub,
            {"class": "NewRelationshipRequestBody", "properties": props},
        )

    def assert_lineage(
        self, source_guid: str, process_guid: str, target_guid: str
    ) -> Any:
        """Assert source → process → target as two ``DataFlow`` edges."""
        return {
            "edges": [
                self.link_data_flow(source_guid, process_guid, label="produces"),
                self.link_data_flow(process_guid, target_guid, label="produces"),
            ]
        }

    def create_collection(
        self, display_name: str, description: str = "", *, category: str = ""
    ) -> dict:
        """Create (or reuse) a collection (e.g. a digital-product folder)."""
        qn = f"Collection::{_slug(display_name)}"
        self._require_write()  # refuse before any read when writes are off
        existing = self.find_glossary(qn)  # collections share the find endpoint
        if existing:
            return {"guid": existing, "httpCode": 200, "reused": True}
        props: dict[str, Any] = {
            "class": "CollectionProperties",
            "displayName": display_name,
            "qualifiedName": qn,
            "description": description,
        }
        if category:
            props["collectionType"] = category
        res = self._create(
            "collection-manager",
            "collections",
            {
                "class": "NewElementRequestBody",
                "isOwnAnchor": True,
                "properties": props,
            },
        )
        res["qualifiedName"] = qn
        return res

    def create_project(self, display_name: str, description: str = "") -> dict:
        """Create (or reuse) a project."""
        qn = f"Project::{_slug(display_name)}"
        res = self._create(
            "project-manager",
            "projects",
            {
                "class": "NewElementRequestBody",
                "isOwnAnchor": True,
                "properties": {
                    "class": "ProjectProperties",
                    "name": display_name,
                    "qualifiedName": qn,
                    "description": description,
                },
            },
        )
        res["qualifiedName"] = qn
        return res

    def set_classification(
        self, element_guid: str, classification: str, properties: dict | None = None
    ) -> dict:
        """Apply any classification to an element (generic).

        ``Confidentiality`` is routed through :meth:`set_confidentiality` so the
        ``confidentialityLevel`` bean field is set correctly.
        """
        return self.classify(element_guid, classification, properties or {})

    def delete_element(self, element_guid: str) -> dict:
        """Delete an asset element by GUID."""
        return self._create(
            "asset-maker",
            f"assets/{element_guid}/delete",
            {"class": "DeleteElementRequestBody"},
        )
