// Run from the isolated package test directory described in README.md.
import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { chromium } from "playwright-core";
import { build } from "vite";
import { assertConnectorLayout, assertConnectorResults } from "@dev-mainsequence/erp-connector-base/testing";
import { buildStaticSiteIframeInitializeMessage } from "@dev-mainsequence/command-center-sdk/embed";
import { COMMAND_CENTER_LAYOUT_VIEWPORTS, verifyCommandCenterPageLayout } from "@dev-mainsequence/command-center-sdk/layout/testing";

assert.equal(process.cwd(), resolve("..", "qa"), "Run in the isolated dist/qa directory");
const pageErrors = [];
const host = "http://127.0.0.1:41201";
const child = "http://127.0.0.1:41202";
const uid = "00000000-0000-4000-8000-000000000001";
const message = (dark, userUid = uid) => buildStaticSiteIframeInitializeMessage({
  channel: "mainsequence.connector", includeLocale: true,
  context: { locale: dark ? "de-AT" : "en", themeMode: dark ? "dark" : "light",
    themeId: dark ? "main-sequence-space" : "quartz-light", userUid },
});

await writeFile("index.html", '<meta name="viewport" content="width=device-width, initial-scale=1"><div id="app"></div><script type="module" src="/main.tsx"></script>');
await writeFile("main.tsx", `
import { mountConnector } from "@dev-mainsequence/erp-connector-base";
import { useSdkTranslation } from "@dev-mainsequence/command-center-sdk/localization/react";
import { Workspace, CursorHistory, PagedHistory, ReviewQueue } from "./configuration";
import { useState } from "react";
import { Button, Input } from "@dev-mainsequence/command-center-sdk/controls";
import { FormField } from "@dev-mainsequence/erp-connector-base/fields";
import "./workspace.css";
const rows = [{ id: "1", name: "January", status: "Complete" }];
const definition = {
  id: "runs", label: "Runs", getId: run => run.id,
  columns: [{ id: "name", header: "Import", importance: "primary", getValue: run => run.name }],
  adapter: { list: async ({pageIndex, pageSize}) => ({
    items: rows, pageInfo: { totalItems: rows.length, pageIndex, pageSize, hasNextPage: false, hasPreviousPage: false }
  }) },
};
function Configuration() {
  const { locale } = useSdkTranslation();
  const [failed, retry] = useState(true);
  if (location.search === "?list") return <PagedHistory definition={definition} />;
  if (location.search === "?review") return <ReviewQueue rows={rows} approve={() => {}} />;
  if (location.search === "?cursor") return <CursorHistory rows={rows} pending={false} hasMore={failed}
    failed={failed} next={() => retry(false)} />;
  if (location.search === "?actions") return <section data-actions>
    <FormField label="Disabled" help="Cannot edit" disabled><Input value="Sample" readOnly /></FormField>
    <FormField label="Amount" required error="Enter a positive amount" description="Whole numbers">
      <Input defaultValue="-1" />
    </FormField>
    <Button variant="primary" pending>Saving</Button>
    <Button variant="secondary">Cancel</Button>
    <Button variant="danger">Disconnect</Button>
    <a href="#details">Details</a>
  </section>;
  return <section className="import-workspace" data-locale={locale}>
    <Workspace rows={rows} save={() => { document.body.dataset.submitted = "yes"; }} />
  </section>;
}
mountConnector(document.getElementById("app"), {
  label: "Example", Configuration, development: true,
  layout: location.search === "?legacy" ? undefined : "plain",
  localHostOrigin: location.search === "?invalid" ? "https://invalid.example/path" : "${host}",
});`);
await build({ configFile: false, envFile: false, logLevel: "error", build: { outDir: "out" } });

async function open(page, query = "") {
  await page.route("**/*", route => {
    const { origin, pathname } = new URL(route.request().url());
    const meta = '<meta name="viewport" content="width=device-width, initial-scale=1">';
    if (origin === host) return route.fulfill({ contentType: "text/html", body: meta + `
      <style>body{margin:0}iframe{display:block;width:100%;height:100vh;border:0}</style>
      <script>addEventListener("message", event => {
        if (event.origin === "${child}" && event.data?.type === "ready")
          event.source.postMessage(${JSON.stringify(message(false))}, "${child}");
      });</script><iframe src="${child}/${query}"></iframe>` });
    if (origin !== child) return route.abort();
    return route.fulfill({ path: "out" + (pathname === "/" ? "/index.html" : pathname) });
  });
  page.setDefaultTimeout(4000);
  page.on("pageerror", e => pageErrors.push(e));
  await page.goto(host);
  return page.frames().find(frame => frame.url().startsWith(child));
}

async function update(page, context) {
  await page.evaluate(({ child, context }) => frames[0].postMessage(context, child), { child, context });
}

async function verifyLayout(page, frame, viewport) {
  const report = await verifyCommandCenterPageLayout({
    evaluate: frame.evaluate.bind(frame), setViewportSize: page.setViewportSize.bind(page),
  }, { viewports: [viewport] });
  assert.deepEqual(report.violations, []);
  assert.deepEqual(report.warnings, []);
}

async function verifyContrast(frame) {
  const values = await frame.evaluate(async () => {
    await Promise.all(document.getAnimations().filter(a => a instanceof CSSTransition).map(a => a.finished.catch(() => {})));
    const canvas = document.createElement("canvas").getContext("2d");
    function luminance(color) {
      canvas.fillStyle = color;
      canvas.fillRect(0, 0, 1, 1);
      const [r, g, b] = Array.from(canvas.getImageData(0, 0, 1, 1).data, n => n / 255)
        .map(n => n <= .04045 ? n / 12.92 : ((n + .055) / 1.055) ** 2.4);
      return .2126 * r + .7152 * g + .0722 * b;
    }
    function background(element) {
      while (getComputedStyle(element).backgroundColor === "rgba(0, 0, 0, 0)") element = element.parentElement;
      return luminance(getComputedStyle(element).backgroundColor);
    }
    const ratio = (a, b) => (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
    const elements = document.querySelector("form, [data-actions]").querySelectorAll(
      "label, input:enabled, output, button:not([aria-expanded]), a, [aria-haspopup]"
    );
    return Array.from(elements, element => {
      const style = getComputedStyle(element);
      const bg = background(element);
      const surface = background(element.parentElement);
      const border = luminance(style.borderTopColor);
      return {
        name: element.textContent || element.id,
        tag: element.tagName.toLowerCase(),
        weight: style.fontWeight,
        text: ratio(luminance(style.color), bg),
        editable: element.matches("input:not([aria-invalid]), [aria-haspopup]"),
        solid: element.matches("button:not([aria-haspopup], [role=tab], [aria-busy])"),
        edge: parseFloat(style.borderTopWidth) > 0 ? Math.min(ratio(border, bg), ratio(border, surface)) : 0,
        fill: ratio(bg, surface),
      };
    });
  });
  assert.ok(values.length);
  for (const value of values) {
    if (value.tag === "label") assert.equal(value.weight, "700");
    if (value.tag === "output") assert.equal(value.weight, "400");
    const detail = JSON.stringify(value);
    assert.ok(value.text >= 4.5, detail);
    if (value.editable) assert.ok(value.edge >= 3, detail);
    if (value.solid) assert.ok(value.fill >= 3, detail);
  }
}

async function exercise(browser, viewport) {
  const { width, height, pointer } = viewport;
  const touch = pointer === "coarse";
  const settings = { viewport: { width, height }, hasTouch: touch, isMobile: touch };
  let page = await browser.newPage(settings);
  let frame = await open(page);
  // A new cross-origin frame can be attached before Chromium applies touch emulation.
  if (!await frame.evaluate(touch => matchMedia("(pointer: coarse)").matches === touch, touch)) {
    await page.close();
    page = await browser.newPage(settings);
    frame = await open(page);
  }
  assert.equal(await frame.evaluate(() => matchMedia("(pointer: coarse)").matches), touch);
  const input = frame.getByRole("textbox", { name: /Import name/ });
  const help = frame.getByRole("button", { name: "Help for Import name" });
  const tooltip = frame.getByRole("tooltip");
  await input.waitFor();
  await input.fill("Draft");
  const original = await frame.evaluate(() => getComputedStyle(document.body).backgroundColor);
  for (const dark of [false, true]) {
    if (dark) await update(page, message(true));
    await frame.locator(dark ? '[data-locale="de-AT"]' : '[data-locale="en"]').waitFor();
    assert.equal(await frame.evaluate(() => document.documentElement.lang), dark ? "de-AT" : "en");
    assert.equal(await frame.evaluate(() => getComputedStyle(document.body).backgroundColor) !== original, dark);
    assert.equal(await input.inputValue(), "Draft");
    await input.evaluate(el => el.blur());
    await verifyLayout(page, frame, viewport);
    const field = await assertConnectorLayout(input, { minimumWidth: 250 });
    assert.ok(field.width <= 640);
    await verifyContrast(frame);
    await page.screenshot({ path: `settings-${width}-${dark ? "dark" : "light"}.png` });
    await input.press("Tab");
    await tooltip.waitFor();
    await page.keyboard.press("Escape");
    await tooltip.waitFor({ state: "hidden" });
    if (touch) await help.tap();
    else {
      await help.hover();
      await tooltip.waitFor();
      await help.click();
    }
    await tooltip.waitFor();
    await input.click();
    await tooltip.waitFor({ state: "hidden" });
    const picker = frame.getByLabel("Frequency", { exact: true });
    await picker.click();
    await frame.getByText("Weekly", { exact: true }).waitFor();
    await page.keyboard.press("Escape");
    await frame.getByText("Weekly", { exact: true }).waitFor({ state: "hidden" });
    assert.equal(await frame.locator("body").getAttribute("data-submitted"), null);
    await frame.getByRole("tab", { name: "History" }).click();
    const table = frame.locator("[data-cc-data-table]");
    await table.waitFor();
    const geometry = await assertConnectorResults(table, { minimumWidth: 250, rows: 1,
      presentation: width < 640 ? "stacked" : "table", columns: width < 640 ? ["Result"] : ["Import", "Result"] });
    await verifyLayout(page, frame, viewport);
    assert.equal(await table.getAttribute("data-cc-presentation"), width < 640 ? "stacked" : "table");
    console.log(width, dark ? "dark" : "light", geometry.width, "px table");
    await frame.getByRole("tab", { name: "Settings" }).click();
  }
  await update(page, message(true, null));
  await frame.getByRole("heading", { name: "Session unavailable" }).waitFor();
  assert.equal(await input.count(), 0);
  await page.close();
}

const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || "/opt/google/chrome/chrome" });
try {
  for (const viewport of COMMAND_CENTER_LAYOUT_VIEWPORTS) await exercise(browser, viewport);
  for (const width of [320, 1280]) {
    const sample = await browser.newPage({ viewport: { width, height: 800 } });
    const list = await open(sample, "?list");
    await list.getByText("January", { exact: true }).waitFor();
    const managed = list.locator("[data-cc-data-table]");
    const expected = { rows: 1, minimumWidth: 250, presentation: width < 640 ? "stacked" : "table", columns: width < 640 ? [] : ["Import"] };
    await assertConnectorResults(managed, expected);
    await assert.rejects(assertConnectorResults(managed, { ...expected, columns: ["Missing"] }), /Missing or clipped/);
    await managed.locator("[data-cc-data-table-row]").first().evaluate(row => {
      (row.querySelector("td") || row).insertAdjacentHTML("beforeend", "<details><summary>Edit</summary><fieldset></fieldset></details>");
    });
    await assert.rejects(assertConnectorResults(managed, expected), /disclosure or editor/);
    const cursor = await open(sample, "?cursor");
    await cursor.getByRole("button", { name: "Retry" }).click();
    await cursor.getByText("1 loaded. End of history.").waitFor();
    await assertConnectorLayout(cursor.locator("[data-cc-data-table]"), { minimumWidth: 250 });
    const review = await open(sample, "?review");
    const row = review.getByRole("button", { name: /January/ });
    await row.click();
    await review.getByRole("heading", { name: "January" }).waitFor();
    assert.equal(await row.isVisible(), width === 1280);
    await review.getByRole("button", { name: "Back to queue" }).click();
    await review.waitForFunction(() => document.activeElement?.matches("button") && document.activeElement.textContent.includes("January"));
    await sample.close();
  }
  const actionsPage = await browser.newPage();
  const actions = await open(actionsPage, "?actions");
  await actions.getByLabel("Disabled", { exact: true }).waitFor();
  for (const dark of [false, true]) {
    if (dark) await update(actionsPage, message(true));
    await actions.locator(dark ? '[lang="de-AT"]' : '[lang="en"]').waitFor();
    await verifyContrast(actions);
    assert.equal(await actions.getByLabel("Disabled", { exact: true }).isDisabled(), true);
    assert.equal(await actions.getByLabel(/Amount/).getAttribute("aria-invalid"), "true");
    assert.equal(await actions.getByRole("button", { name: "Saving" }).getAttribute("aria-busy"), "true");
    assert.equal(await actions.getByRole("link").evaluate(el => getComputedStyle(el).textDecorationLine), "underline");
  }
  await actionsPage.close();
  const page = await browser.newPage();
  const legacy = await open(page, "?legacy");
  const input = legacy.locator(".erp-connector-content--card input");
  await input.waitFor();
  await assert.rejects(assertConnectorLayout(input), /Nested connector surfaces/);
  await page.goto(child);
  await page.getByText("Open this connector from the Connectors page inside ERP.").waitFor();
  assert.equal(await page.getByRole("heading", { name: "Example" }).count(), 1);
  const invalid = await open(await browser.newPage(), "?invalid");
  await invalid.getByRole("heading", { name: "Could not reach ERP" }).waitFor();
  assert.equal(await invalid.getByRole("textbox").count(), 0);
  assert.deepEqual(pageErrors, []);
} finally {
  await browser.close();
}
