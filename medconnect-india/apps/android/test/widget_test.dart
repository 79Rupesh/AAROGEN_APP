import 'dart:async';

import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/app.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:http/http.dart' as http;

import 'support.dart';

void main() {
  testWidgets(
    'splash validates stored session before showing protected content',
    (tester) async {
      final store = MemoryStore()..value = 'synthetic-expired';
      final pending = Completer<http.Response>();
      final session = sessionFor((_) => pending.future, store);
      addTearDown(session.dispose);
      await tester.pumpWidget(
        AarogenApp(config: sampleConfig, session: session),
      );
      expect(find.text('Checking your session…'), findsOneWidget);
      expect(find.text('Digital Health Card'), findsNothing);
      pending.complete(response({}, 401));
      await tester.pumpAndSettle();
      expect(find.text('Sign in'), findsOneWidget);
      expect(store.value, isNull);
    },
  );

  testWidgets('welcome and login validation at large text on a small phone', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(360, 650);
    tester.view.devicePixelRatio = 1;
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    var requests = 0;
    final session = sessionFor((_) async {
      requests++;
      return response({}, 401);
    });
    addTearDown(session.dispose);
    await tester.pumpWidget(AarogenApp(config: sampleConfig, session: session));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.tap(find.widgetWithText(FilledButton, 'Sign in'));
    await tester.pumpAndSettle();
    expect(find.text('Enter a valid email address.'), findsOneWidget);
    expect(find.text('Enter your password.'), findsOneWidget);
    expect(tester.takeException(), isNull);
    expect(requests, 0);
  });

  testWidgets(
    'patient dashboard shows authorized data and clears on sign-out',
    (tester) async {
      final session = sessionFor((req) async {
        if (req.url.path.endsWith('/login')) return response(tokens);
        if (req.url.path.endsWith('/me')) return response(patientProfile);
        if (req.url.path.endsWith('/card')) {
          return response({
            'permanent_patient_id': '00123456789012',
            'card_status': 'ACTIVE',
          });
        }
        if (req.url.path.endsWith('/logout')) return response({});
        return response([]);
      });
      addTearDown(session.dispose);
      await tester.pumpWidget(
        AarogenApp(config: sampleConfig, session: session),
      );
      await tester.pumpAndSettle();
      await session.login('patient@example.com', 'synthetic password');
      await tester.pumpAndSettle();
      expect(session.state, SessionState.ready);
      expect(find.text('00123456789012'), findsOneWidget);
      expect(find.text('No records available.'), findsWidgets);
      expect(find.text('Pathologist'), findsNothing);
      await tester.tap(find.byTooltip('Sign out'));
      await tester.pumpAndSettle();
      expect(find.text('00123456789012'), findsNothing);
      expect(find.text('Sign in'), findsOneWidget);
    },
  );

  testWidgets(
    'unconfigured app does not show authentication or patient records',
    (tester) async {
      await tester.pumpWidget(const AarogenApp(config: null, session: null));
      await tester.pumpAndSettle();
      expect(find.text('App configuration is unavailable.'), findsOneWidget);
      expect(find.text('Sign in'), findsNothing);
    },
  );
}
