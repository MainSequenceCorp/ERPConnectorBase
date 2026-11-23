# ERPConnectorBase

Shared packages and authoring guidance for independently released ERP provider connectors. GoogleConnector and BankingConnectors consume these packages. ERP retains the catalog and canonical HTTP contract.

- [Build an ERP connector](docs/build-a-connector.md)
- [Python library](packages/python) for deployment registration, manifests, and migration guards
- [Browser library](packages/web) for the embedded configuration site, delegated requests and Vite loopback proxy
- [Workflow example](examples/connector.yaml) and [development skill](.agents/skills/erp_connector_base/build-erp-connectors/SKILL.md)
- [Local verification of Base 0.1.0](docs/verification-0.1.0.md)

## Install the authoring skill in a connector

From the consuming connector checkout, run the command from its locked Python environment.

```sh
uv run --locked erp-connector-base copy-skills --path .
```

The Main Sequence SDK copies the bundled skills into `.agents/skills/erp_connector_base/` and records the installed Python package version in `PINNED_FROM.txt`. Agents can open `build-erp-connectors/SKILL.md` there with its authoring guide and workflow example. Run the command again after upgrading Base. Add `--dry-run --json` to inspect the destination, version and skill names before writing.

## Build and verify

From the repository root, build the distributable Python wheel with `SOURCE_DATE_EPOCH=315532800 uv build --wheel packages/python --out-dir dist` and the browser tarball with `npm pack ./packages/web --pack-destination dist` after creating `dist/`. For a pip installation from a consumer checkout, supply its wheel directory with `--find-links vendor`. For uv and npm, use the consumer lockfiles.

The repository root includes the Python library as a uv workspace member. Run `uv run --locked python -m unittest discover -s tests -v` for the shared Python suite and `node --test tests/transport.test.mjs` with Node 24 for the browser-package contract tests. Each connector also runs its own integration and browser tests. The example workflow lives outside the platform workflow directory. The concrete connectors publish deployments to ERP.
