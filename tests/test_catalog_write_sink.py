"""CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003: released catalog changes apply with a version check."""

import asyncio
import json

import httpx
import pytest
from scion_sdk.writeback_sinks import core, get_sink, runner
from scion_sdk.writeback_sinks.release import fetch_release

from egeria_mcp.api.api_client_egeria import EgeriaApi
from egeria_mcp.writeback_sink import (
    CHANGE_SET_NOT_RELEASED,
    METADATA_VERSION_CONFLICT,
    CatalogWriteRefused,
    CatalogWriteSink,
)

FX = json.loads(
    (
        __import__("pathlib").Path(__file__).parent / "fixtures" / "egeria_63.json"
    ).read_text()
)
TERM = "3f1c0a9e-5a1b-4d9a-8e55-0c1d2e3f4a51"


class _Store:
    """One term whose version rises on every update; records every request."""

    def __init__(self, version: int = 3) -> None:
        self.version = version
        self.summary = "A party that buys."
        self.calls: list[tuple[str, str]] = []

    def _element(self) -> dict:
        return {
            "elementHeader": {
                "guid": TERM,
                "type": {"typeName": "GlossaryTerm"},
                "versions": {"version": self.version, "updateTime": "t"},
            },
            "properties": {
                "displayName": "Customer",
                "qualifiedName": "Term::Customer",
                "summary": self.summary,
            },
        }

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        self.calls.append((request.method, path))
        if path == "/api/token":
            return httpx.Response(200, text="tok")
        if path.endswith("/server-platform/origin"):
            return httpx.Response(200, text=FX["platform_origin_63"])
        if path.endswith("/retrieve"):
            return httpx.Response(
                200,
                json={
                    "class": "OpenMetadataRootElementResponse",
                    "relatedHTTPCode": 200,
                    "element": self._element(),
                },
            )
        if path.endswith("/by-search-string"):
            return httpx.Response(
                200,
                json={
                    "class": "ElementsResponse",
                    "relatedHTTPCode": 200,
                    "elements": [self._element()],
                },
            )
        if path.endswith("/update"):
            body = json.loads(request.content)
            self.summary = body["properties"].get("summary", self.summary)
            self.version += 1
            return httpx.Response(
                200, json={"class": "VoidResponse", "relatedHTTPCode": 200}
            )
        raise AssertionError(f"unexpected request {path}")

    def writes(self) -> list[tuple[str, str]]:
        return [c for c in self.calls if c[1].endswith("/update")]


def _api(monkeypatch, store: _Store) -> EgeriaApi:
    api = EgeriaApi(
        platform_url="https://egeria.invalid:9443",
        user_id="u",
        user_pwd="p",
        enable_write=True,
    )
    client = httpx.Client(transport=httpx.MockTransport(store))
    monkeypatch.setattr(EgeriaApi, "_http", lambda self: client)
    return api


def _update(expected: int, summary: str = "Revised.") -> dict:
    return {
        "id": "wp:1",
        "external_id": "ext:1",
        "kind": "term",
        "guid": TERM,
        "expected_version": expected,
        "properties": {"summary": summary},
    }


class _Transport:
    def __init__(self, proposals):
        self.proposals = proposals

    async def log(self, op):
        queue = op["computation"]["queue_id"]
        return {
            "result": "released",
            "change_set": {
                "change_set_id": f"changeset:{queue}",
                "proposals": self.proposals,
                "approvals": [{"approver": "someone"}],
            },
        }


def _release(proposals):
    return asyncio.run(
        fetch_release(_Transport(proposals), "changeset:q1", tenant_id="t")
    )


@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003")
@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.1")
def test_released_changes_apply_with_version_check(monkeypatch):
    store = _Store(version=3)
    api = _api(monkeypatch, store)
    rows = CatalogWriteSink().execute(_release([_update(3)]), client=api)
    assert rows == [{"external_id": "ext:1", "guid": TERM, "version": 4}]
    assert len(store.writes()) == 1
    assert store.summary == "Revised."


@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.1")
def test_released_create_makes_one_store_call():
    class _Client:
        def __init__(self):
            self.created = []

        def create_term(self, glossary, name, definition="", *, description=""):
            self.created.append((glossary, name, definition))
            return {"guid": "new-guid", "httpCode": 200}

        def get_element(self, guid):
            return {"elementHeader": {"versions": {"version": 1}}}

    client = _Client()
    proposal = {
        "external_id": "ext:9",
        "kind": "term",
        "guid": "",
        "glossary": "glossary-guid",
        "properties": {"displayName": "Order", "summary": "A purchase."},
    }
    rows = CatalogWriteSink().execute(_release([proposal]), client=client)
    assert client.created == [("glossary-guid", "Order", "A purchase.")]
    assert rows[0]["guid"] == "new-guid"
    assert rows[0]["version"] == 1


@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.2")
def test_version_conflict_refuses_without_write(monkeypatch):
    store = _Store(version=5)
    api = _api(monkeypatch, store)
    with pytest.raises(CatalogWriteRefused) as err:
        CatalogWriteSink().execute(_release([_update(3)]), client=api)
    assert err.value.code == METADATA_VERSION_CONFLICT
    assert store.writes() == []
    assert store.summary == "A party that buys."
    with pytest.raises(CatalogWriteRefused) as err:
        CatalogWriteSink().execute(object(), client=api)
    assert err.value.code == CHANGE_SET_NOT_RELEASED
    assert store.writes() == []


@pytest.mark.spec("CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.3")
def test_registered_sink_round_trips_version(monkeypatch, tmp_path):
    assert isinstance(get_sink("egeria_catalog"), CatalogWriteSink)
    monkeypatch.setattr(runner, "setting", lambda k, d=None, cast=None: True)
    monkeypatch.setattr(
        "scion_sdk.writeback_sinks.governed.ledger_root", lambda: tmp_path / "ledger"
    )
    store = _Store(version=3)
    api = _api(monkeypatch, store)
    before = api.glossary_lookup("Customer")[0]["version"]
    out = asyncio.run(
        runner.run_released_writeback(
            _Transport([_update(3)]),
            "egeria_catalog",
            tenant_id="t",
            change_set_id="changeset:q1",
            dry_run=False,
            client=api,
        )
    )
    assert out["proposals"][0]["version"] == before + 1
    assert api.glossary_lookup("Customer")[0]["version"] == before + 1
    assert core.get_sink("egeria_catalog") is not None
