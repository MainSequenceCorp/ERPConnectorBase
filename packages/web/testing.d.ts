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
