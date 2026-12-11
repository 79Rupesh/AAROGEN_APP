import 'dart:convert';

import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

final sampleConfig = AppConfig.parse(
  environment: 'local',
  api: 'http://10.0.2.2:8000',
  debug: true,
);

http.Response response(Object data, [int status = 200]) => http.Response(
  jsonEncode(data),
  status,
  headers: {'content-type': 'application/json'},
);

const tokens = {
  'access_token': 'access-fictional',
  'refresh_token': 'refresh-fictional',
  'expires_in_seconds': 900,
};
const patientProfile = {
  'full_name': 'Test Patient',
  'email': 'patient@example.com',
  'is_active': true,
  'is_doctor_verified': false,
  'account_type': 'PATIENT',
  'memberships': [],
};

class MemoryStore implements SessionStore {
  String? value;
  bool failClear = false;
  @override
  Future<String?> read() async => value;
  @override
  Future<void> write(String token) async => value = token;
  @override
  Future<void> clear() async {
    if (failClear) throw StateError('Synthetic storage failure');
    value = null;
  }
}

SessionController sessionFor(
  Future<http.Response> Function(http.Request) handler, [
  MemoryStore? store,
]) => SessionController(
  AuthService(ApiClient(sampleConfig, MockClient(handler))),
  store ?? MemoryStore(),
);
