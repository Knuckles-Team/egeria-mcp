# CONN-EGERIA-MCP-CONNECTOR-CONTENT — Implementation tasks

Governing spec: [spec.md](spec.md). Design: [plan.md](plan.md). Rows: [requirements.md](requirements.md).

Each task line reads `- [ ] T001 [P] [US1] <ID>-R012.4 description`. Order is producer first.

- [x] T001 [US1] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R001 Default content.
- [ ] T002 [US2] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002 Glossary, asset and lineage records as federated pack sources (rollup).
- [ ] T003 [US2] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.1 Records carry the instance header.
- [ ] T004 [US2] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.2 Declare the catalog record contracts.
- [ ] T005 [US2] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.3 Record and certify the catalog records.
- [ ] T006 [US2] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R002.4 Connector classes roll up to the engine catalog terms.
- [ ] T007 [US2] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003 Version-checked write sink for catalog changes (rollup).
- [ ] T008 [US2] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.1 Catalog write sink.
- [ ] T009 [US2] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.2 Catalog write refusal and evidence.
- [ ] T010 [US2] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R003.3 Register the catalog sink and prove the path.
- [x] T011 [US3] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004.1 Verify the REST contract and type names against Egeria 6.3.
- [x] T012 [US3] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004.2 Check the platform version at startup.
- [x] T013 [US3] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R004.3 Docs and examples run the current release.
- [ ] T014 [US1] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R005.1 Add the runtime coverage verification: `tests/test_runtime_coverage.py` loads the pinned OMAS universe fixture and the served tool registry and asserts that every universe operation maps to exactly one served tool; bound test `tests/test_runtime_coverage.py::test_omas_universe_is_covered` (planned).
- [ ] T015 [US1] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R006 Commit the narration source (docs/video/script.json + scene.json) and the scene content digest record.
- [ ] T016 [US1] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R007 Bind the contract test, embed the video by release asset URL in README.md and keep the digest record in step with the sources.
- [ ] T017 [US1] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R008 Commit the narration source (docs/video/script.json + scene.json) and the scene content digest record.
- [ ] T018 [US1] CONN-EGERIA-MCP-CONNECTOR-CONTENT-R009 Bind the contract test, embed the video by release asset URL in README.md and keep the digest record in step with the sources.
