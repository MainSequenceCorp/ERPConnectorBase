# ADR 0001 · One enclosing surface for connector screens

**21 December 2026 · Implemented and verified locally.** [Base #2](https://github.com/MainSequenceCorp/ERPConnectorBase/issues/2) and [host #11](https://github.com/MainSequenceCorp/Main-Sequence-ERP/issues/11). The browser package 0.1.3 wraps every provider in a bordered card. SDK 0.5.19 tabs and lists already provide their own surfaces. More padding consumes the space needed by dates, account names and tables.

## Decision

Add an opt-in `layout="plain"` to the mount options in `packages/web/embedded.tsx`. Keep the outer SDK page and the `.erp-connector-content` marker. The old card remains the default. Use the SDK locale provider, an optional translation callback and contained feedback. A direct visit stays inert. A child waiting for context, one with an invalid parent configuration and one without a current user must be distinguishable. Use only the existing verified host bridge. Avoid a new cross-window dismissal message because unsaved edits and nested popovers belong to the child.

Export `/fields` for SDK-backed labels, help, saved output and single or multiple pickers. Use semantic theme variables and scoped styles. Export `/testing` for browser assertions on visible ancestors and usable width. Do not copy SDK components or change provider operations. Ship the UI guide and example with the existing Python skill installer.

## Example and checks

An authorized operator opens a bank account. An embedded tab shell owns the frame and the date form uses headings and fields. A saved state is selectable, omitted from form submission and includes keyboard and touch help. Opening help, dismissing it, switching themes or changing locale causes no writes. With no valid user the configuration unmounts. Reopening from ERP retries the existing handshake. No credential, data model, migration, API or permissions change is required.

Check the old mount, direct visits, an invalid parent, session loss, live theme and locale, non-submit help, contrast and one-frame layouts in both themes. A nested card fixture must fail the layout assertion. Confirm the packaged guide installs and refreshes independently. Consumers update their vendored artifacts and locks after checking the version and checksum. Roll back by restoring their previous package, site revision and corresponding imports.

## Local verification on 21 December 2026

Working tree based on `155f665`. Browser 0.1.4 uses SDK 0.5.19 and exports the plain mount, `/fields` and `/testing`. The 0.1.9 Python wheel distributes the two authoring skills and TSX examples. This wheel incorporates the existing working tree’s Main Sequence 9.0.44 pin. No change to provider operations, transport or server contracts.

| Local artifact | SHA-256 |
| --- | --- |
| `dev-mainsequence-erp-connector-base-0.1.4.tgz` | `9e80253266d55c30745207b4c7bc85e128c530e4516367f3f42e8c61ab6e782e` |
| `erp_connector_base-0.1.9-py3-none-any.whl` | `63aadc1f1b61d9611bf3d320e7aa00b8219ff760e9350eda6418066ba79d2c84` |

- Passed 20 Python fixture tests, the two installer tests against the extracted wheel, two Node transport tests, TypeScript checks and SDK theme audits on the package and fixture CSS.
- [Browser fixture](../../tests/presentation.browser.mjs) exercised the packed library in Chrome with simulated host and child origins. The SDK verifier reported no errors or warnings on settings and history at 320, 375, 768, 812, 1024 and 1280 px in Quartz Light and Main Sequence Space. At a 320 px child viewport the example retained 262 px for the input and 290 px for the table. These dimensions exclude ERP window chrome.
- Verified keyboard, touch and hover help, Escape and outside dismissal, picker closure, preserved draft on theme and locale updates, signed-out feedback, invalid host configuration and inert direct access. Checked text and editable boundaries, saved value weight, disabled and invalid states, pending actions and the older card mount. The nesting check rejected the intentionally stacked legacy card and tab frame. Additional narrow and wide examples exercised a managed list, cursor retry and review focus return.
- The one-frame assertion measures computed styles on visible ancestors. Inspect visual grouping and spacing too. A second borderless grouping with a square fill can evade that heuristic. No cross-frame Escape forwarding was added. The host retains its Close control. Release, actual provider workflows and hosted browser verification remain separate.

## 26 December 2026 · Result list verification

Implemented locally against d869903. Extend the testing export with an opt-in result check
on a Command Center table within its named region. Check presentation,
row count, visible essential columns, usable width and overflow. Reject a
row made of form fields or a disclosure. Permit selection and actions.
The check applies to results, not account navigation, editor controls or
secondary evidence on a single record. Test both a bounded DataTable and
a managed ResourceListPage plus a negative fixture. No runtime, provider,
persistence or access changes. Existing layout checks stay compatible.

`packages/web/testing.js` and its type declarations expose
`assertConnectorResults`. The presentation fixture passed in Chromium at
320, 375, 768, 812, 1024 and 1280 pixels in light and dark themes. Managed
list checks cover 320 and 1280 pixels, including rejection of a missing
column and a disclosure with form fields. No package was published.
