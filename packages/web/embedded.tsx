import { useEffect, useState, type ComponentType } from "react";
import { createRoot } from "react-dom/client";
import { createStaticSiteIframeClient, type StaticSiteIframeClient, type StaticSiteIframeContext } from "@dev-mainsequence/command-center-sdk/embed";
import { applyThemePresetToRoot, resolveCommandCenterThemeById, mainSequenceSpaceTheme, quartzLightTheme } from "@dev-mainsequence/command-center-sdk/theme";
import { ApplicationCard, ApplicationPage, ApplicationPageHeader } from "@dev-mainsequence/command-center-sdk/layout";
import "@dev-mainsequence/command-center-sdk/theme/styles.css";
import "@dev-mainsequence/command-center-sdk/styles.css";
import "./content.css";
interface ConnectorSiteProps {
  Configuration: ComponentType<{ client: StaticSiteIframeClient }>;
  label: string;
  /** @deprecated The connector window displays the ERP catalog name. */
  pageTitle?: string;
  development: boolean;
  localHostOrigin?: string;
  commandCenterOrigin?: string;
}

function EmbeddedSite({ Configuration, label, development, localHostOrigin, commandCenterOrigin }: ConnectorSiteProps) {
  const [session, setSession] = useState<{ client: StaticSiteIframeClient; context: StaticSiteIframeContext } | null>(null);
  useEffect(() => {
    const top = window.top;
    if (!top || window.parent === window) return;
    const local = development && window.parent === top;
    if (!local && (window.parent === top || window.parent.parent !== top)) return;
    const origin = local ? localHostOrigin : commandCenterOrigin;
    if (!origin || !URL.canParse(origin)) return;
    const host = new URL(origin);
    if (host.origin !== origin || !(host.protocol === "https:" ||
        (host.protocol === "http:" && ["127.0.0.1", "localhost"].includes(host.hostname)))) return;
    const client = createStaticSiteIframeClient({
      channel: "mainsequence.connector", hostOrigin: host.origin, parentWindow: top,
      onContext(context) {
        const theme = resolveCommandCenterThemeById(context.themeId) ??
          (context.themeMode === "dark" ? mainSequenceSpaceTheme : quartzLightTheme);
        applyThemePresetToRoot(document.documentElement, { theme });
        document.documentElement.lang = context.locale;
        setSession(context.userUid ? { client, context } : null);
      },
    });
    const receive = (event: MessageEvent) => client.handleMessage(event);
    window.addEventListener("message", receive);
    client.announceReady();
    return () => { window.removeEventListener("message", receive); client.dispose(); };
  }, [development, localHostOrigin, commandCenterOrigin]);
  return <ApplicationPage as="main" maxWidth="wide">
    <ApplicationCard className="erp-connector-content" header={window.parent === window ? <ApplicationPageHeader title={label} /> : undefined}>
      {session ? <Configuration key={session.context.userUid} client={session.client} />
        : <p role="status">Open this connector from the Connectors page inside ERP.</p>}
    </ApplicationCard>
  </ApplicationPage>;
}

export function mountConnector(element: HTMLElement, props: ConnectorSiteProps) {
  createRoot(element).render(<EmbeddedSite {...props} />);
}
