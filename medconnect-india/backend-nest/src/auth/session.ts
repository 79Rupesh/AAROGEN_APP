import { CanActivate, ExecutionContext, ForbiddenException, HttpException, Injectable } from "@nestjs/common";
import type { IncomingMessage, ServerResponse } from "node:http";
import { randomUUID } from "node:crypto";
import { Database, type ReadTransaction } from "../database.js";
import { denied, verifyAccess } from "./credentials.js";
import { vaultMetadata, type SelfProfile } from "./profile.js";

export interface AuthRequest extends IncomingMessage { profile?: SelfProfile }

@Injectable()
export class SessionAccess {
  constructor(private readonly database: Database) {}

  async read<T>(request: IncomingMessage, action: "profile" | "tenant",
                use: (tx: ReadTransaction, profile: SelfProfile) => Promise<T>): Promise<T> {
    const eventId = randomUUID();
    let userId: string | undefined;
    try {
      const claims = await verifyAccess(request);
      const result = await this.database.read(async tx => {
        const now = new Date();
        if (claims.expires * 1000 <= now.getTime()) throw denied();
        const user = await tx.users.findUnique({
          where: { id: claims.userId },
          select: {
            id: true, email: true, full_name: true, phone_number: true, account_type: true, is_active: true,
            is_platform_admin: true, is_doctor: true, is_doctor_verified: true, is_phone_verified: true,
            global_patient_id: true, created_at: true,
            user_sessions: { where: { id: claims.sessionId, is_revoked: false, expires_at: { gt: now } }, select: { id: true } },
            laboratory_memberships: {
              where: { is_active: true, laboratories: { is_active: true } },
              select: { laboratory_id: true, role: true, laboratories: { select: { name: true, code: true } } },
              orderBy: { laboratory_id: "asc" },
            },
          },
        });
        if (!user) throw denied();
        if (!user.is_active) throw new ForbiddenException({ detail: "Access denied" });
        if (!user.user_sessions.length) throw denied();
        userId = user.id;
        const { user_sessions: _sessions, laboratory_memberships, created_at, ...fields } = user;
        return use(tx, {
          ...fields, created_at: created_at.toISOString(),
          ...(action === "profile" ? await vaultMetadata(tx, user) : { patient_public_key: null, doctor_public_key: null }),
          demo_reports_enabled: ["development", "testing"].includes(process.env.ENVIRONMENT ?? "development"),
          memberships: laboratory_memberships.map(m => ({
            laboratory_id: m.laboratory_id, laboratory_name: m.laboratories.name,
            laboratory_code: m.laboratories.code, role: m.role, is_active: true,
          })),
        });
      });
      console.info(JSON.stringify({ event: "AUTH_ACCESS", eventId, action, userId, status: 200 }));
      return result;
    } catch (error) {
      console.warn(JSON.stringify({ event: "AUTH_DENIED", eventId, action, userId,
        status: error instanceof HttpException ? error.getStatus() : 503 }));
      throw error;
    }
  }
}

@Injectable()
export class AuthenticationGuard implements CanActivate {
  constructor(private readonly sessions: SessionAccess) {}

  async canActivate(context: ExecutionContext) {
    const http = context.switchToHttp();
    const request = http.getRequest<AuthRequest>();
    try {
      request.profile = await this.sessions.read(request, "profile", async (_tx, profile) => profile);
      return true;
    } catch (error) {
      if (error instanceof HttpException && error.getStatus() === 401) {
        http.getResponse<ServerResponse>().setHeader("WWW-Authenticate", "Bearer");
      }
      throw error;
    }
  }
}
