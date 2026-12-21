# ERPConnectorBase

Shared packages and authoring guidance for independently released ERP provider connectors. GoogleConnector and BankingConnectors consume these packages. ERP retains the catalog and canonical HTTP contract.

- [Build an ERP connector](docs/build-a-connector.md)
- [Python library](packages/python) for deployment registration, manifests, and migration guards
- [Browser library](packages/web) for the embedded configuration site, delegated requests and Vite loopback proxy
- [Connector UI skill](.agents/skills/erp_connector_base/build-connector-ui/SKILL.md), [screen examples](examples/configuration.tsx) and [fixture spacing](examples/workspace.css)
- [Workflow example](examples/connector.yaml) and [development skill](.agents/skills/erp_connector_base/build-erp-connectors/SKILL.md)
- [Local verification of Base 0.1.0](docs/verification-0.1.0.md)

## Install the authoring skills in a connector

From the consuming connector checkout, run the command from its locked Python environment.

```sh
uv run --locked erp-connector-base copy-skills --path .
```

The Main Sequence SDK copies the bundled skills into `.agents/skills/erp_connector_base/` and records the installed Python package version in `PINNED_FROM.txt`. Open `build-erp-connectors/SKILL.md` for lifecycle and registration. Use `build-connector-ui/SKILL.md` for screen selection and browser acceptance checks. Run the command again after upgrading Base. Add `--dry-run --json` to inspect the destination, version and skill names before writing.

## Build and verify

From the repository root, build the distributable Python wheel with `SOURCE_DATE_EPOCH=315532800 uv build --wheel packages/python --out-dir dist` and the browser tarball with `npm pack ./packages/web --pack-destination dist` after creating `dist/`. For a pip installation from a consumer checkout, supply its wheel directory with `--find-links vendor`. For uv and npm, use the consumer lockfiles.

The repository root includes the Python library as a uv workspace member. Run `uv run --locked python -m unittest discover -s tests -v` for the shared Python suite and `node --test tests/transport.test.mjs` with Node 24 for the browser-package contract tests. Each connector also runs its own integration and browser tests. The example workflow lives outside the platform workflow directory. The concrete connectors publish deployments to ERP.

## Verify the installed browser package

Run with Node 24, npm access to SDK 0.5.19 and Chrome. Set `CHROME_PATH` when Chrome is outside `/opt/google/chrome/chrome`. Build the tarball first and use a disposable `dist/qa` directory. The test generates its own Vite entry point and output there. Playwright intercepts every page request, including both loopback origins. No provider API or deployed application is needed.

```sh
mkdir -p dist/qa
cp examples/configuration.tsx examples/workspace.css tests/presentation.browser.mjs dist/qa/
cd dist/qa
npm install --prefix . --ignore-scripts --no-audit --no-fund \
  ../dev-mainsequence-erp-connector-base-0.1.4.tgz @dev-mainsequence/command-center-sdk@0.5.19 \
  react@19.2.7 react-dom@19.2.7 @types/react@19.2.18 @types/react-dom@19.2.3 \
  vite@8.3.8 typescript@5.9.3 playwright-core@1.58.2
node_modules/.bin/tsc --skipLibCheck --strict --noEmit --jsx react-jsx --module ESNext \
  --moduleResolution bundler --target ES2022 configuration.tsx \
  node_modules/@dev-mainsequence/erp-connector-base/embedded.tsx
node node_modules/@dev-mainsequence/command-center-sdk/cli/command-center-sdk.mjs theme audit --path node_modules/@dev-mainsequence/erp-connector-base
node node_modules/@dev-mainsequence/command-center-sdk/cli/command-center-sdk.mjs theme audit --path workspace.css
node presentation.browser.mjs
```

The Python skill ships the TSX examples. The Base browser fixture wraps `Workspace` in `.import-workspace` and uses [workspace.css](examples/workspace.css) for a constrained form and a small panel inset. A plain SDK tab panel has no built-in padding. Use the same spacing tokens in a consuming application. Review the generated `settings-*.png` screenshots alongside the SDK layout, contrast and nesting checks. See [ADR 0001](docs/adr/0001-connector-presentation.md) for compatibility and verification scope.
