// Sandbox-only read adapter. Each decision goes through the existing Nest session reader.
import { ForbiddenException, HttpException } from "@nestjs/common";
import { pathToFileURL } from "node:url";
import { Database } from "../dist/database.js";
import { SessionAccess } from "../dist/auth/session.js";
import { uuidPattern, verifyAccess } from "../dist/auth/credentials.js";

export async function branchDecision(sessions, request, scope) {
  if (!uuidPattern.test(scope.lab) || !uuidPattern.test(scope.branch)) throw new ForbiddenException();
  const claims = await verifyAccess(request);
  if (Object.keys(request.headers).some(k => k.toLowerCase().startsWith("x-sandbox-"))) throw new ForbiddenException();
  return sessions.read(request, "tenant", async (tx, profile) => {
    if (profile.id !== claims.userId) throw new ForbiddenException();
    await tx.$queryRaw`SELECT set_config('app.current_tenant_id', ${scope.lab}, true),
      set_config('app.actor_id', ${profile.id}, true), set_config('app.session_id', ${claims.sessionId}, true)`;
    const [decision] = await tx.$queryRaw`SELECT branch_sandbox.allowed(${scope.branch}::uuid,
      ${scope.operation}::text, ${scope.resource ?? null}::uuid) AS permitted`;
    if (!decision?.permitted) throw new ForbiddenException();
    return profile.id;
  });
}

async function main() {
  let input = "";
  for await (const data of process.stdin) input += data;
  const url = new URL(process.env.AUTH004_READER);
  if (url.hostname !== "127.0.0.1" || url.pathname !== "/aarogen_auth004_test" || url.username !== "aarogen_auth_reader") {
    throw new Error("Disposable AUTH-004 reader required");
  }
  process.env.NEST_DATABASE_URL = url.toString();
  const database = new Database();
  try {
    const sessions = new SessionAccess(database);
    const results = [];
    for (const { headers, ...scope } of JSON.parse(input)) {
      try {
        const actor = await branchDecision(sessions, {method:"GET", headers}, scope);
        results.push({status:200, actor});
      } catch (error) {
        results.push({status:error instanceof HttpException ? error.getStatus() : 503});
      }
    }
    console.log(JSON.stringify(results));
  } finally {
    await database.onModuleDestroy();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main();
