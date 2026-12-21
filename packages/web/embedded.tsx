import { useEffect, useState, type ComponentType } from "react";
import { createRoot } from "react-dom/client";
import { createStaticSiteIframeClient, type StaticSiteIframeClient, type StaticSiteIframeContext } from "@dev-mainsequence/command-center-sdk/embed";
import { applyThemePresetToRoot, resolveCommandCenterThemeById, mainSequenceSpaceTheme, quartzLightTheme } from "@dev-mainsequence/command-center-sdk/theme";
import { ApplicationCard, ApplicationPage, ApplicationPageHeader } from "@dev-mainsequence/command-center-sdk/layout";
import "@dev-mainsequence/command-center-sdk/theme/styles.css";
import "@dev-mainsequence/command-center-sdk/styles.css";
import { ApplicationStatusScreen } from "@dev-mainsequence/command-center-sdk/feedback";
import { CommandCenterLocalizationProvider } from "@dev-mainsequence/command-center-sdk/localization/react";
import type { TranslateSdkMessage } from "@dev-mainsequence/command-center-sdk/localization";
import "./content.css";
import "./fields.css";

export interface ConnectorSiteProps {
  /** Plain leaves the single visible surface to the active SDK view. */
  layout?: "card" | "plain";
  translate?: TranslateSdkMessage;
  Configuration: ComponentType<{ client: StaticSiteIframeClient }>;
  label: string;
  /** @deprecated The connector window displays the ERP catalog name. */
  pageTitle?: string;
  development: boolean;
  localHostOrigin?: string;
  commandCenterOrigin?: string;
}

function EmbeddedSite({ Configuration, label, development, localHostOrigin, commandCenterOrigin, layout = "card", translate }: ConnectorSiteProps) {
  const direct = window.parent === window;
  const [phase, setPhase] = useState<"opening" | "unavailable" | "signed-out">("opening");
  const [session, setSession] = useState<{ client: StaticSiteIframeClient; context: StaticSiteIframeContext } | null>(null);
  useEffect(() => {
    const top = window.top;
    if (!top || direct) return;
    function unavailable() { setPhase("unavailable"); }
    const local = development && window.parent === top;
    if (!local && (window.parent === top || window.parent.parent !== top)) return unavailable();
    const origin = local ? localHostOrigin : commandCenterOrigin;
    if (!origin || !URL.canParse(origin)) return unavailable();
    const host = new URL(origin);
    if (host.origin !== origin || !(host.protocol === "https:" ||
        (host.protocol === "http:" && ["127.0.0.1", "localhost"].includes(host.hostname)))) return unavailable();
    const timeout = window.setTimeout(unavailable, 15_000);
    const client = createStaticSiteIframeClient({
      channel: "mainsequence.connector", hostOrigin: host.origin, parentWindow: top,
      onContext(context) {
        window.clearTimeout(timeout);
        if (!context.userUid) setPhase("signed-out");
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
    return () => { window.clearTimeout(timeout); window.removeEventListener("message", receive); client.dispose(); };
  }, [direct, development, localHostOrigin, commandCenterOrigin]);
  const heading = direct ? <ApplicationPageHeader title={label} /> : null;
  const body = session ? <Configuration key={session.context.userUid} client={session.client} />
    : direct ? <p role="status">Open this connector from the Connectors page inside ERP.</p>
    : <ApplicationStatusScreen as="section" titleAs="h2" variant="contained"
        state={phase === "opening" ? "loading" : "error"}
        title={phase === "opening" ? "Opening configuration" : phase === "signed-out" ? "Session unavailable" : "Could not reach ERP"}
        message={phase === "opening" ? "Waiting for your ERP session." : "Close this window and reopen the connector from ERP."} />;
  return <CommandCenterLocalizationProvider locale={session?.context.locale} translate={translate}>
    <ApplicationPage as="main" maxWidth="wide" className="erp-control-surface">
      {layout === "plain"
        ? <div className="erp-connector-content">{heading}{body}</div>
        : <ApplicationCard className="erp-connector-content erp-connector-content--card" header={heading}>{body}</ApplicationCard>}
    </ApplicationPage>
  </CommandCenterLocalizationProvider>;
}

export function mountConnector(element: HTMLElement, props: ConnectorSiteProps) {
  createRoot(element).render(<EmbeddedSite {...props} />);
}
