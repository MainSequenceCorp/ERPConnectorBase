import assert from "node:assert/strict";
import test from "node:test";
import { connectorRequest } from "../packages/web/transport.ts";
import { connectorViteConfig } from "../packages/web/vite.js";

test("hosted requests target only the site's configured release", async () => {
  const client = { fetchFastApi: async (target, options) => ({ target, options }) };
  const request = connectorRequest(client, "fixture-release", false);
  const path = "/api/connector/v1/manifest/";
  assert.deepEqual(await request(path), { target: { resourceReleaseUid: "fixture-release", path }, options: {} });
  assert.throws(() => request("/api/erp/v1/connector-catalog/"), /Invalid connector API path/);
});

test("local development binds the connector's own ports", () => {
  const config = connectorViteConfig("serve", 39001, 39002);
  assert.equal(config.server.host, "127.0.0.1");
  assert.equal(config.server.port, 39002);
  assert.equal(config.server.proxy["/api/connector/"].target, "http://127.0.0.1:39001");
});
