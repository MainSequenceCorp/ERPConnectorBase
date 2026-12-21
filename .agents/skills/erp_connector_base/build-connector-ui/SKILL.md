---
name: build-connector-ui
description: Design, implement or review embedded ERP connector screens, SDK list and detail compositions, tabs, responsive tables, settings, review flows and shared fields.
---

# Build a connector screen

Verify the assigned root and origin. Follow [connector ownership and verification](../build-erp-connectors/SKILL.md#repository-scope) and the [mount contract](../build-erp-connectors/references/build-a-connector.md#mount-the-configuration-site). Cross-repository inspection is read-only. Work and test only in the assigned checkout. Use the installed SDK skills under `.agents/skills/command-center/` when available, especially `views/build-resource-list`, `views/build-resource-detail`, `views/build-resource-picker` and `controls/compose-command-center-controls`.

## Start with the visible task

Identify the actor, permission, selected account, operation and safe return point. Choose the top-level pattern once. See [SDK examples](examples/configuration.tsx) for a managed list, cursor feed, tabs with table and inline form, split directory and review. Supply a real adapter and authorized callbacks in the owning connector.

Pass `layout: "plain"` to `mountConnector` in browser 0.1.4. ERP already names the provider in its dialog. Use the SDK page supplied by Base. Permit **at most one visible enclosing surface** between that page and the active control or table. A tab shell uses that allowance. An embedded list can still draw a frame. Avoid an outer card, cards inside tabs, a card per section, nested tab shells or CSS that erases SDK borders. Prefer headings, whitespace and one-sided separators. Count rounded filled wrappers and shadows too. Keep controls, table rows, popovers and the host dialog distinct from page containers.

| Task | Composition and behavior |
| --- | --- |
| Select an account | Compact directory rows show name, context and readable status. Put Add above the list. A picker suffices when selection only changes scope. |
| Search a managed collection | Use one ResourceListPage with tablePresentation="auto", declared controls and authoritative totals. Keep row activation separate from row actions. |
| Compare bounded results | DataTable presentation="auto" stacks below 640 px. Give identity primary importance. Retain status, amount with currency and a way to act. Disclose optional facts. |
| Continue a cursor feed | SDK 0.5.19 managed paging needs totalItems. For token-only APIs show loaded count, search scope, More, Retry and end state. Retain rows on failure, deduplicate ids and reject stale responses after a scope change. |
| Switch peer tasks | One ResourceDetailShell with embedded and contentVariant="plain" still frames tabs. Resolve conditional permissions with resolveResourceDetailTabs. Hide a single tab strip. Use sub-tabs for a real second level. Preserve SDK More and touch scrolling. |
| Browse and inspect | Use sibling list and detail regions with one separator. Show the selection alone on phones. Back restores focus on its row. |
| Inspect a record | Lead with summary, facts and next action. Use breadcrumbs or Back. Retain page, filter and scroll position. |
| Resolve a queue | Explain why each object needs attention. Replace the queue with one decision. Separate evidence and editable corrections. Refresh results after success. |
| Compare evidence | Align original and proposed values by name. Stack pairs on narrow screens. Describe changes in text and disclose long sources. |
| Connect a provider | Show current scope and one next step. Distinguish cancellation, expired authorization and access denial. |
| Edit a schedule | Limit line length and group fields with headings. Show saved values separately. Keep Save and Run now independent. |
| Edit mappings | Align picker rows by stable key. Stack source and destination on phones. Preserve edits and identify the row in validation and Remove actions. |
| Check a run | Report progress once. Follow with compact history, counts and appropriate recovery for partial outcomes. |
| Apply bulk changes | Use supported SDK selection and bulk contracts. Distinguish selected rows from every match. Show scope, confirmation and per-item outcomes. |
| Recover from interruption | Contained SDK feedback distinguishes loading, first use, filtered emptiness, lost access and retryable failure. Keep unaffected content and authorized edits. |
| Disconnect or remove | Separate consequences with a divider. Confirm in place and restore focus on cancel. Avoid stacking dialogs. |

## Use the SDK and shared fields

Base receives theme and locale through the verified iframe client. Use semantic tokens, SDK controls and feedback. Supply the optional SDK translator and localize provider copy. Keep one primary action for the current task. Use text as well as color for status. Keep numbers and identifiers selectable.

Import FormField, ReadOnlyField and FieldPicker from `@dev-mainsequence/erp-connector-base/fields`. Use a visible label and one SDK control per field. Provide concise help, localized helpLabel where needed, inline description and a specific error. Align required markers and validation with actual constraints. Give pickers human-readable values, an accessible name and appropriate empty and loading states. Keep secrets out of saved output. Use ReadOnlyField for facts that must stay selectable and absent from form submissions.

## Verify the active path

- Run the SDK page verifier in the child document and `await assertConnectorLayout(locator, { minimumWidth: 250 })` from `@dev-mainsequence/erp-connector-base/testing` on a visible full-width table wrapper at 320 px. Use an appropriate lower bound for each target. Include a negative nested-frame fixture. Inspect screenshots for clipping, spacing and unintended hierarchy.
- Exercise 320, 375, 768, 812 landscape, 1024 and 1280 px in Quartz Light and Main Sequence Space. Check long labels, touch, tab order, focus return, keyboard navigation, help on hover, focus and tap, Escape and outside dismissal. Target 4.5:1 for normal text and 3:1 for editable boundaries. Keep one main scroll path.
- Exercise pending, denied, empty, retry and stale states, theme and locale changes and session loss. Verify no unintended submits or permission changes. Use local fixtures. Report which workflows and deployments remain unverified.
