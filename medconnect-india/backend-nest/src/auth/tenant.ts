import { ForbiddenException, Injectable } from "@nestjs/common";
import type { IncomingMessage } from "node:http";
import type { ReadTransaction } from "../database.js";
import { uuidPattern } from "./credentials.js";
import { SessionAccess } from "./session.js";
import { hasPermission, type Permission } from "./permissions.js";

export interface TenantScope {
  laboratoryId: string;
  branchId?: string;
  permission: Permission;
}

@Injectable()
export class TenantReader {
  constructor(private readonly sessions: SessionAccess) {}

  read<T>(request: IncomingMessage, scope: TenantScope, query: (tx: ReadTransaction) => Promise<T>) {
    return this.sessions.read(request, "tenant", async (tx, profile) => {
      if (!scope || typeof scope.laboratoryId !== "string" || !uuidPattern.test(scope.laboratoryId) ||
          scope.branchId !== undefined) throw new ForbiddenException({ detail: "Access denied" });
      const lab = scope.laboratoryId.toLowerCase();
      const member = profile.memberships.find(m => m.laboratory_id === lab);
      if (!member || !hasPermission(member.role, scope.permission)) {
        throw new ForbiddenException({ detail: "Access denied" });
      }
      await tx.$queryRaw`SELECT set_config('app.current_tenant_id', ${lab}, true)`;
      return query(tx);
    });
  }
}
