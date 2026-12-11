import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { createApp } from "../dist/app.js";

const contract = JSON.parse(readFileSync(new URL("../../backend/aarogen_openapi.json", import.meta.url)));
const required = contract.components.schemas.HealthCheckResponse.required.toSorted();

async function probe(connection, expectedStatus) {
  process.env.NEST_DATABASE_URL = connection;
  process.env.ENVIRONMENT = "testing";
  const app = await createApp();
  try {
    await app.listen(0, "127.0.0.1");
    const url = await app.getUrl();
    const response = await fetch(url + "/api/v1/health");
    assert.equal(response.status, expectedStatus);
    const body = await response.json();
    assert.deepEqual(Object.keys(body).sort(), required);
    assert.equal(body.database_connected, expectedStatus === 200);
    assert.equal(body.status, expectedStatus === 200 ? "healthy" : "degraded");
    assert.equal(body.environment, "testing");
    assert.equal(body.project, "AAROGEN");
    assert.ok(Number.isFinite(Date.parse(body.timestamp)));
    const document = await (await fetch(url + "/openapi.json")).json();
    assert.deepEqual(Object.keys(document.paths).sort(), ["/api/v1/auth/me", "/api/v1/health"]);
    const operation = document.paths["/api/v1/health"].get;
    assert.ok(operation.responses["200"] && operation.responses["503"]);
    assert.equal((await fetch(url + "/api/v1/patients/card")).status, 404);
  } finally {
    await app.close();
  }
}

test("unavailable PostgreSQL returns the v1 degraded response", async () => {
  await probe("postgresql://probe@127.0.0.1:1/aarogen_test", 503);
});

test("reachable restricted PostgreSQL returns the v1 healthy response", {
  skip: process.env.NEST_TEST_DATABASE_URL ? false : "Set NEST_TEST_DATABASE_URL to a restricted test database",
}, async () => {
  await probe(process.env.NEST_TEST_DATABASE_URL, 200);
});
