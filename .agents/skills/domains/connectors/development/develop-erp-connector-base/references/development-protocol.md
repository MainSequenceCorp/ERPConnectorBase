# From evidence to a verified change

Use the repository's [engineering issue template](../../../../../../../.github/ISSUE_TEMPLATE/engineering-change.md) for both GitHub and broker-authored issues. The broker expects the filled Markdown body without template frontmatter or prompts. Respect the requested scope. Analysis, drafting, creating an issue, implementing, publishing and closing are separate actions.

## Repository scope

Before work, compare `git rev-parse --show-toplevel` and `git remote get-url origin` with the assigned root and `MainSequenceCorp/ERPConnectorBase`. Stop on a mismatch. Read-only inspection of other repositories is allowed. Keep changes and execution in the assigned repository. Use published contracts, released packages and authorized APIs for integration.

## Route by the decision that must change

Trace one event using local evidence and authorized API observations. Identify gaps requiring another owner's investigation in its GitHub issue. Find the first place the expected behavior diverges. Record observed versions and identify unknowns before assigning a repository. A visible symptom may belong to a different owner.

| Decision or evidence | Repository in MainSequenceCorp |
| --- | --- |
| ERP record definitions, shared mail schema, access policy, admission, validation, writes, transaction boundaries and migrations | MainSequenceERPAPI |
| ERP navigation, screens, host configuration modal, local launcher, user guides and relationship map | Main-Sequence-ERP |
| Reusable manifest, registration client, browser transport, embedding helpers, migration guards and authoring distribution | ERPConnectorBase |
| Google grants, provider reads, roster paging, model calls, extraction, original selection and private review progress | GoogleConnector |
| Bank grants and reads, booking identity, merchant interpretation, reconciliation scheduling and match proposals | BankingConnectors |

Cross-repository dependencies go through GitHub issues only. The table identifies issue owners. Keep one issue per independently verifiable outcome. Link the owner's issue as `owner/repository#number` in the local issue with redacted evidence, expected and actual behavior, the required interface or version and separate acceptance checks for each owner. If filing is unavailable or unauthorized, keep a local draft and report what is missing. Mark dependent work blocked and continue independent work here. Never bypass the dependency, copy another owner's rules locally or delegate work in another repository. Only the owner handles its ADR, implementation, verification, release and issue closure. Resume dependent work after checking the published interface locally.

## Establish evidence and file the issue

1. Confirm the repository remote, current branch and local revision. Distinguish committed source, uncommitted changes, the running build and the target Environment. Include the relevant version pair for integration defects. Never imply local edits exist at a linked commit. A path and symbol explicitly identified as local are preferable to an incorrect permalink.
2. Search open and closed issues by outcome, errors and owner, including referenced dependencies. Check registered issues with the exact branch and follow pagination. That list omits externally created issues. Supplement with GitHub issue search when available and disclose limits. Reuse an existing match and propose adding material evidence if needed.
3. Capture the smallest safe reproduction, expected and actual behavior, effect on users, observable source and receiving state. For proposed work, cite the design or capability gap and label the scenario unexecuted. Separate evidence from diagnosis. Replace identifying details with synthetic values. Exclude credentials, mailbox content, originals, personal data, bank details, prompts and private logs. Inspect links and screenshots for leaks.
4. Search or file from this checkout only. For an external issue, verify the target owner and repository using authorized GitHub issue metadata. Reuse an existing match. File only when authorized. If using the broker, verify the target branch and its exact binding through authorized metadata. Never use ERPConnectorBase's branch UID for an external issue or open the other checkout to resolve a target.
5. For local issue work, use the installed Main Sequence GitHub Issues skill where available. Resolve this checkout with `mainsequence code-repository current --debug --json`. Verify its Git branch, GitHub binding and exact `code_repository_branch_uid`. Use that UID for `github_issue.list`. Only when authorized to publish, call `github_issue.create` with the same UID, the prepared title, body and a stable idempotency key for that exact creation. The broker adds branch provenance. Keep the issue UID distinct from the GitHub number. Never substitute a repository UID or request credentials.
6. On uncertain broker submission, reconcile with the returned operation UID through `github_issue_operation.get` or inspect the registered list before any retry. Never blindly resubmit. Verify `github_issue.get` against repository URL, title, body, state, branch, observed head and visible branch context. Return the URL. If access or binding is missing, preserve the draft and report the exact limitation.

## Decide whether an ADR is required

Write a new architecture decision record or a dated amendment **before implementing an architectural change**. This includes new or changed primitives, identity resolution, ownership, cardinality, state transitions, permissions, trust or AI boundaries, persisted evidence, transaction or retry semantics, shared contracts and deployment topology. A correction that restores an accepted contract, a copy edit or an internal refactor with unchanged behavior can cite the existing decision and explain why it still applies.

Use `docs/adr/` for ERPConnectorBase decisions only. Inspect the next available identifier and prior decisions. Amend a still-valid decision when refining it. For a replacement, link both directions and retain the superseded rationale. Record status honestly. A proposal is not approval, implementation or rollout.

### Decision record outline

- **Context and scope** — Link the issue, observable evidence, decision owner, intended outcome, excluded work, viable alternatives and consequences.
- **Ontology** — For each changed concept give its definition, canonical owner, stable identity, scope, cardinality, optional links and lifecycle. Distinguish source evidence, inferred facts, ERP records and accounting effects. Include a before/after relationship or workflow diagram for changed handoffs. Label direct model calls in orange and show deterministic checks and exception paths separately.
- **Contracts** — Identify caller, actor, method, path, schema, version and result. Mark each operation existing, proposed or verified against a named runtime. Document permissions, tenant and company scope, confirmation, idempotency, duplicate handling, failures and recovery where relevant.
- **Delivery** — Record migrations, compatibility, adoption order, rollback, acceptance tests, documentation and remaining unknowns. For ERP model or meaning changes, link the frontend owner's relationship map issue. For storage-only changes, record why published relationships remain accurate. Request any map review through the frontend issue.

## Verify and report

Run focused tests in ERPConnectorBase using local fixtures, published releases or authorized API responses. Record consumer-side checks in the consumer's issue for its owner to run. Before local data mutation, confirm a ready MetaTables SQLite runtime and the expected local DataSource. Use isolated data for mutation tests. For an approved real run, use a local client and an authorized API to read back the receiving record. Keep fixtures and real-provider evidence separate. Never change data just to produce a passing demonstration.

Record the revision, checks run, exact result, untested paths and rollout status. Update affected ADRs, guides, contracts and examples. Link the implementing commit and verification when authorized to update or close the local issue. Respect the issue's completion criteria and target branch. A local commit alone does not establish a deployed fix. Obtain explicit approval after local verification before a deployment-triggering push, tag or workflow.
