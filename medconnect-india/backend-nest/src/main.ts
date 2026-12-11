import { createApp } from "./app.js";

const port = Number(process.env.NEST_PORT ?? 8100);
if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error("Invalid NEST_PORT");
const app = await createApp();
app.enableShutdownHooks();
await app.listen(port, "127.0.0.1");
