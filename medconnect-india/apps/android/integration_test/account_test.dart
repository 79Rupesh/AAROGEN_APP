import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/app.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';

import '../test/live_account_test.dart' show readTestCode;
import 'smoke_test.dart' as smoke;

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  smoke.main();
  const live = bool.fromEnvironment('AAROGEN_ANDROID_LIVE');
  testWidgets('native verification, recovery and session lifecycle', (
    tester,
  ) async {
    final config = AppConfig.fromBuild();
    expect(config.apiBase.host, '10.0.2.2');
    final client = http.Client();
    addTearDown(client.close);
    final api = ApiClient(config, client);
    final health = object(await api.request('GET', '/health'));
    expect(health['environment'], 'testing');

    // The fixture writes into this user-0 debug app cache through run-as.
    final mailbox = Directory(
      '/data/user/0/com.aarogen.health/cache/android002',
    );
    final store = SecureSessionStore(
      'android002.acceptance:${config.apiBase.origin}',
    );
    const mobile = '9870200002';
    const email = 'android002-device@example.com';
    const name = 'TEST ONLY Device Patient';
    const password = 'Synthetic-only.Device.Pass.002';
    const changedPassword = 'Synthetic-only.Device.Reset.002';
    const registration = '919870200002-REGISTRATION';
    const recovery = '919870200002-ID_RECOVERY';
    const reset = 'android002-device-RESET';
    for (final item in [registration, recovery, reset]) {
      final file = File('${mailbox.path}/$item');
      if (await file.exists()) await file.delete();
    }
    await store.clear();
    final service = AuthService(api);
    final first = SessionController(service, store);
    final restarted = SessionController(service, store);
    addTearDown(() async {
      first.dispose();
      restarted.dispose();
      await store.clear();
      for (final item in [registration, recovery, reset]) {
        final file = File('${mailbox.path}/$item');
        if (await file.exists()) await file.delete();
      }
    });

    Future<void> tap(Finder button) async {
      FocusManager.instance.primaryFocus?.unfocus();
      await tester.pumpAndSettle();
      await tester.ensureVisible(button);
      await tester.pumpAndSettle();
      await tester.tap(button);
      await tester.pumpAndSettle();
    }

    Future<void> fill(String label, String value) async {
      final field = find.byKey(ValueKey(label));
      await tester.ensureVisible(field);
      await tester.enterText(field, value);
    }

    Future<void> signIn(String credential) async {
      await fill('Email', email);
      await fill('Password', credential);
      await tap(find.widgetWithText(FilledButton, 'Sign in'));
      expect(find.text('Digital Health Card'), findsOneWidget);
      expect(find.text('Branch Admin'), findsNothing);
    }

    await tester.pumpWidget(AarogenApp(config: config, session: first));
    await tester.pumpAndSettle();
    await tap(find.byTooltip('Language'));
    await tap(find.text('हिन्दी'));
    expect(find.text('साइन इन करें'), findsOneWidget);
    await tap(find.byTooltip('भाषा'));
    await tap(find.text('English'));

    await tap(find.widgetWithText(OutlinedButton, 'Create account'));
    await fill('Phone number', mobile);
    await tap(find.widgetWithText(FilledButton, 'Send verification code'));
    expect(find.text('Verify your mobile number'), findsOneWidget);
    await fill('Verification code', await readTestCode(mailbox, registration));
    await fill('Full name', name);
    await fill('Email', email);
    await fill('Password', password);
    await fill('Birth year (if needed)', '1990');
    await tap(find.widgetWithText(FilledButton, 'Verify and create account'));
    expect(
      find.text(
        'Mobile number verified and account created. Sign in to continue.',
      ),
      findsOneWidget,
    );
    await tap(find.widgetWithText(TextButton, 'Sign in'));
    await signIn(password);
    expect(first.profile?.verifiedPhone, true);
    await tap(find.byTooltip('Sign out'));
    expect(await store.read(), isNull);

    await tap(find.widgetWithText(TextButton, 'Recover Health ID'));
    await fill('Phone number', mobile);
    await tap(find.widgetWithText(FilledButton, 'Send verification code'));
    await fill('Verification code', await readTestCode(mailbox, recovery));
    await fill('Legal name', name);
    await fill('Birth year (if needed)', '1990');
    await tap(find.widgetWithText(FilledButton, 'Recover Health ID'));
    // Real network completion can happen after the last animation frame.
    // Only wait for the result. Never submit the OTP a second time.
    final healthId = find.textContaining('Permanent Health ID · ');
    for (var attempt = 0; attempt < 80 && healthId.evaluate().isEmpty; attempt++) {
      await tester.pump(const Duration(milliseconds: 250));
    }
    expect(healthId, findsOneWidget);

    await tap(find.widgetWithText(TextButton, 'Sign in'));
    await tap(find.widgetWithText(TextButton, 'Forgot password?'));
    await fill('Email', email);
    await tap(find.widgetWithText(FilledButton, 'Send reset code'));
    await fill('Reset code', await readTestCode(mailbox, reset));
    await fill('New password', changedPassword);
    await tap(find.widgetWithText(FilledButton, 'Confirm reset'));
    expect(
      find.text('Password reset confirmed. Sign in with your new password.'),
      findsOneWidget,
    );
    await tap(find.widgetWithText(TextButton, 'Sign in'));
    await signIn(changedPassword);

    final previousRefresh = await store.read();
    expect(previousRefresh != null, true);
    await tester.pumpWidget(
      AarogenApp(
        key: const ValueKey('restarted'),
        config: config,
        session: restarted,
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('Digital Health Card'), findsOneWidget);
    expect(await store.read() != previousRefresh, true);
    await expectLater(
      service.refresh(previousRefresh!),
      throwsA(
        isA<ApiFailure>().having(
          (error) => error.problem,
          'problem',
          ApiProblem.unauthorized,
        ),
      ),
    );
    await restarted.revalidate();
    await tester.pumpAndSettle();
    expect(
      find.text('Your session expired. Sign in again to continue.'),
      findsOneWidget,
    );
    expect(find.text('Digital Health Card'), findsNothing);
    expect(await store.read(), isNull);
  }, skip: !live);
}
