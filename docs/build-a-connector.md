# Build an ERP connector

A connector is an independently released provider application. It owns provider calls, accounts, credentials, consent, evidence normalization, and its configuration UI. The ERP API owns installation policy and the business records it accepts. Start with its published, versioned wire contract.

Read-only inspection of other repositories is allowed. Keep changes and execution in the assigned repository. Use published contracts, released packages and authorized APIs for integration. Coordinate external work through GitHub issues linked as `owner/repository#number`. Each owner implements and tests its own changes.

## Choose the boundary

Add an adapter to an existing connector when the new source shares its workflow and release lifecycle. A new bank statement format belongs in BankingConnectors. For an independently operated provider, give it a stable connector key, FastAPI release and embedded Static Site. Reuse the existing ERP intake operation when its permissions, review and write semantics fit. A new business operation belongs in its owning ERP module.

## Implement the API

Install the released `erp-connector-base` Python wheel pinned by the connector. Use `connector_manifest(key, capabilities, **extensions)` from `erp_connector_base.manifest` for the response to `GET /api/connector/v1/manifest/`. Each capability declares its supported operations and any query and result schemas. Bind the connector's routes, release identity, actor and Environment using the installed Main Sequence SDK. The manifest describes the implementation. ERP admission decides who may use a workflow.

Check current ERP admission and the provider grant before a source read. Bind any review claim to its actor, purpose, destination, installation and grant generation. Recheck those constraints at redemption. For Google manual imports, keep pending review in the connector and send the confirmed insert to the destination after any scoped lookups. Older consumers such as Finance still accept selected evidence through their intake binding. The ERP module resolves matches, authorizes the selected action and commits its records, provenance and audit. For a grant that can authorize a write, persist disconnect progress, fence the original destination generation and retry pending cleanup after a restart. Choose the provider's consent and revocation mechanism inside the connector. File sources can have a different account lifecycle from OAuth sources.

Use the connector's own MetaTables namespace and migration provider for private state. Keep model definitions, applied revisions, encryption keys, provider credentials and connection identifiers in the owning connector. Local writes must verify a ready SQLite runtime and its expected UID through `require_local_source(expected_uid)`. Deployment jobs may call `migrate_hosted(provider, source_setting)` on the active verified hosted DataSource.

## Mount the configuration site

Keep the Vite application with the connector API. Import `mountConnector` from `@dev-mainsequence/erp-connector-base` and supply the root element, configuration component, label, development flag, local host origin and Command Center origin. ERP passes the catalog display name to `ConnectorWindow` from the `./window` export. Its header shows that name once. For new screens pass `layout: "plain"` with browser package 0.1.4. The SDK page stays in place and the active view owns the only frame. Older callers that omit this option keep the card. For direct visits, `mountConnector` uses `label` as the page heading. Use the same name as the ERP catalog for `label`. The component receives a scoped iframe client. Use `connectorRequest(client, apiReleaseUid, development)` from the package's `./transport` export for `/api/connector/v1/` calls. Use `connectorViteConfig(command, apiPort, sitePort)` from `./vite` for the loopback proxy. The site build binds its own API release with `VITE_CONNECTOR_FASTAPI_RELEASE_UID`.

The ERP host launches and attaches the configuration frame. The child verifies the top window, applies its theme and locale, and obtains delegated credentials from Command Center. Configure the exact approved ERP parent origin for the child release. Expose public callback paths only when the provider requires them. Keep provider setup and troubleshooting in the connector's own guide.

## Choose the screen before adding wrappers

Use the installed `erp_connector_base/build-connector-ui` skill and its `examples/configuration.tsx` before editing a view. With Python 0.1.9, run `uv run --locked erp-connector-base copy-skills --path .` in the assigned consumer. Refresh via the installer so all authors use the same patterns.

1. Choose a list, bounded table, cursor feed, detail, review or form. Give the primary task at most one enclosing surface. Keep controls, summaries and sections flat. Use one SDK tab shell when peer destinations are needed. An embedded SDK component can still draw a frame.
2. Use Command Center SDK 0.5.19 controls and semantic tokens. Import `FormField`, `ReadOnlyField` and `FieldPicker` from `@dev-mainsequence/erp-connector-base/fields`. Use the SDK locale and optional `translate` callback for SDK messages. Supply localized provider copy and `helpLabel` for context-specific help.
3. Exercise active fields and table containers with `assertConnectorLayout` from `@dev-mainsequence/erp-connector-base/testing` and the SDK page verifier. Include narrow phone, touch and desktop layouts in both themes. Preserve permissions, navigation, drafts and retry behavior.

### Show comparable results

Use Command Center `ResourceListPage` with `tablePresentation="auto"` for
a managed collection. For a bounded preview, use `DataTable` with
`presentation="auto"` and page the loaded rows with `ResourcePagination`.
For a cursor feed, append by stable source ID, keep the same token on a
failed read and show how many rows have loaded. Never treat a loaded count
as the total. Keep repeated amounts with different source IDs distinct.

Give one column primary importance. Mark status, amount with currency and
essential actions secondary so they remain visible on phones. Open one
record on row activation and restore focus to the same page and row on
return. Keep the editor and full evidence outside the result rows.
Avoid per-row forms, disclosure arrows and grids of wrapping fields.

The local testing export includes `assertConnectorResults` for populated
lists. Use the version that supplies the helper before importing it in a
consumer. For example, check the History fixture at both widths.

```js
await assertConnectorResults(frame.locator("[data-cc-data-table]"), {
  minimumWidth: 250,
  rows: 1,
  presentation: phone ? "stacked" : "table",
  columns: phone ? ["Result"] : ["Import", "Result"],
});
```

Check the primary label separately on stacked rows. Verify row activation,
return focus, long references and retry with synthetic data in the child.

## Register a deployment

Start from the [workflow example](../examples/connector.yaml). Choose concrete resource keys and names in the connector repository. Its workflow builds an image, applies any private migrations, deploys the API and site, and runs a final registration job after the required releases succeed. Include a deployed Agent in those dependencies if the connector declares one. Keep the workflow and its release identities with that connector.

The job entrypoint calls `publish_deployment(connector_key, site_name, required_module_keys=...)` from `erp_connector_base.registration`. Declare every ERP module the installation needs to operate, or pass an empty list when it has no module requirements. Declare modules used only by optional workflows through those workflows' existing admission rules. ERP validates the module keys and checks that the required modules and their prerequisites are active before it enables the installation.

The client uses its branch context to find its configuration site, resolves the ERP API in the same Environment, and publishes the site's origin, release UID, active revision and required modules. It publishes a valid site before optional references. For `ERP_CONNECTOR_MCP_RESOURCE_RELEASE_UID` and `ERP_CONNECTOR_AGENT_UID`, an unset value preserves the current reference and `withdraw` explicitly clears it. A failed optional update leaves the registered site available. Re-run against current deployment metadata after resolving a conflict. ERP checks the publisher and controls the installation switch.

## Install and verify a release

For a connector that supports the ERP development launcher, export `development`, `createCredentials()` and `environment(context)` from the connector's `scripts/erp-local.mjs`. The development descriptor supplies its API entrypoint, migration command and distinct loopback API/site ports. Generate only that connector's fixture identities and keys. Return the environment for each process separately so private provider keys stay in the connector. Request host-side fixture release IDs and workflow bindings through an ERP frontend issue. Test the descriptor in the connector checkout with local fixtures. Hosted installations enter the catalog through verified publication.

This registration job supplies the connector key and the deployed site's name.

```python
from erp_connector_base.registration import publish_deployment

if __name__ == "__main__":
    publish_deployment("example", "Example configuration", required_module_keys=[])
```

Each connector pins the Python wheel and npm tarball from the same Base release in its dependency manifests and locks. Google and Banking carry these small artifacts in `vendor/` so a clean connector checkout can build independently. The Base owner builds both artifacts together and gives changed artifacts a new version. Each connector owner updates and verifies its own pins.

Run only the assigned repository's tests with local fixtures, released artifacts or authorized APIs. Verify registration, identical replay, optional references, unauthorized callers and stale versions against ERP. Use a local host fixture or authorized published host to run the embedded site, check its paired API target, and verify a denied or closed frame. Exercise an admitted and denied actor, provider setup, a reviewed business operation and disconnect. For claim-based intake, exercise a stale claim and a concurrent disconnect. Check that updating one connector preserves the installation switch using fixtures for previous versions. Track any required host or other consumer verification through the respective owners' issues.

Use disposable fixtures and verify the local MetaTables mode, ready SQLite bootstrap and expected DataSource before writes. Platform deployment or a triggering push, tag or workflow requires explicit approval after local verification.

The [proposed connection and job lifecycle](proposed-connection-lifecycle.md) tracks the reserved connection entrypoint separately from the implemented interface.
