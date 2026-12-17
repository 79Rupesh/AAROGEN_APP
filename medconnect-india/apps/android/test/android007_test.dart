// TEST ONLY. Injected session and channel doubles do not establish device trust.
import 'dart:async';

import 'package:flutter/services.dart';
import 'package:health/app/integrity_policy.dart';
import 'package:health/app/configuration.dart';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';
import 'package:health/app/app_guard.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/patient/private_pdf.dart';
import 'package:health/features/lab/lab_repository.dart';
import 'package:health/features/lab/health_card_scanner.dart';
import 'package:health/core/api_client.dart';

import 'android006_test.dart' show Scenario, Protection;

class _SlowSession extends Scenario {
  final blocker = Completer<void>();
  bool hold = false;
  int checks = 0;

  @override
  Future<http.Response> serve(http.Request req) async {
    if (hold && req.url.path.endsWith('/auth/me')) {
      checks++;
      await blocker.future;
    }
    return super.serve(req);
  }
}

class _LockedOut extends Protection {
  @override
  Future<bool> confirm(bool hindi) async =>
      throw PlatformException(code: 'LOCKOUT');
}

void main() {
  testWidgets(
    'A pending foreground check hides even a retained protected route',
    (t) async {
      final s = _SlowSession();
      await s.init();
      s.hold = true;
      await t.pumpWidget(
        MaterialApp(
          home: AppGuard(
            session: s.session,
            protection: Protection()..value = 0,
            child: const Text('TEST ONLY route'),
          ),
        ),
      );
      await t.pumpAndSettle();
      expect(find.text('TEST ONLY route'), findsOneWidget);
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await t.pump();
      await t.pump();
      expect(find.text('TEST ONLY route'), findsNothing);
      expect(s.checks, 1);
      s.blocker.complete();
      await t.pumpAndSettle();
      expect(find.text('TEST ONLY route'), findsOneWidget);
      await t.pumpWidget(const SizedBox());
      s.session.dispose();
    },
  );

  testWidgets('An Android lockout error keeps the workspace private', (
    t,
  ) async {
    final s = Scenario();
    await s.init();
    await t.pumpWidget(
      MaterialApp(
        home: AppGuard(
          session: s.session,
          protection: _LockedOut(),
          child: const Text('TEST ONLY route'),
        ),
      ),
    );
    await t.pumpAndSettle();
    await t.tap(find.text('Unlock'));
    await t.pumpAndSettle();
    expect(find.text('TEST ONLY route'), findsNothing);
    expect(find.text('Unlock'), findsOneWidget);
    await t.pumpWidget(const SizedBox());
    s.session.dispose();
  });

  test(
    'Release signer binding fails closed for absent, altered or debug signals',
    () {
      const policy = SecurityIntegrityPolicy(
        environment: AppEnvironment.staging,
        isDebugBuild: false,
      );
      final signals = {'isDebuggable': false, 'signingCertSha256': 'a' * 64};
      expect(policy.acceptsSigner(signals, 'A' * 64), isTrue);
      expect(policy.acceptsSigner(signals, ''), isFalse);
      expect(policy.acceptsSigner(null, 'a' * 64), isFalse);
      expect(policy.acceptsSigner(signals, 'f' * 64), isFalse);
      expect(
        policy.acceptsSigner({...signals, 'isDebuggable': true}, 'a' * 64),
        isFalse,
      );
    },
  );
  test(
    'Badge requests share only in-flight work and cannot survive logout',
    () async {
      final s = Scenario();
      await s.init();
      final results = await Future.wait([s.api.unread(), s.api.unread()]);
      expect(results.first['unread'], 1);
      expect(s.pages, 1);
      s.read = true;
      expect((await s.api.unread())['unread'], 0);
      expect(s.pages, 2);
      await s.session.logout();
      expect(() => s.api.unread(), throwsA(isA<ApiFailure>()));
    },
  );

  testWidgets('Unlock after backend revocation cannot restore a session', (
    t,
  ) async {
    final s = Scenario();
    await s.init();
    s.expired = true;
    final p = Protection()..allow = true;
    await t.pumpWidget(
      MaterialApp(
        home: AppGuard(
          session: s.session,
          protection: p,
          child: ListenableBuilder(
            listenable: s.session,
            builder: (_, _) => Text(s.session.state.name),
          ),
        ),
      ),
    );
    await t.pumpAndSettle();
    await t.tap(find.text('Unlock'));
    await t.pumpAndSettle();
    expect(s.session.state, isNot(SessionState.ready));
    expect(find.text('ready'), findsNothing);
    await t.pumpWidget(const SizedBox());
  });

  testWidgets(
    'Private document replacement and background invalidate delayed rendering',
    (t) async {
      final a = Uint8List.fromList([1, 2, 3, 4, 5]),
          b = Uint8List.fromList([6, 7, 8, 9, 10]);
      const channel = MethodChannel('aarogen/private_pdf');
      final bridge =
          TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      final done = Completer<void>();
      bridge.setMockMethodCallHandler(channel, (call) async {
        await done.future;
        return {'image': Uint8List(1), 'count': 1};
      });
      addTearDown(() => bridge.setMockMethodCallHandler(channel, null));
      await t.pumpWidget(MaterialApp(home: Scaffold(body: PrivatePdf(a))));
      await t.pumpWidget(MaterialApp(home: Scaffold(body: PrivatePdf(b))));
      expect(a, everyElement(0));
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      done.complete();
      await t.pumpAndSettle();
      expect(b, everyElement(0));
      expect(find.byType(Image), findsNothing);
      expect(find.text('Reopen the report to verify access.'), findsOneWidget);
    },
  );

  test('Health Card and sample labels reject arbitrary content, extra fields and paths', () {
    const card =
        '{"v":1,"type":"AAROGEN_PATIENT_CARD","issuer":"MedConnect India National Network","pid":"12345678901234"}';
    for (var i = 0; i < 3; i++) {
      expect(scannedHealthId(card), '12345678901234');
    }
    for (final value in [
      '',
      'https://example.invalid',
      card.replaceFirst('1,', '2,'),
      card.replaceFirst('}', ',"extra":1}'),
    ]) {
      expect(() => scannedHealthId(value), throwsA(isA<ApiFailure>()));
    }
    expect(sampleLabel('SAMPLE-TEST_01'), 'SAMPLE-TEST_01');
    for (final value in ['', '../x', 'ab/c', card, 'x' * 129]) {
      expect(() => sampleLabel(value), throwsA(isA<ApiFailure>()));
    }
  });
}
