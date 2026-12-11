import assert from "node:assert/strict";
import { generateKeyPairSync, randomBytes, randomUUID } from "node:crypto";
import { request as httpRequest } from "node:http";
import { test } from "node:test";
import { SignJWT, decodeJwt } from "jose";
import { PrismaPg } from "@prisma/adapter-pg";
import { PrismaClient } from "../dist/generated/prisma/client.js";
import { createApp } from "../dist/app.js";
import { Database } from "../dist/database.js";
import { TenantReader } from "../dist/auth/tenant.js";
import { verifyAccess } from "../dist/auth/credentials.js";
import { hasPermission } from "../dist/auth/permissions.js";

const bearer = token => ({ Authorization: "Bearer " + token });
const incoming = token => ({ method: "GET", headers: { authorization: "Bearer " + token } });
const suite = process.env.AUTH_TEST_FASTAPI;

async function sign(claims, key, algorithm = "HS256") {
  return new SignJWT(claims).setProtectedHeader({ alg: algorithm }).sign(new TextEncoder().encode(key));
}

test("protected route fails closed when PostgreSQL is unavailable", async () => {
  process.env.NEST_DATABASE_URL = "postgresql://fixture@127.0.0.1:1/aarogen_auth_test";
  const previousKey = process.env.SECRET_KEY;
  process.env.SECRET_KEY = randomBytes(40).toString("hex");
  const app = await createApp();
  try {
    await app.listen(0, "127.0.0.1");
    const url = (await app.getUrl()) + "/api/v1/auth/me";
    const anonymous = await fetch(url);
    assert.equal(anonymous.status, 401);
    assert.equal(anonymous.headers.get("www-authenticate"), "Bearer");
    const now = Math.floor(Date.now() / 1000);
    const jwt = await sign({ sub: randomUUID(), session_id: randomUUID(), type: "access", iat: now, exp: now+900 },
                           process.env.SECRET_KEY);
    const response = await fetch(url, { headers: bearer(jwt) });
    assert.equal(response.status, 503);
    assert.deepEqual(await response.json(), { detail: "Service unavailable" });
    delete process.env.SECRET_KEY;
    const unconfigured = await fetch(url, { headers: bearer(jwt) });
    assert.equal(unconfigured.status, 503);
    assert.deepEqual(await unconfigured.json(), { detail: "Authentication service unavailable" });
  } finally {
    await app.close();
    if (previousKey === undefined) delete process.env.SECRET_KEY;
    else process.env.SECRET_KEY = previousKey;
  }
});

test("AUTH-002 parity on isolated PostgreSQL and actual FastAPI issuance", {
  skip: suite ? false : "Run python test/run_parity.py for cross-service integration",
}, async t => {
  const reader = new URL(process.env.NEST_TEST_DATABASE_URL);
  const writer = new URL(process.env.AUTH_FIXTURE_DATABASE_URL);
  const issuer = new URL(suite);
  for (const url of [reader, writer]) {
    assert.equal(url.hostname, "127.0.0.1");
    assert.equal(url.pathname, process.env.AUTH004_READER ? "/aarogen_auth004_test" : "/aarogen_auth_test");
  }
  assert.equal(reader.host, writer.host);
  assert.equal(reader.username, "aarogen_auth_reader");
  assert.equal(writer.username, "medconnect_app_user");
  assert.equal(issuer.hostname, "127.0.0.1");
  const fast = issuer.origin + "/api/v1";
  assert.equal((await (await fetch(fast + "/health")).json()).environment, "testing");
  process.env.NEST_DATABASE_URL = reader.href;
  const seed = new PrismaClient({ adapter: new PrismaPg({ connectionString: writer.href }) });
  const app = await createApp();
  const audit = [];
  t.mock.method(console, "info", s => audit.push(s));
  t.mock.method(console, "warn", s => audit.push(s));
  try {
    await app.listen(0, "127.0.0.1");
    const me = (await app.getUrl()) + "/api/v1/auth/me";
    const tenants = app.get(TenantReader);
    const database = app.get(Database);
    const pass = randomBytes(20).toString("hex");
    // Fetch adds Sec-Fetch-Mode even in Node. Use HTTP directly to exercise FastAPI's native-client contract.
    function jsonPost(path, data, headers = {}) {
      return new Promise((resolve, reject) => {
        const req = httpRequest(fast + path, { method: "POST", headers: { "Content-Type": "application/json", ...headers } },
          async res => {
            try {
              const chunks = [];
              for await (const chunk of res) chunks.push(chunk);
              const resultHeaders = new Headers();
              for (let i = 0; i < res.rawHeaders.length; i += 2) resultHeaders.append(res.rawHeaders[i], res.rawHeaders[i+1]);
              resolve(new Response(Buffer.concat(chunks), { status: res.statusCode, headers: resultHeaders }));
            } catch (error) { reject(error); }
          });
        req.on("error", reject);
        req.end(JSON.stringify(data));
      });
    }
    async function account() {
      const email = randomUUID() + "@example.in";
      const r = await jsonPost("/auth/register", { email, password: pass, full_name: "Fixture Member", account_type: "STAFF" });
      assert.equal(r.status, 201);
      return { email, id: (await r.json()).id };
    }
    async function login(user, browser = false) {
      const r = await jsonPost("/auth/login", { email: user.email, password: pass }, browser ? { Accept: "cookie-session" } : {});
      assert.equal(r.status, 200);
      return r;
    }
    async function lab() {
      return seed.laboratories.create({ data: {
        id: randomUUID(), name: "Fixture Lab", code: randomUUID(), license_number: "TEST",
      } });
    }
    const a = await account(), b = await account(), platform = await account();
    const labA = await lab(), labB = await lab();
    const members = {};
    for (const [user, location, role] of [[a, labA, "LAB_ADMIN"], [b, labB, "LAB_ADMIN"]]) {
      members[user.id] = await seed.laboratory_memberships.create({ data: {
        id: randomUUID(), user_id: user.id, laboratory_id: location.id, role,
      } });
      await seed.$transaction(async tx => {
        await tx.$queryRaw `SELECT set_config('app.current_tenant_id', ${location.id}, true)`;
        await tx.laboratory_resources.create({ data: {
          id: randomUUID(), laboratory_id: location.id, name: "Synthetic resource", resource_type: "fixture",
        } });
      });
    }
    await seed.users.update({ where: { id: platform.id }, data: { is_platform_admin: true } });
    const tokens = await (await login(a)).json();
    const access = tokens.access_token;
    const claims = decodeJwt(access);
    const tokenB = (await (await login(b)).json()).access_token;
    const admin = (await (await login(platform)).json()).access_token;
    const profile = (token, extra = {}) => fetch(me, { headers: { ...bearer(token), ...extra } });
    const getRows = tx => tx.laboratory_resources.findMany({ select: { laboratory_id: true } });
    const read = (token, id, options = {}, query = getRows) => tenants.read(incoming(token),
      { laboratoryId: id, permission: "MANAGE_EQUIPMENT", ...options }, query);
    const forbidden = err => err.getStatus?.() === 403;

    await t.test("active profile matches the full FastAPI wire contract", async () => {
      const old = await (await fetch(fast + "/auth/me", { headers: bearer(access) })).json();
      old.created_at = new Date(old.created_at).toISOString();
      const r = await profile(access, { "X-Tenant-ID": labB.id, Origin: "https://cross-origin.invalid" });
      assert.equal(r.status, 200);
      assert.equal(r.headers.get("cache-control"), "no-store");
      assert.equal(r.headers.get("access-control-allow-origin"), null);
      assert.equal(r.headers.get("set-cookie"), null);
      assert.deepEqual(await r.json(), old);
      assert.deepEqual(old.memberships.map(m => m.laboratory_id), [labA.id]);
    });
    await t.test("self profiles bind only validated X25519 metadata to each owner", async () => {
      function publicKey() {
        const jwk = generateKeyPairSync("x25519").publicKey.export({ format: "jwk" });
        return Buffer.from(jwk.x, "base64url").toString("base64");
      }
      const patientKey = publicKey(), doctorKey = publicKey(), historical = publicKey();
      const owner = await account();
      const ownerAccess = (await (await login(owner)).json()).access_token;
      const patient = await seed.global_patients.create({ data: { id: randomUUID(), patient_public_key: patientKey.slice(0, -1) } });
      await seed.users.update({ where: { id: owner.id }, data: { global_patient_id: patient.id, is_doctor: true } });
      async function keyRow(owner, version, key, status) {
        return seed.doctor_encryption_keys.create({ data: { id: randomUUID(), user_id: owner, key_version: version,
          public_key_b64: key, status, key_fingerprint: "synthetic-fixture" } });
      }
      await keyRow(owner.id, 1, historical, "ROTATED");
      const active = await keyRow(owner.id, 2, doctorKey, "ACTIVE");
      await keyRow(b.id, 3, publicKey(), "ACTIVE");
      async function verify(token, patientExpected, doctorExpected) {
        for (const url of [me, fast + "/auth/me"]) {
          const res = await fetch(url, { headers: bearer(token) });
          assert.equal(res.status, 200);
          const p = await res.json();
          assert.equal(p.patient_public_key, patientExpected);
          assert.equal(p.doctor_public_key, doctorExpected);
          assert.ok(!Object.keys(p).some(k => /private|password|signing|capsule|token|secret/.test(k)));
        }
      }
      await verify(ownerAccess, patientKey.slice(0, -1), doctorKey); // Cached legacy clients compare the stored spelling.
      await verify(tokenB, null, null); // Registry row alone cannot make a non-doctor a doctor.
      const otherSession = (await (await login(owner)).json()).access_token;
      await seed.user_sessions.update({ where: { id: decodeJwt(otherSession).session_id }, data: { is_revoked: true } });
      for (const url of [me, fast + "/auth/me"]) {
        const denied = await fetch(url, { headers: bearer(otherSession) });
        assert.equal(denied.status, 401);
        assert.deepEqual(Object.keys(await denied.json()), ["detail"]);
      }
      await seed.users.update({ where: { id: owner.id }, data: { is_active: false } });
      for (const url of [me, fast + "/auth/me"]) {
        const denied = await fetch(url, { headers: bearer(ownerAccess) });
        assert.equal(denied.status, 403);
        assert.deepEqual(Object.keys(await denied.json()), ["detail"]);
      }
      await seed.users.update({ where: { id: owner.id }, data: { is_active: true } });
      await seed.global_patients.update({ where: { id: patient.id }, data: { patient_public_key: "invalid legacy text" } });
      await verify(ownerAccess, null, doctorKey);
      await seed.doctor_encryption_keys.update({ where: { id: active.id }, data: { status: "REVOKED", revoked_at: new Date() } });
      await verify(ownerAccess, null, null);
    });
    await t.test("branch scope is denied for synthetic branches in either lab on revision 0019", async () => {
      const catalog = await database.read(tx => tx.$queryRaw`SELECT table_name, column_name FROM information_schema.columns
        WHERE table_schema = 'public' AND (table_name LIKE '%branch%' OR column_name LIKE '%branch%')`);
      assert.deepEqual(catalog, []);
      for (const branchId of [randomUUID(), randomUUID()]) {
        await assert.rejects(read(access, labA.id, { branchId }), forbidden);
        await assert.rejects(read(access, labB.id, { branchId }), forbidden);
        await assert.rejects(read(tokenB, labB.id, { branchId }), forbidden);
      }
    });
    await t.test("browser cookie, bearer precedence, CSRF and FastAPI logout", async () => {
      const r = await login(a, true);
      assert.deepEqual(await r.json(), { authenticated: true });
      const cookie = r.headers.getSetCookie().map(c => c.split(";")[0]).join("; ");
      const csrf = /(?:^|; )csrf_token=([^;]+)/.exec(cookie)[1];
      assert.equal((await fetch(me, { headers: { Cookie: cookie } })).status, 200);
      assert.equal((await fetch(me, { headers: { Cookie: cookie, Authorization: "Bearer invalid" } })).status, 401);
      await assert.rejects(verifyAccess({ method: "POST", headers: { cookie } }), forbidden);
      await assert.rejects(verifyAccess({ method: "POST", headers: { cookie, "x-csrf-token": "invalid" } }), forbidden);
      await verifyAccess({ method: "POST", headers: { cookie, "x-csrf-token": csrf } });
      assert.equal((await jsonPost("/auth/logout", {}, { Cookie: cookie, "X-CSRF-Token": csrf })).status, 200);
      assert.equal((await fetch(me, { headers: { Cookie: cookie } })).status, 401);
    });
    const key = process.env.SECRET_KEY;
    for (const [name, overrides] of [
      ["expired access token", { exp: claims.iat - 1 }], ["future issued-at", { iat: claims.exp + 60 }],
      ["future not-before", { nbf: claims.exp + 60 }], ["wrong issuer", { iss: "other" }], ["wrong audience", { aud: "other" }],
      ["wrong token type", { type: "refresh" }], ["missing expiry", { exp: undefined }],
      ["malformed subject", { sub: "invalid" }], ["missing session", { session_id: undefined }],
      ["different session owner", { sub: b.id }], ["unknown session", { session_id: randomUUID() }],
    ]) {
      await t.test(name, async () => {
        const r = await profile(await sign({ ...claims, ...overrides }, key));
        assert.equal(r.status, 401);
        assert.deepEqual(await r.json(), { detail: "Authentication required" });
      });
    }
    await t.test("missing, malformed and incorrectly signed credentials", async () => {
      for (const headers of [{}, { Authorization: "Basic invalid" }, bearer("malformed"), bearer(await sign(claims, pass)),
                             bearer(await sign(claims, key, "HS384"))]) {
        const r = await fetch(me, { headers });
        assert.equal(r.status, 401);
        assert.deepEqual(await r.json(), { detail: "Authentication required" });
      }
    });
    await t.test("role and tenant hints cannot override the authoritative account and membership", async () => {
      const hinted = await sign({ ...claims, is_platform_admin: true, laboratory_id: labB.id }, key);
      assert.equal((await (await profile(hinted)).json()).is_platform_admin, false);
      await assert.rejects(read(hinted, labB.id), forbidden);
    });
    await t.test("all five laboratory roles match the live FastAPI permission matrix", () => {
      const matrix = JSON.parse(process.env.AUTH_TEST_PERMISSIONS);
      const permissions = new Set(Object.values(matrix).flat().concat("UNKNOWN"));
      for (const [role, granted] of Object.entries(matrix)) {
        for (const permission of permissions) assert.equal(hasPermission(role, permission), granted.includes(permission));
      }
      assert.equal(hasPermission("UNKNOWN", "VIEW_ORDER"), false);
    });
    await t.test("refresh rotation and reuse revoke the authoritative session", async () => {
      const other = await (await login(a)).json();
      const rotated = await jsonPost("/auth/refresh", { refresh_token: other.refresh_token });
      assert.equal(rotated.status, 200);
      const current = (await rotated.json()).access_token;
      assert.equal((await profile(current)).status, 200);
      assert.equal((await jsonPost("/auth/refresh", { refresh_token: other.refresh_token })).status, 401);
      assert.equal((await profile(current)).status, 401);
      assert.equal((await profile(other.access_token)).status, 401);
    });
    await t.test("expired server session", async () => {
      const other = (await (await login(a)).json()).access_token;
      const session = decodeJwt(other).session_id;
      await seed.$executeRaw `UPDATE user_sessions SET expires_at = clock_timestamp() + interval '60 seconds' WHERE id = ${session}::uuid`;
      assert.equal((await profile(other)).status, 200);
      await seed.$executeRaw `UPDATE user_sessions SET expires_at = clock_timestamp() - interval '1 second' WHERE id = ${session}::uuid`;
      assert.equal((await profile(other)).status, 401);
    });
    await t.test("explicit revocation through FastAPI invalidates the existing token", async () => {
      const other = (await (await login(a)).json()).access_token;
      const r = await fetch(fast + "/auth/sessions/" + decodeJwt(other).session_id, { method: "DELETE", headers: bearer(access) });
      assert.equal(r.status, 204);
      assert.equal((await profile(other)).status, 401);
    });
    await t.test("disabled account uses is_active; password-login lock does not revoke a live session", async () => {
      await seed.users.update({ where: { id: a.id }, data: { is_active: false } });
      assert.equal((await profile(access)).status, 403);
      await assert.rejects(read(access, labA.id), forbidden);
      await seed.users.update({ where: { id: a.id }, data: { is_active: true, locked_until: new Date(Date.now() + 90000) } });
      assert.equal((await profile(access)).status, 200);
      await seed.users.update({ where: { id: a.id }, data: { locked_until: null } });
    });
    await t.test("RLS exposes only the selected lab; platform roles, branch requests and missing scope are denied", async () => {
      assert.deepEqual(await read(access, labA.id), [{ laboratory_id: labA.id }]);
      assert.deepEqual(await read(tokenB, labB.id), [{ laboratory_id: labB.id }]);
      for (const [token, id, options] of [[access, labB.id, {}], [tokenB, labA.id, {}], [admin, labA.id, {}],
               [access, undefined, {}], [access, labA.id, { branchId: randomUUID() }], [access, labA.id, { branchId: "" }]]) {
        await assert.rejects(read(token, id, options), forbidden);
      }
      const noLab = await (await profile(admin)).json();
      assert.deepEqual(noLab.memberships, []);
      assert.equal(noLab.is_platform_admin, true);
      const other = await read(access, labA.id, {}, tx => tx.laboratory_resources.findMany({
        where: { laboratory_id: labB.id }, select: { id: true },
      }));
      assert.deepEqual(other, []);
    });
    await t.test("role changes, inactive labs, inactive and removed memberships take effect on the same JWT", async () => {
      const member = { id: members[a.id].id };
      await seed.laboratory_memberships.update({ where: member, data: { role: "TECHNICIAN" } });
      await assert.rejects(read(access, labA.id), forbidden);
      assert.equal((await read(access, labA.id, { permission: "VIEW_ORDER" })).length, 1);
      await seed.laboratory_memberships.update({ where: member, data: { role: "LAB_ADMIN", is_active: false } });
      assert.deepEqual((await (await profile(access)).json()).memberships, []);
      await assert.rejects(read(access, labA.id), forbidden);
      await seed.laboratory_memberships.update({ where: member, data: { is_active: true } });
      await seed.laboratories.update({ where: { id: labA.id }, data: { is_active: false } });
      await assert.rejects(read(access, labA.id), forbidden);
      assert.deepEqual((await (await profile(access)).json()).memberships, []);
      await seed.laboratories.update({ where: { id: labA.id }, data: { is_active: true } });
      await seed.laboratory_memberships.delete({ where: member });
      await assert.rejects(read(access, labA.id), forbidden);
      await seed.laboratory_memberships.create({ data: { ...members[a.id] } });
    });
    await t.test("two pooled readers clear tenant context after concurrent commits and a rollback", async () => {
      const inspect = async tx => {
        const [row] = await tx.$queryRaw `SELECT pg_backend_pid() AS pid,
          nullif(current_setting('app.current_tenant_id', true), '') AS tenant,
          current_setting('transaction_read_only') AS mode,
          row_security_active('laboratory_resources') AS rls`;
        await tx.$executeRaw `SELECT pg_sleep(0.06)`;
        return { ...row, visible: (await getRows(tx)).map(r => r.laboratory_id) };
      };
      const scoped = await Promise.all([read(access, labA.id, {}, inspect), read(tokenB, labB.id, {}, inspect)]);
      const pids = new Set(scoped.map(r => r.pid));
      assert.equal(pids.size, 2);
      for (const [i, lab] of [labA, labB].entries()) {
        assert.equal(scoped[i].tenant, lab.id);
        assert.deepEqual(scoped[i].visible, [lab.id]);
        assert.equal(scoped[i].mode, "on");
        assert.equal(scoped[i].rls, true);
      }
      await assert.rejects(read(access, labA.id, {}, async () => { throw new Error("test rollback"); }));
      const clean = await Promise.all([database.read(inspect), database.read(inspect)]);
      assert.equal(new Set(clean.map(r => r.pid)).size, 2);
      for (const r of clean) {
        assert.ok(pids.has(r.pid));
        assert.equal(r.tenant, null);
        assert.deepEqual(r.visible, []);
      }
    });
    await t.test("reader grants exclude secrets, token digests and writes", async () => {
      const [row] = await database.read(tx => tx.$queryRaw `SELECT
        has_column_privilege(current_user,'users','password_hash','SELECT') AS password,
        has_column_privilege(current_user,'user_sessions','session_token_hash','SELECT') AS digest,
        has_table_privilege(current_user,'refresh_tokens','SELECT') AS refresh,
        has_any_column_privilege(current_user,'users','UPDATE') AS writable,
        has_table_privilege(current_user,'diagnostic_reports','SELECT') AS reports,
        has_column_privilege(current_user,'global_patients','recovery_capsule','SELECT') AS recovery,
        has_any_column_privilege(current_user,'doctor_key_challenges','SELECT') AS challenge,
        has_any_column_privilege(current_user,'doctor_encryption_keys','UPDATE') AS key_write`);
      assert.ok(Object.values(row).every(flag => flag === false));
    });
    await t.test("audit records contain only allowlisted metadata", () => {
      assert.ok(audit.length > 10);
      for (const line of audit) {
        const event = JSON.parse(line);
        assert.ok(["AUTH_ACCESS", "AUTH_DENIED"].includes(event.event));
        assert.ok(Object.keys(event).every(k => ["event", "eventId", "action", "userId", "status"].includes(k)));
        assert.ok(!line.includes(a.email) && !line.includes(access) && !line.includes(pass));
      }
    });
    await t.test("direct auth endpoint is rate limited", async () => {
      let response;
      for (let i = 0; i < 121 && response?.status !== 429; i++) response = await fetch(me, { method: "OPTIONS" });
      assert.equal(response.status, 429);
      assert.ok(response.headers.has("retry-after"));
    });
  } finally {
    await app.close();
    await seed.$disconnect();
  }
});
