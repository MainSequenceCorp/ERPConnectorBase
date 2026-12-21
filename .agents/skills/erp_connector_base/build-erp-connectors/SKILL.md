---
name: build-erp-connectors
description: Build and verify an independently deployed ERP connector using ERPConnectorBase and the canonical ERP API contract.
---

# Build an ERP connector

## Repository scope

First compare `git rev-parse --show-toplevel` and `git remote get-url origin` with the assigned root and repository. Stop on a mismatch. Read-only inspection of other repositories is allowed locally and through authorized remote tools. Keep edits, builds, tests and releases in the assigned checkout. Never clone, modify or execute another project, even through a linked path, launcher or delegation. Use published contracts, released packages and authorized APIs for integration.

Handle cross-repository dependencies only through GitHub issues. From this checkout, search and reuse the owner's issue or file one with authorization and verified target metadata. Link `owner/repository#number` to the local issue with redacted evidence, expected and actual behavior, the required interface and acceptance checks. Keep a draft if filing is unavailable. Mark dependent work blocked and continue independent work here. The owner handles its ADR, implementation, verification, release and issue closure. Resume dependent work after verifying the published interface locally.

## Implement and verify the assigned connector

Read the [connector authoring guide](references/build-a-connector.md) and the published ERP wire contract. Check which endpoints are implemented and which lifecycle changes are proposed before changing a caller.

For any embedded screen or shared control, use [Build connector UI](../build-connector-ui/SKILL.md) before choosing a layout. See its [screen examples](../build-connector-ui/examples/configuration.tsx).

Use the Base Python package for registration, manifests and guarded migration jobs. Use the Base browser package for the embedded configuration frame and its release-scoped transport. Preserve the connector's stable key, release identities, table ownership and migration history. Extend provider adapters and user-facing configuration only when assigned to their provider repository. Use the [workflow example](examples/connector.yaml) for a new service.

Run only this repository's tests with local fixtures or authorized APIs. Before mutation tests verify ready local MetaTables SQLite and the expected DataSource. Verify registration replay, access and a representative provider workflow. Obtain explicit approval after local verification before any platform rollout or triggering push, tag or workflow.
