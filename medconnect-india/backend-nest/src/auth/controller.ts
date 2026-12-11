import { Controller, Get, Req, UseGuards } from "@nestjs/common";
import { ApiBearerAuth, ApiCookieAuth, ApiForbiddenResponse, ApiOkResponse, ApiServiceUnavailableResponse,
  ApiTooManyRequestsResponse, ApiUnauthorizedResponse } from "@nestjs/swagger";
import { SelfProfile } from "./profile.js";
import { AuthenticationGuard, type AuthRequest } from "./session.js";

@Controller("auth")
export class AuthController {
  @Get("me")
  @UseGuards(AuthenticationGuard)
  @ApiBearerAuth()
  @ApiCookieAuth("access_token")
  @ApiOkResponse({ type: SelfProfile })
  @ApiUnauthorizedResponse({ description: "Missing or invalid credentials or session" })
  @ApiForbiddenResponse({ description: "Account access denied" })
  @ApiTooManyRequestsResponse({ description: "Request limit exceeded" })
  @ApiServiceUnavailableResponse({ description: "Session validation unavailable" })
  me(@Req() request: AuthRequest) { return request.profile!; }
}
