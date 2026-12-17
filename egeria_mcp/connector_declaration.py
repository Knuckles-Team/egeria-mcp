"""What Egeria provides to the core (SCION-CONNECTOR-CONTROL-R075.9).

Declared in typed code; the served ``connector://resources`` is derived from it.
"""

from __future__ import annotations

from scion_sdk.manifest.connector_declaration import (
    CapabilityClaim,
    ConnectorDeclaration,
    DashboardCard,
)
from scion_sdk.manifest.connector_profile import (
    ConnectorProfile,
    ProfileExample,
    ProfilePurpose,
    ProfileSetting,
)

PROFILE = ConnectorProfile(
    sentence=(
        "Search and maintain an Apache Egeria open-metadata catalog: assets, glossaries, "
        "governance and data lineage, and fill it from your own systems."
    ),
    asks=(
        "Find the data assets in the catalog whose name contains customer.",
        "Show the lineage upstream and downstream of the orders table.",
        "Which glossary terms are defined for the Finance glossary, and what confidentiality level applies to the payroll asset?",
    ),
    example=ProfileExample(
        tool="egeria_list_assets",
        arguments={},
        text="Returns the assets in the catalog; nothing in the catalog changes.",
    ),
    purposes=(
        ProfilePurpose(
            purpose="Find and read",
            can_do="Search the catalog for assets and every other kind of metadata element, and read one by its GUID.",
            tools=(
                "egeria_find_*",
                "egeria_asset_search",
                "egeria_get_element",
                "egeria_list_assets",
                "egeria_list_connections",
                "egeria_list_software_servers",
            ),
        ),
        ProfilePurpose(
            purpose="Lineage",
            can_do="Read the lineage graph of an asset, list data flows, and record new flows between assets.",
            tools=(
                "egeria_lineage",
                "egeria_lineage_scan",
                "egeria_list_data_flows",
                "egeria_link_data_flow",
                "egeria_assert_lineage",
                "egeria_reconcile_openlineage_asset",
            ),
        ),
        ProfilePurpose(
            purpose="Glossary",
            can_do="Read glossaries, their categories and terms, and create glossaries and terms.",
            tools=(
                "egeria_glossary_categories",
                "egeria_glossary_lookup",
                "egeria_list_glossary_categories",
                "egeria_list_glossary_terms",
                "egeria_create_glossary",
                "egeria_create_term",
            ),
        ),
        ProfilePurpose(
            purpose="Governance",
            can_do="Read governance definitions and policies, see the classifications that apply to an element, and get a policy-aware routing decision for acting on an asset.",
            tools=(
                "egeria_governance_for",
                "egeria_governed_route",
                "egeria_list_governance_definitions",
                "egeria_list_policies",
            ),
        ),
        ProfilePurpose(
            purpose="Create and classify",
            can_do="Create assets, collections and projects, apply classifications and confidentiality levels, and delete elements.",
            tools=(
                "egeria_create_asset",
                "egeria_create_collection",
                "egeria_create_project",
                "egeria_classify",
                "egeria_set_classification",
                "egeria_set_confidentiality",
                "egeria_delete_element",
            ),
        ),
        ProfilePurpose(
            purpose="Harvest and audit",
            can_do="Catalog your own systems (data stores, containers, repositories, identity, finance, CRM and more) into Egeria, link the layers together and audit the result.",
            tools=("egeria_harvest*", "egeria_reconcile", "egeria_audit"),
        ),
        ProfilePurpose(
            purpose="Knowledge graph",
            can_do="Load the catalog into the knowledge graph as typed nodes and map a graph node back to its catalog GUID.",
            tools=("egeria_ingest_catalog", "egeria_asset_for_kg_node"),
        ),
    ),
    settings=(
        ProfileSetting(
            name="EGERIA_PLATFORM_URL",
            required=True,
            meaning="URL of the Egeria platform (default https://localhost:9443).",
            example="https://egeria.example.com:9443",
        ),
        ProfileSetting(
            name="EGERIA_USER",
            required=True,
            meaning="User id to sign in to the platform with.",
            example="analyst",
        ),
        ProfileSetting(
            name="EGERIA_USER_PASSWORD",
            required=True,
            meaning="Password for that user.",
            example="<your-password>",
        ),
        ProfileSetting(
            name="EGERIA_VIEW_SERVER",
            required=False,
            meaning="Name of the view server to use (default qs-view-server).",
            example="qs-view-server",
        ),
        ProfileSetting(
            name="EGERIA_ENABLE_WRITE",
            required=False,
            meaning="Set to true to let the tools that create, classify or link catalog elements run.",
            example="true",
        ),
        ProfileSetting(
            name="EGERIA_TLS_PROFILE",
            required=False,
            meaning="Name of the TLS profile used to verify the platform certificate.",
            example="default",
        ),
    ),
)

DECLARATION = ConnectorDeclaration(
    title="Egeria",
    profile=PROFILE,
    capabilities=(
        CapabilityClaim(id="graph", tool="egeria_find_asset"),
    ),
    dashboard=DashboardCard(widget_type="egeria", name="Egeria", category="Business", icon="network", env_prefix="EGERIA"),
)
