# CONN-EGERIA-MCP-CONNECTOR-CONTENT — Test specification

Governing spec: [spec.md](spec.md).

| Test ID | Requirement | Proving test | Expected observation |
|---|---|---|---|
| T-001 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R001` | `tests/test_default_content_surfaces.py`, `tests/test_ontology_one_schema.py` | The listings include the packaged skills, ontology and prompts. |
| T-002 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006` | `tests/test_repo_video_source.py::test_the_video_source_shape_is_valid` |
| T-003 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006` | `tests/test_repo_video_source.py::test_the_video_source_stays_inside_the_sentence_ceiling` |
| T-004 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006` | `tests/test_repo_video_source.py::test_the_video_source_names_its_grounding` |
| T-005 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006` | `tests/test_repo_video_source.py::test_the_video_source_holds_no_private_content` |
| T-006 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007` | `tests/test_repo_video_source.py::test_the_scene_content_digest_matches_the_sources` |
| T-007 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007` | `tests/test_repo_video_source.py::test_the_readme_links_the_video_by_release_asset_url` |
| T-008 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008` | `tests/test_repo_video_source.py::test_the_video_source_shape_is_valid` |
| T-009 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008` | `tests/test_repo_video_source.py::test_the_video_source_stays_inside_the_sentence_ceiling` |
| T-010 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008` | `tests/test_repo_video_source.py::test_the_video_source_names_its_grounding` |
| T-011 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008` | `tests/test_repo_video_source.py::test_the_video_source_holds_no_private_content` |
| T-012 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R009` | `tests/test_repo_video_source.py::test_the_scene_content_digest_matches_the_sources` |
| T-013 | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R009` | `tests/test_repo_video_source.py::test_the_readme_links_the_video_by_release_asset_url` |

## Rows awaiting bound tests

- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002`: planned proof `tests/test_access_contracts.py::test_catalog_contracts_certified`. Expected: Rollup closes when `.1` to `.4` are verified. Root test: `tests/test_access_contracts.py::test_catalog_contracts_certified`.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.1`: planned proof `tests/test_instance_header.py::test_records_keep_guid_type_and_version`. Expected: Each mapped record holds the four header fields.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.2`: planned proof `tests/test_access_contracts.py::test_catalog_contracts_certified`. Expected: Each contract names an existing tool.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.3`: planned proof `tests/test_access_contracts.py::test_catalog_recordings_validate`. Expected: A recording without `version` fails certification.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.4`: planned proof `tests/test_ontology_rollup.py::test_catalog_classes_roll_up_to_engine_terms`. Expected: Every catalog class has one engine ancestor.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003`: planned proof `tests/test_catalog_write_sink.py::test_released_changes_apply_with_version_check`. Expected: Rollup closes when `.1` to `.3` are verified. Root test: `tests/test_catalog_write_sink.py::test_released_changes_apply_with_version_check`.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.1`: planned proof `tests/test_catalog_write_sink.py::test_released_changes_apply_with_version_check`. Expected: A released create and a released update each make one store call.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.2`: planned proof `tests/test_catalog_write_sink.py::test_version_conflict_refuses_without_write`. Expected: A version conflict makes no write call.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.3`: planned proof `tests/test_catalog_write_sink.py::test_registered_sink_round_trips_version`. Expected: The read-back version is one higher.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004`: planned proof `tests/test_egeria_63_contract.py::test_tools_round_trip_against_the_63_type_system`. Expected: Rollup closes when `.1` to `.3` are verified.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004.1`: planned proof `tests/test_egeria_63_contract.py::test_tools_round_trip_against_the_63_type_system`. Expected: Recorded 6.3 fixtures round-trip; a removed type yields `UNSUPPORTED_TYPE`.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004.2`: planned proof `tests/test_egeria_63_contract.py::test_older_platform_refuses_writes_and_names_versions`. Expected: A 5.x platform refuses writes with `PLATFORM_VERSION_UNSUPPORTED` and makes no write call.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004.3`: planned proof `tests/test_egeria_63_contract.py::test_docs_name_no_5x_platform`. Expected: No `egeria-platform:5.` reference remains in docs.

## Row test entries

- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008`: `tests/test_repo_video_source.py::test_the_video_source_shape_is_valid` (with the ceiling, grounding and privacy tests beside it): the committed source validates against its shape, stays inside the sentence ceiling, names the document each sentence echoes, and holds no private content.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R009`: `tests/test_repo_video_source.py::test_the_scene_content_digest_matches_the_sources` (with the release-asset embed test beside it): the recorded scene content digest matches the committed scene sources, and the README links the video by release asset URL.

- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006`: `tests/test_repo_video_source.py::test_the_video_source_shape_is_valid` (with the ceiling, grounding and privacy tests beside it): the committed source validates against its shape, stays inside the sentence ceiling, names the document each sentence echoes, and holds no private content.
- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007`: `tests/test_repo_video_source.py::test_the_scene_content_digest_matches_the_sources` (with the release-asset embed test beside it): the recorded scene content digest matches the committed scene sources, and the README links the video by release asset URL.

- `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1`: `tests/test_runtime_coverage.py::test_omas_universe_is_covered` (planned; the verification change adds the test): every operation of the pinned universe fixture maps to exactly one served tool, and the test fails while listing any uncovered operation.


## Failure modes

| Row | Invalid input | Missing dependency | Concurrency or race | Partial failure | Retry and idempotency | Timeout or limit | Authz boundary | Upgrade, migration, rollback |
|---|---|---|---|---|---|---|---|---|
| `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1` | n/a: the test validates the pinned universe fixture before it maps anything | n/a: the test input is the pinned universe fixture; a missing fixture refuses the verification before any claim is made | n/a: the verification is a single test pass over a static registry; no runtime state | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1` (a partially mapped surface fails the test; coverage is all-or-nothing) | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1` (the mapping is deterministic: same fixture and registry, same result) | n/a: no runtime limit; the fixture is bounded by the pinned universe | n/a: the tool surface is the boundary; the verification reads the registry, not the server | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1` (a new OMAS universe version re-records the fixture and re-proves the row) |
| `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006` | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006` (an empty sentence or a broken palette color refuses, named by the bound test) | n/a: the bound test reads no external service | n/a: one test process reads the files | n/a: validation refuses before any upload | n/a: the suite reruns identically | n/a: the suite bounds the run | n/a: the test reads the checkout only | n/a: no state persists between releases |
| `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007` | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007` (a stale digest refuses before any upload) | n/a: the README holds a plain release URL | n/a: one release cuts per version | n/a: a missing asset fails the release procedure | n/a: cutting the release is idempotent | n/a: the release procedure bounds the run | n/a: only the owner cuts a release | n/a: a removed release fails the embed check |
| `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008` | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008` (an empty sentence or a broken palette color refuses, named by the bound test) | n/a: the bound test reads no external service | n/a: one test process reads the files | n/a: validation refuses before any upload | n/a: the suite reruns identically | n/a: the suite bounds the run | n/a: the test reads the checkout only | n/a: no state persists between releases |
| `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R009` | `CONN-EGERIA-MCP-CONNECTOR-CONTENT-R009` (a stale digest refuses before any upload) | n/a: the README holds a plain release URL | n/a: one release cuts per version | n/a: a missing asset fails the release procedure | n/a: cutting the release is idempotent | n/a: the release procedure bounds the run | n/a: only the owner cuts a release | n/a: a removed release fails the embed check |
