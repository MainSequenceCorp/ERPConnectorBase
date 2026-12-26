/** Test the visible path to a primary field or table inside the connector iframe. */
export async function assertConnectorLayout(locator, { minimumWidth = 0 } = {}) {
  const result = await locator.evaluate(element => {
    const frames = [];
    for (let parent = element.parentElement; parent && parent !== document.body; parent = parent.parentElement) {
      if (parent.matches("dialog, [role=dialog], button, [role=row], tr, td")) continue;
      const style = getComputedStyle(parent);
      const fullBorder = ["Top", "Bottom", "Left", "Right"].every(side =>
        parseFloat(style["border" + side + "Width"]) > 0 &&
        style["border" + side + "Color"] !== "rgba(0, 0, 0, 0)");
      const raised = style.boxShadow !== "none" && !style.boxShadow.includes("inset");
      const roundedFill = parseFloat(style.borderTopLeftRadius) > 0 &&
        style.backgroundColor !== "rgba(0, 0, 0, 0)";
      if (fullBorder || raised || roundedFill) frames.push(parent.className || parent.tagName);
    }
    const { width, height } = element.getBoundingClientRect();
    return { frames, width, visible: width > 0 && height > 0 && element.checkVisibility(),
      overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1 };
  });
  if (!result.visible) throw new Error("Connector target is not visible");
  if (result.frames.length > 1) throw new Error("Nested connector surfaces: " + result.frames.join(" inside "));
  if (result.width < minimumWidth) throw new Error("Connector target width " + result.width + " is below " + minimumWidth);
  if (result.overflow) throw new Error("Connector document overflows horizontally");
  return result;
}

/** Check a populated SDK list at the current width. Pass its data-cc-data-table locator. */
export async function assertConnectorResults(locator, { rows, columns, presentation, minimumWidth = 0 }) {
  const layout = await assertConnectorLayout(locator, { minimumWidth });
  const problem = await locator.evaluate((table, expected) => {
    if (!table.matches("[data-cc-data-table]") || table.dataset.ccPresentation !== expected.presentation)
      return "Expected an SDK result list in " + expected.presentation + " presentation";
    const items = Array.from(table.querySelectorAll("[data-cc-data-table-row]"));
    if (!items.length || items.length !== expected.rows) return "Unexpected result row count";
    const visible = node => {
      if (!node?.checkVisibility({ visibilityProperty: true, opacityProperty: true })) return false;
      const rect = node.getBoundingClientRect();
      const bounds = table.getBoundingClientRect();
      return rect.width > 0 && rect.height > 0 && rect.left >= bounds.left - 1 && rect.right <= bounds.right + 1;
    };
    const headers = Array.from(table.querySelectorAll("thead th"));
    for (const row of items) {
      if (row.querySelector("details, summary, fieldset, textarea, select, input:not([type=checkbox],[type=radio],[type=hidden])"))
        return "Result row contains a disclosure or editor";
      if (!row.checkVisibility()) return "Hidden result row";
      for (const label of expected.columns) {
        if (expected.presentation === "stacked") {
          const field = Array.from(row.querySelectorAll("dt")).find(node => node.textContent.trim() === label);
          if (!visible(field) || !visible(field.nextElementSibling)) return "Missing or clipped stacked field " + label;
        } else {
          const index = headers.findIndex(node => node.textContent.trim() === label);
          const cell = row.cells?.[index];
          if (!visible(headers[index]) || !visible(cell)) return "Missing or clipped column " + label;
          const header = headers[index].getBoundingClientRect();
          const value = cell.getBoundingClientRect();
          if (Math.abs(header.left - value.left) > 1 || Math.abs(header.right - value.right) > 1)
            return "Misaligned column " + label;
        }
      }
    }
    return null;
  }, { rows, columns, presentation });
  if (problem) throw new Error(problem);
  return layout;
}
