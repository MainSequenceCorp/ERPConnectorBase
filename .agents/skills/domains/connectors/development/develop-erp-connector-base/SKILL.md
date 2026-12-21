---
name: develop-erp-connector-base
description: Plan, implement or review changes to ERPConnectorBase shared Python and browser packages, deployment registration and the connector authoring contract. Use for issue triage, evidence, ADRs, ontology boundaries and verification in ERPConnectorBase.
---

# Develop ERPConnectorBase

## Repository scope

First check `git rev-parse --show-toplevel` and `git remote get-url origin` against the assigned checkout and `MainSequenceCorp/ERPConnectorBase`. Stop on a mismatch. Read-only inspection of other repositories is allowed. Keep changes and execution in the assigned repository. Use published contracts, released packages and authorized APIs for integration.

Handle cross-repository dependencies only through GitHub issues. From here, search and reuse the owner's issue or file one with authorization and verified target metadata. Link `owner/repository#number` to the local issue with redacted evidence, expected and actual behavior, required interface and acceptance checks. Keep a draft if filing is unavailable. Block only dependent work and continue independent local work. Each owner handles its ADR, implementation, verification, release and issue closure. Resume dependent work after verifying the published interface locally.

## Keep the framework reusable

Use [the development protocol](references/development-protocol.md) for ownership, evidence, issue publication and architecture decisions. Read [Build an ERP connector](../../../../../../docs/build-a-connector.md) and the [lifecycle proposal](../../../../../../docs/proposed-connection-lifecycle.md). Compare with the published ERP wire contract for the supported consumer versions.

- ERPConnectorBase provides libraries and authoring guidance. It has no provider accounts, business ledger or application deployment. The Python package builds manifests, publishes deployment metadata and guards migrations. The browser package mounts the configuration site and scopes delegated requests.
- Distinguish the connector key, stable Environment installation, deployed site revision, API release and workload, admitted workflow, provider connection and consent generation. The ERP API owns catalog policy and destination authorization. The host opens the approved site. Google and Banking own credentials, provider operations, schedules and retry state.
- A manifest describes capabilities. A deployment report publishes identity. The installation switch controls eligibility. None of these substitutes for a provider grant or ERP record permission. Keep proposed activation generations and the proposed connection endpoint explicit until implemented on both sides.

## Decide and deliver

For shared transport, manifest, release, migration or connection semantics, write or amend a numbered ADR under `docs/adr/`. Link the ERP owner's issue and any published decision, identify the compatible client and server versions and record how existing installations survive rollout and rollback. Keep provider-specific behavior in the consuming connector. For ERP ontology changes, link separate issues for the API decision and the ERP frontend relationship map.

Treat `packages/python/erp_connector_base/_skills` as the packaged authoring skill source link. Keep this repository's development process outside that distribution. When changing distributed guidance, maintain the canonical guide, shared skill references and example together. Use a new version for a changed artifact, record Python and browser pins separately, and specify lockfile and vendored artifact checks in each affected consumer's issue.

## Verify the contract

Run `uv run --locked python -m unittest discover -s tests -v` and `node --test tests/transport.test.mjs` on the supported Node version. Check registration replay, stale versions, module prerequisites, denied access, transport origin and route restrictions, migration guards and skill copy isolation as applicable. Exercise compatibility here with local fixtures, including an older-client case. Track adoption and verification in each consumer's issue. Keep new consumer behavior proposed until its owner confirms it.

**Routing example.** A proposed connection path falls outside the versioned browser proxy. Link the ERP API issue and verify the published route before changing transport. Verify the browser and Vite path rules together and retain rejection of unrelated routes. A Google-only consent error belongs in a GoogleConnector issue.
