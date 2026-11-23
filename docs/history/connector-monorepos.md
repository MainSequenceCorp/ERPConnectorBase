# Connector monorepo transition

These checks were recorded on 22 November 2026 during the Google and Banking conversion. They describe the platform as observed then. For the current authoring process, use the [connector guide](../build-a-connector.md).

## What the live platform supports

| Read-only check | Result |
| --- | --- |
| Central Main Sequence MCP `tools/list` | `code_repository.create` accepts `code_repository_type: python_vite`. `code_repository.list` can filter by that type. One visible repository of this type had an initialized, `READY` branch. |
| Existing connector identities | Both logical repositories are currently `python`. Both `main` branches are initialized and `READY` in Production. Branch-scoped `resource_release.list` returned zero visible releases for each. |
| In-place conversion | The MCP catalog exposes no repository type-change action. The repository detail API advertises `code_repository_type` as read-only on update. Adding Vite files alone leaves the platform type at `python`. |
| Static Site creation | MCP exposes `resource_release.static_site_capabilities` for both branches. It advertises Vite, a repository-relative build root, `dist` output, and SPA routing. There is no direct `resource_release.create` MCP tool. The platform creates releases by applying repository workflows. |
| Mixed workflow on both current branches | The live branch template advertises workflow API `3.0.0`. The read-only branch `validate-workflow` endpoint accepted one file with FastAPI and Static Site resources for each connector, including a site-to-API build reference. Both returned `valid: true`, zero errors and zero warnings. This verifies declaration validity. The hosted modal launch and deployment require separate verification. |

| Existing CodeRepository | Logical UID | Production main branch UID | Proposed API / Static Site workflow keys |
| --- | --- | --- | --- |
| GoogleConnector | `5d9fa735-92a5-4c94-88b5-2ca6574d4f2d` | `39341f02-00bb-4556-8c75-9eed358c182f` | `google-workspace` / `google-workspace-site` |
| BankingConnectors | `392e9d19-500a-425d-9459-9fbd13b7407e` | `1ef9c8f1-a108-4972-91de-2b4710b97f98` | `banking` / `banking-site` |
