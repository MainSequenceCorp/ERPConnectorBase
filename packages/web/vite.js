export function connectorViteConfig(command, apiPort, sitePort) {
  const parent = process.env.VITE_LOCAL_SITE_HOST_ORIGIN ?? (command === "serve" ? "http://127.0.0.1:38644" : "");
  const api = new URL(process.env.CONNECTOR_LOCAL_API_ORIGIN ?? `http://127.0.0.1:${apiPort}`);
  if (command === "serve" && (api.protocol !== "http:" || api.hostname !== "127.0.0.1")) {
    throw new Error("The development API must be on loopback.");
  }
  return {
    optimizeDeps: { include: ["@dev-mainsequence/erp-connector-base", "react-dom/client"] },
    define: { "import.meta.env.VITE_LOCAL_SITE_HOST_ORIGIN": JSON.stringify(parent) },
    server: {
      host: "127.0.0.1", port: sitePort, strictPort: true, cors: false,
      proxy: { "/api/connector/": { target: api.origin, changeOrigin: true } },
    },
  };
}
