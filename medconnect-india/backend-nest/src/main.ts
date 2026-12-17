import { createApp } from "./app.js";

const port = Number(process.env.NEST_PORT ?? 8100);
if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("Invalid NEST_PORT");
const host = process.env.NEST_HOST ?? "127.0.0.1";
if (host !== "127.0.0.1" && !(host === "0.0.0.0" &&
    process.env.ENVIRONMENT === "testing" && process.env.AAROGEN_INTEGRATION === "TEST_ONLY")) {
  throw new Error("Invalid internal bind configuration");
}
const app = await createApp();
app.enableShutdownHooks();
await app.listen(port, host);
