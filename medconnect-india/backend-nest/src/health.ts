import { Controller, Get, Header, HttpException } from "@nestjs/common";
import { ApiOkResponse, ApiProperty, ApiServiceUnavailableResponse } from "@nestjs/swagger";
import { Database } from "./database.js";

class HealthResponse {
  @ApiProperty({ enum: ["healthy", "degraded"] }) status!: "healthy" | "degraded";
  @ApiProperty() project!: string;
  @ApiProperty() version!: string;
  @ApiProperty() environment!: string;
  @ApiProperty() database_connected!: boolean;
  @ApiProperty({ format: "date-time", type: String }) timestamp!: string;
}

@Controller("health")
export class HealthController {
  constructor(private readonly database: Database) {}

  @Get()
  @Header("Cache-Control", "no-store")
  @ApiOkResponse({ type: HealthResponse })
  @ApiServiceUnavailableResponse({ type: HealthResponse })
  async check(): Promise<HealthResponse> {
    const connected = await this.database.ready();
    const body: HealthResponse = {
      status: connected ? "healthy" : "degraded",
      project: process.env.PROJECT_NAME ?? "AAROGEN",
      version: process.env.VERSION ?? "0.1.0",
      environment: process.env.ENVIRONMENT ?? "development",
      database_connected: connected,
      timestamp: new Date().toISOString(),
    };
    if (!connected) throw new HttpException(body, 503);
    return body;
  }
}
