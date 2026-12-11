import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/main.dart' as app;
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('Android reaches the disposable FastAPI service', (tester) async {
    final config = AppConfig.fromBuild();
    expect(config.apiBase.host, '10.0.2.2');
    final client = http.Client();
    addTearDown(client.close);
    final health = object(
      await ApiClient(config, client).request('GET', '/health'),
    );
    expect(health['environment'], 'testing');
    expect(health['database_connected'], true);
  }, skip: !const bool.fromEnvironment('AAROGEN_ANDROID_LIVE'));

  testWidgets('Android session storage can write, read and delete', (
    tester,
  ) async {
    final store = SecureSessionStore('android001.integration.test');
    addTearDown(store.clear);
    await store.write('TEST ONLY synthetic refresh value');
    expect(await store.read(), 'TEST ONLY synthetic refresh value');
    await store.clear();
    expect(await store.read(), isNull);
  });

  testWidgets('Android starts on the native AAROGEN welcome screen', (
    tester,
  ) async {
    app.main();
    await tester.pumpAndSettle();
    expect(find.text('AAROGEN'), findsOneWidget);
    expect(find.widgetWithText(FilledButton, 'Sign in'), findsOneWidget);
    expect(find.text('Digital Health Card'), findsNothing);
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();
    expect(find.byKey(const ValueKey('Email')), findsOneWidget);
    expect(find.byKey(const ValueKey('Password')), findsOneWidget);
  });
}
