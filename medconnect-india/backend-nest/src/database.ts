import { HttpException, Injectable, OnModuleDestroy, ServiceUnavailableException } from "@nestjs/common";
import { PrismaPg } from "@prisma/adapter-pg";
import { PrismaClient, type Prisma } from "./generated/prisma/client.js";

export type ReadTransaction = Prisma.TransactionClient;

@Injectable()
export class Database implements OnModuleDestroy {
  private readonly client: PrismaClient;

  constructor() {
    const url = process.env.NEST_DATABASE_URL;
    if (!url || !/^postgres(?:ql)?:\/\//.test(url)) {
      throw new Error("Set NEST_DATABASE_URL to the restricted PostgreSQL reader connection.");
    }
    this.client = new PrismaClient({ adapter: new PrismaPg({
      connectionString: url,
      max: 2,
      connectionTimeoutMillis: 2000,
      statement_timeout: 2000,
      // The pg adapter decodes timestamptz as UTC, so request UTC text from PostgreSQL.
      options: "-c default_transaction_read_only=on -c TimeZone=UTC",
    }) });
  }

  async read<T>(query: (tx: ReadTransaction) => Promise<T>): Promise<T> {
    try {
      return await this.client.$transaction(async tx => {
        const [role] = await tx.$queryRaw<{ safe: boolean }[]>`
          SELECT current_user = 'aarogen_auth_reader'
             AND NOT rolcreatedb AND NOT rolcreaterole
             AND has_column_privilege(current_user,'public.users','id','SELECT')
             AND NOT has_any_column_privilege(current_user,'public.users','UPDATE')
             AND NOT rolsuper AND NOT rolbypassrls AND current_setting('transaction_read_only') = 'on'
             AND current_setting('row_security') = 'on' AND current_setting('TimeZone') = 'UTC'
             AND NULLIF(current_setting('app.current_tenant_id', true), '') IS NULL AS safe
          FROM pg_roles WHERE rolname = current_user
        `;
        if (!role?.safe) throw new ServiceUnavailableException({ detail: "Service unavailable" });
        return query(tx);
      }, { isolationLevel: "RepeatableRead" });
    } catch (error) {
      if (error instanceof HttpException) throw error;
      throw new ServiceUnavailableException({ detail: "Service unavailable" });
    }
  }

  async ready(): Promise<boolean> {
    try {
      return await this.read(async () => true);
    } catch {
      return false;
    }
  }

  async onModuleDestroy() {
    await this.client.$disconnect();
  }
}
