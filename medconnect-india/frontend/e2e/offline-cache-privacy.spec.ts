import { expect, test } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import path from "node:path";

test("offline cache retains approved public assets only", async ({ page }) => {
  const worker = await readFile(path.join(__dirname, "../public/sw.js"));
  const server = createServer((req, res) => {
    const url = new URL(req.url!, "http://localhost");
    const route = url.pathname;
    if (route === "/sw.js") {
      res.writeHead(200, { "Content-Type": "application/javascript" }).end(worker);
    } else if (route.endsWith("/redirect.js")) {
      res.writeHead(302, { Location: "/patient" }).end();
    } else if (route === "/" || route === "/patient" || route.endsWith("/html.js")) {
      res.writeHead(200, { "Content-Type": "text/html" }).end("<title>TEST ONLY</title>");
    } else {
      const policy = route.endsWith("/private.js") ? "private, max-age=99" :
        route.endsWith("icon-192x192.png") || route.endsWith("/no-store.js") ? "no-store" : "public";
      res.writeHead(200, { "Cache-Control": policy, "Content-Type": "application/octet-stream" }).end("TEST ONLY");
    }
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  try {
    await page.goto(`http://127.0.0.1:${(server.address() as AddressInfo).port}/`);
    await page.evaluate(async () => {
      await caches.open("aarogen-static-v2");
      await caches.open("unrelated-cache");
      await navigator.serviceWorker.register("/sw.js");
      await navigator.serviceWorker.ready;
    });
    await page.waitForFunction(() => !!navigator.serviceWorker.controller);
    const stored = await page.evaluate(async () => {
      for (const url of ["/api/v1/patients/card", "/patient", "/icons/unlisted.png", "/_next/static/chunk.js",
        "/_next/static/chunk.js?fixture=test-only", "/_next/static/private.js", "/_next/static/no-store.js",
        "/_next/static/redirect.js", "/_next/static/html.js"]) {
        if (!(await fetch(url)).ok) throw new Error("Fixture response failed");
      }
      await fetch("/_next/static/auth.js", { headers: { Authorization: "TEST-ONLY" } });
      await fetch("/_next/static/bypass.js", { cache: "no-store" });
      const names = (await caches.keys()).sort();
      const own = await caches.open("aarogen-static-v3");
      const paths = (await own.keys()).map((request) => new URL(request.url)).map((url) => url.pathname + url.search).sort();
      return { names, paths };
    });
    expect(stored.names).toEqual(["aarogen-static-v3", "unrelated-cache"]);
    expect(stored.paths).toEqual(["/_next/static/chunk.js", "/icons/icon-512x512.png", "/manifest.webmanifest"]);
  } finally {
    server.closeAllConnections();
    await new Promise<void>((resolve, reject) => server.close((error) => error ? reject(error) : resolve()));
  }
});
