import { ForbiddenException, ServiceUnavailableException, UnauthorizedException } from "@nestjs/common";
import { timingSafeEqual } from "node:crypto";
import type { IncomingMessage } from "node:http";
import { parseCookie } from "cookie";
import { jwtVerify } from "jose";

export const uuidPattern = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i;
const publicDevelopmentKey = "09d25e094faa6ca2556c818166b7a9563b93f7099f6f0f4caa6cf63b88e8d3e7";

export function denied() {
  return new UnauthorizedException({ detail: "Authentication required" });
}

export function unavailable() {
  return new ServiceUnavailableException({ detail: "Authentication service unavailable" });
}

export async function verifyAccess(request: IncomingMessage) {
  const cookies = parseCookie(request.headers.cookie ?? "");
  const authorization = request.headers.authorization;
  let token = cookies.access_token;
  if (authorization !== undefined) {
    const bearer = /^Bearer ([^\s,]+)$/i.exec(authorization);
    if (!bearer) throw denied();
    token = bearer[1];
  } else if (token && !["GET", "HEAD", "OPTIONS"].includes(request.method ?? "")) {
    const header = request.headers["x-csrf-token"];
    const cookie = Buffer.from(cookies.csrf_token ?? "");
    const received = Buffer.from(typeof header === "string" ? header : "");
    if (!cookie.length || cookie.length !== received.length || !timingSafeEqual(cookie, received)) {
      throw new ForbiddenException({ detail: "Access denied" });
    }
  }
  if (!token || token.length > 8192) throw denied();
  const key = process.env.SECRET_KEY;
  const algorithm = process.env.ALGORITHM ?? "HS256";
  if (!key || Buffer.byteLength(key) < 32 || key === publicDevelopmentKey ||
      /change|replace/i.test(key) || algorithm !== "HS256") throw unavailable();
  try {
    const { payload } = await jwtVerify(token, new TextEncoder().encode(key), {
      algorithms: [algorithm], requiredClaims: ["sub", "iat", "exp", "session_id", "type"],
    });
    if (payload.type !== "access" || payload.iss !== undefined || payload.aud !== undefined ||
        !Number.isSafeInteger(payload.iat) || payload.iat! > Math.floor(Date.now() / 1000) ||
        !Number.isSafeInteger(payload.exp) || typeof payload.sub !== "string" || !uuidPattern.test(payload.sub) ||
        typeof payload.session_id !== "string" || !uuidPattern.test(payload.session_id)) throw denied();
    return { userId: payload.sub, sessionId: payload.session_id, expires: payload.exp! };
  } catch {
    throw denied();
  }
}
