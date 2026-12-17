import 'package:flutter/widgets.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;

import 'app/app.dart';
import 'app/app_guard.dart';
import 'app/pinned_http_client.dart';
import 'app/integrity_policy.dart';
import 'app/configuration.dart';
import 'core/api_client.dart';
import 'features/auth/auth_service.dart';
import 'features/auth/session_controller.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  AppConfig config;
  SecurityIntegrityPolicy security;
  try {
    config = AppConfig.fromBuild();
    security = SecurityIntegrityPolicy.fromBuild(config)
      ..validatePosture(enforcePins: true);
  } on StateError {
    runApp(const AarogenApp(config: null, session: null));
    return;
  } on FormatException {
    runApp(const AarogenApp(config: null, session: null));
    return;
  } on ArgumentError {
    runApp(const AarogenApp(config: null, session: null));
    return;
  }
  if (!security.isDebugBuild) {
    try {
      const signer = String.fromEnvironment('AAROGEN_SIGNING_CERT_SHA256');
      final signals = await const MethodChannel('aarogen/integrity')
          .invokeMapMethod<String, Object?>('signals')
          .timeout(const Duration(seconds: 5));
      if (!security.acceptsSigner(signals, signer)) {
        throw StateError('Unrecognized application signer.');
      }
    } catch (_) {
      runApp(const AarogenApp(config: null, session: null));
      return;
    }
  }
  final api = ApiClient(
    config,
    security.requiresStrictTls || security.spkiPinsSha256.isNotEmpty
        ? createPinnedHttpClient(security)
        : http.Client(),
  );
  final store = SecureSessionStore(
    '${config.environment.name}:${config.apiBase.origin}',
  );
  runApp(
    AarogenApp(
      config: config,
      protection: const AndroidProtection(),
      session: SessionController(AuthService(api), store),
    ),
  );
}
