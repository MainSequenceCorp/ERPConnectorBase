# Repository instructions

## Read across repositories, change only the assigned repository

This agent is assigned to `MainSequenceCorp/ERPConnectorBase`. Before work, verify
the assigned root with `git rev-parse --show-toplevel` and the binding with
`git remote get-url origin`. Stop on a mismatch.

**Read-only cross-repository inspection is allowed.** For diagnosis, design
and review, you may enter existing checkouts or use authorized remote source
tools to search, read and compare relevant code, tests, documentation,
configuration and Git history. Inspection requires no GitHub issue or
additional approval. Identify the repository and revision when reporting
findings. Distinguish local edits from released and running behavior.

Keep all changes, builds, tests, commits and release work in the assigned repository.
Never clone, modify, run, build, test, commit, push or deploy another project.
This includes indirect actions through linked paths, worktrees, scripts,
shared launchers, remote tools or delegation. Use published interfaces for
integration. Reading source alone cannot verify a deployment.

**Coordinate work owned elsewhere through GitHub issues only.** Consume
published contracts, released packages and authorized APIs. From here, search
for and reuse the owner's issue or, with authorization and verified target
metadata, file one. Link `owner/repository#number` to the local issue with
redacted evidence, expected and actual behavior, the required interface and
acceptance checks. If filing is unavailable, keep a draft and report the gap.
Block only dependent work and continue independent local work. Never bypass
the dependency or delegate it. The owning repository handles its own ADR,
implementation, verification, release and issue closure. Close only local
issues. Resume dependent work once the published interface is verified here.

## Development workflow

For development, investigation, issue creation or architectural review in
ERPConnectorBase, use [develop-erp-connector-base](.agents/skills/domains/connectors/development/develop-erp-connector-base/SKILL.md).
Follow its evidence and ownership rules and the [engineering issue template](.github/ISSUE_TEMPLATE/engineering-change.md).
Write or amend an ADR before implementing an architectural change.

For changes to embedded screens, controls, screen examples or presentation tests,
use [build-connector-ui](.agents/skills/erp_connector_base/build-connector-ui/SKILL.md)
and keep the distributed guidance aligned with the browser package.

Use the existing project and platform contracts. Preserve local changes and the
separation between ERP business data and provider state. Before mutation tests
verify ready local MetaTables SQLite and the expected DataSource. Deployment
and any push, tag or workflow that could trigger it require explicit approval
after local verification.
