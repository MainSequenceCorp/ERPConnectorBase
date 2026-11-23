import { useEffect, useState, type ComponentType } from "react";
import { createRoot } from "react-dom/client";
import { createStaticSiteIframeClient, type StaticSiteIframeClient, type StaticSiteIframeContext } from "@dev-mainsequence/command-center-sdk/embed";
import { applyThemePresetToRoot, resolveCommandCenterThemeById } from "@dev-mainsequence/command-center-sdk/theme";
import "@dev-mainsequence/command-center-sdk/styles.css";
interface ConnectorSiteProps {
  Configuration: ComponentType<{ client: StaticSiteIframeClient }>;
  label: string;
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
        const theme = resolveCommandCenterThemeById(context.themeId);
        if (theme) applyThemePresetToRoot(document.documentElement, { theme });
        document.documentElement.lang = context.locale;
        setSession(context.userUid ? { client, context } : null);
      },
    });
    const receive = (event: MessageEvent) => client.handleMessage(event);
    window.addEventListener("message", receive);
    client.announceReady();
    return () => { window.removeEventListener("message", receive); client.dispose(); };
  }, [development, localHostOrigin, commandCenterOrigin]);
  if (!session) return <p role="status">Open {label} configuration inside ERP Settings.</p>;
  return <Configuration key={session.context.userUid} client={session.client} />;
}

export function mountConnector(element: HTMLElement, props: ConnectorSiteProps) {
  createRoot(element).render(<EmbeddedSite {...props} />);
}
