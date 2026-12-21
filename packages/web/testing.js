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
