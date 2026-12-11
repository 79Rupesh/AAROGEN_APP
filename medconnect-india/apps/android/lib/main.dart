import 'package:flutter/widgets.dart';
import 'package:http/http.dart' as http;

import 'app/app.dart';
import 'app/configuration.dart';
import 'core/api_client.dart';
import 'features/auth/auth_service.dart';
import 'features/auth/session_controller.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  AppConfig config;
  try {
    config = AppConfig.fromBuild();
  } on FormatException {
    runApp(const AarogenApp(config: null, session: null));
    return;
  } on ArgumentError {
    runApp(const AarogenApp(config: null, session: null));
    return;
  }
  final api = ApiClient(config, http.Client());
  final store = SecureSessionStore(
    '${config.environment.name}:${config.apiBase.origin}',
  );
  runApp(
    AarogenApp(
      config: config,
      session: SessionController(AuthService(api), store),
    ),
  );
}
