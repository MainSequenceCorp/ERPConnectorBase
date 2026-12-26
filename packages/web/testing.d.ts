interface ConnectorMeasurement {
  frames: string[];
  width: number;
  visible: boolean;
  overflow: boolean;
}
export function assertConnectorLayout(
  locator: { evaluate(callback: (element: Element) => ConnectorMeasurement): Promise<ConnectorMeasurement> },
  options?: { minimumWidth?: number },
): Promise<ConnectorMeasurement>;

interface ResultExpectations {
  rows: number;
  /** Essential labels. On stacked rows pass the labelled secondary fields. */
  columns: readonly string[];
  presentation: "table" | "stacked";
}
export function assertConnectorResults(
  locator: {
    evaluate(callback: (element: Element) => ConnectorMeasurement): Promise<ConnectorMeasurement>;
    evaluate(callback: (element: Element, options: ResultExpectations) => string | null, options: ResultExpectations): Promise<string | null>;
  },
  options: ResultExpectations & { minimumWidth?: number },
): Promise<ConnectorMeasurement>;
