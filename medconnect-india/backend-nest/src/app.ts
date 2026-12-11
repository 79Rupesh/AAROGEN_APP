import "reflect-metadata";
import { Module } from "@nestjs/common";
import { NestFactory } from "@nestjs/core";
import { DocumentBuilder, SwaggerModule } from "@nestjs/swagger";
import { Database } from "./database.js";
import { HealthController } from "./health.js";
import { AuthController } from "./auth/controller.js";
import { AuthenticationGuard, SessionAccess } from "./auth/session.js";
import { TenantReader } from "./auth/tenant.js";
import { rateLimit, ipKeyGenerator } from "express-rate-limit";
import type { IncomingMessage, ServerResponse } from "node:http";

@Module({ controllers: [HealthController, AuthController], providers: [Database, SessionAccess, AuthenticationGuard, TenantReader] })
class AppModule {}

export async function createApp() {
  const app = await NestFactory.create(AppModule, { logger: ["error", "warn"], abortOnError: false });
  // No cross-origin credential sharing. The existing same-origin proxy remains the browser boundary.
  app.use("/api/v1/auth", (_req: IncomingMessage, res: ServerResponse, next: () => void) => {
    res.setHeader("Cache-Control", "no-store");
    res.setHeader("X-Content-Type-Options", "nosniff");
    res.setHeader("Referrer-Policy", "no-referrer");
    res.setHeader("Vary", "Authorization, Cookie");
    next();
  }, rateLimit({
    windowMs: 60_000, limit: 120, standardHeaders: "draft-7", legacyHeaders: false,
    keyGenerator: req => ipKeyGenerator(req.socket.remoteAddress ?? "127.0.0.1"),
    message: { detail: "Too many requests" },
  }));
  app.setGlobalPrefix("api/v1");
  const config = new DocumentBuilder().setTitle("AAROGEN").setVersion(process.env.VERSION ?? "0.1.0")
    .addBearerAuth().addCookieAuth("access_token", { type: "apiKey", in: "cookie", name: "access_token" }, "access_token").build();
  SwaggerModule.setup("docs", app, SwaggerModule.createDocument(app, config), {
    ui: false, raw: ["json"], jsonDocumentUrl: "openapi.json",
  });
  return app;
}
