import type { StaticSiteIframeClient } from "@dev-mainsequence/command-center-sdk/embed";

export type ConnectorRequest = (path: string, init?: RequestInit) => Promise<Response>;

export function connectorRequest(client: StaticSiteIframeClient, releaseUid: string, development: boolean): ConnectorRequest {
  return (path, init = {}) => {
    if (!path.startsWith("/api/connector/v1/")) throw new Error("Invalid connector API path.");
    if (development && window.parent === window.top) return fetch(path, { ...init, credentials: "same-origin", redirect: "error" });
    return client.fetchFastApi({ resourceReleaseUid: releaseUid, path }, init);
  };
}
