import 'dart:async';
import 'dart:convert';

import 'package:flutter/services.dart';

import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:health/features/doctor/doctor_vault.dart';
import 'package:health/features/patient/report_crypto.dart';
import 'package:health/core/api_client.dart';
import 'package:health/app/strings.dart';
import 'package:health/app/theme.dart';
import 'package:health/features/patient/private_pdf.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/doctor/doctor_repository.dart';
import 'package:health/features/doctor/doctor_workspace.dart';
import 'package:health/features/patient/booking_repository.dart';
import 'package:material_ui/material_ui.dart';

import 'support.dart';

const owner = 'dddddddd-1111-4444-aaaa-aaaaaaaaaaaa';
const lab = 'aaaaaaaa-1111-4444-bbbb-bbbbbbbbbbbb';
const consent = 'cccccccc-4444-4444-8888-cccccccccccc';
const patient = 'bbbbbbbb-0000-4444-bbbb-111111111111';

class Fixture {
  bool approved = true, verified = true, factor = true;
  int posts = 0;
  List<JsonMap> reports = [];
  String? requestedConsent;
  JsonMap? key;
  JsonMap? sent;
  Completer<void>? pending;
  String get expires =>
      DateTime.now().toUtc().add(const Duration(minutes: 8)).toIso8601String();
  JsonMap get grant => {
    'consent_id': consent,
    'laboratory_id': lab,
    'global_patient_id': patient,
    'expires_at': expires,
    'clinical_access': true,
    'scope': 'FULL_HISTORY',
    'full_name': 'TEST ONLY Patient',
    'permanent_patient_id': '12345678901234',
    'disclosing_lab_name': 'TEST ONLY Lab',
  };
  late final SessionController session = sessionFor((request) async {
    final path = request.url.path.replaceFirst('/api/v1', '');
    final profile = {
      ...patientProfile,
      'account_type': 'DOCTOR',
      'is_doctor': true,
      'is_doctor_verified': verified,
      'user_id': owner,
      'encryption_key': key,
      'full_name': 'TEST ONLY Clinician',
      'counts': {
        'authorized_patients': 1,
        'pending_requests': 0,
        'shared_reports': 0,
      },
    };
    if (request.method == 'POST' && path.startsWith('/doctors/')) {
      posts++;
      sent = object(jsonDecode(request.body));
      await pending?.future;
      return response({
        'id': bookingRequestId(),
        'status': 'PENDING',
        'order_number': 'TEST ONLY reference',
      }, 201);
    }
    if (path == '/doctors/reports') {
      requestedConsent = request.url.queryParameters['consent_id'];
      return response(reports);
    }
    return switch (path) {
      '/auth/login' => response(tokens),
      '/auth/me' || '/doctors/me' => response(profile),
      '/auth/mfa/status' => response({
        'enabled': true,
        'verified': factor,
        'expires_at': expires,
      }),
      '/doctors/patients' => response(approved ? [grant] : []),
      '/doctors/clinical-entries' => response([
        {
          'consent_id': consent,
          'id': 'TEST ONLY',
          'created_at': expires,
          'doctor': 'TEST ONLY Clinician',
          'details': {'kind': 'Consultation', 'findings': 'TEST ONLY text'},
        },
      ]),
      '/doctors/consents/$consent/catalog' => response([
        {'test_code': 'SYN', 'name': 'TEST ONLY assay'},
      ]),
      '/doctors/notifications' ||
      '/doctors/consent-requests' ||
      '/doctors/consents/$consent/orders' => response([]),
      _ => response({}, 403),
    };
  });
  Future<void> login() async {
    await session.restore();
    await session.login('TEST ONLY fixture', 'TEST ONLY password');
    addTearDown(session.dispose);
  }

  Future<void> show(WidgetTester tester) async {
    await login();
    tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('aarogen/integrity'),
      (call) async => {'isDebuggable': true},
    );
    await tester.pumpWidget(
      MaterialApp(home: DoctorWorkspace(session, changeLanguage: (_) {})),
    );
    await tester.pumpAndSettle();
  }
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  for (final size in [
    const Size(274, 439),
    const Size(640, 274),
    const Size(900, 1050),
  ]) {
    testWidgets('private PDF navigation fits the available viewport $size', (
      tester,
    ) async {
      tester.view.physicalSize = size;
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      // This only checks layout. Actual native rendering is covered on Android.
      final image = await rootBundle.load(Brand.logo);
      tester.binding.defaultBinaryMessenger.setMockMethodCallHandler(
        const MethodChannel('aarogen/private_pdf'),
        (_) async => {
          'image': image.buffer.asUint8List(
            image.offsetInBytes,
            image.lengthInBytes,
          ),
          'count': 2,
        },
      );
      final bytes = Uint8List.fromList([1, 2, 3]);
      await tester.pumpWidget(
        MaterialApp(home: Scaffold(body: PrivatePdf(bytes))),
      );
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.byTooltip('Next').hitTestable(), findsOneWidget);
      await tester.tap(find.byTooltip('Next'));
      await tester.pumpAndSettle();
      expect(find.text('2 / 2'), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
      expect(bytes.every((byte) => byte == 0), isTrue);
    });
  }
  test('TEST ONLY backup import requires matching owner, active registered key and intact envelope', () async {
    FlutterSecureStorage.setMockInitialValues({});
    final fixture = Fixture();
    await fixture.login();
    final repo = DoctorRepository(fixture.session);
    final vault = DoctorVault(repo, owner);
    const phrase = 'TEST ONLY vault test';
    final envelope = await PatientKeyEnvelope.create(phrase);
    final saved = envelope.serialize();
    fixture.key = {
      'public_key_b64': base64Encode(List<int>.filled(32, 1)),
      'status': 'ACTIVE',
    };
    await expectLater(
      () => vault.unlock(phrase, backup: saved),
      throwsFormatException,
    );
    fixture.key = {'public_key_b64': envelope.publicKey, 'status': 'ACTIVE'};
    final other = DoctorVault(repo, patient);
    await expectLater(
      other.unlock(phrase, backup: saved),
      throwsA(isA<ApiFailure>()),
    );
    await expectLater(vault.unlock(phrase, backup: '{}'), throwsA(anything));
    expect(vault.unlocked, isFalse);
    await vault.unlock(phrase, backup: saved);
    expect(vault.unlocked, isTrue);
    expect(await vault.export(), saved);
    vault.lock();
    expect(vault.unlocked, isFalse);
    repo.dispose();
  }, timeout: const Timeout(Duration(minutes: 2)));
  testWidgets('small screen verifier and Hindi consent labels', (tester) async {
    expect(
      const Words(Locale('hi'))('Request consent'),
      isNot('Request consent'),
    );
    tester.view.physicalSize = const Size(320, 640);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final f = Fixture()..factor = false;
    await f.show(tester);
    expect(find.text('Authenticator or recovery code'), findsOneWidget);
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
  });

  test('Health ID, explicit scope, order identity and duration are checked locally', () async {
    final f = Fixture();
    await f.login();
    final repo = DoctorRepository(f.session);
    for (final invalid in [
      '',
      '123',
      '1234567890123a',
      '123456789012345',
      '1234567890123 ',
    ]) {
      expect(validHealthId(invalid), isFalse);
      expect(
        () => repo.consent(invalid, lab, 'FULL_HISTORY', 'TEST ONLY', 1),
        throwsA(isA<ApiFailure>()),
      );
    }
    expect(
      () => repo.consent('12345678901234', lab, 'SINGLE_ORDER', 'TEST ONLY', 2),
      throwsA(isA<ApiFailure>()),
    );
    expect(f.posts, 0);
    await repo.consent(
      '12345678901234',
      lab,
      'SINGLE_ORDER',
      'TEST ONLY',
      2,
      order: patient,
    );
    expect(f.sent?['scope'], 'SINGLE_ORDER');
    expect(f.sent?['order_id'], patient);
    expect(f.sent?['duration_hours'], 2);
  });
  test(
    'grant expiry, revoked consent and account change close access',
    () async {
      final f = Fixture();
      await f.login();
      final repo = DoctorRepository(f.session);
      expect(
        currentGrant({...f.grant, 'expires_at': '2000-01-01T00:00:00Z'}),
        isFalse,
      );
      expect(clinicalGrant({...f.grant, 'scope': 'SINGLE_ORDER'}), isFalse);
      f.approved = false;
      await expectLater(repo.confirm(f.grant), throwsA(isA<ApiFailure>()));
      await f.session.logout();
      expect(repo.allowed, isFalse);
      await expectLater(repo.patients(), throwsA(isA<ApiFailure>()));
    },
  );
  testWidgets('timeline filters signed reports and closes on revocation', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(900, 1350);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final f = Fixture();
    final report = {
      'report_id': bookingRequestId(),
      'report_number': 'TEST ONLY released',
      'laboratory_name': 'TEST ONLY Lab',
      'tenant_id': lab,
      'consent_id': consent,
      'status': 'FINAL',
      'signed_at': '2025-12-05T12:00:00Z',
    };
    f.reports = [
      report,
      report,
      for (final wrong in [
        {'consent_id': bookingRequestId()},
        {'tenant_id': bookingRequestId()},
        {'status': 'DRAFT'},
      ])
        {
          ...report,
          ...wrong,
          'report_id': bookingRequestId(),
          'report_number': 'TEST ONLY withheld',
        },
    ];
    await f.show(tester);
    await tester.tap(find.text('Patients'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('TEST ONLY Patient'));
    await tester.pumpAndSettle();
    expect(f.requestedConsent, consent);
    expect(find.text('Consultation'), findsOneWidget);
    expect(find.textContaining('TEST ONLY released'), findsOneWidget);
    expect(find.textContaining('TEST ONLY withheld'), findsNothing);
    final date = find.byKey(const ValueKey('Date (YYYY-MM-DD)'));
    await tester.enterText(date, '2025-12');
    await tester.pumpAndSettle();
    expect(find.text('Consultation'), findsNothing);
    expect(find.textContaining('TEST ONLY released'), findsOneWidget);
    f.approved = false;
    await tester.pump(const Duration(seconds: 16));
    await tester.pumpAndSettle();
    expect(find.textContaining('TEST ONLY released'), findsNothing);
    expect(find.text('TEST ONLY Patient'), findsNothing);
    expect(find.text('Medical timeline'), findsNothing);
    expect(find.text('Verified doctor'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
  });
  for (final verified in [false, true]) {
    testWidgets('guarded workspace verified=$verified without a valid factor', (
      tester,
    ) async {
      final f = Fixture()
        ..verified = verified
        ..factor = false;
      await f.show(tester);
      expect(
        find.text(
          verified
              ? 'Verify doctor session'
              : 'Professional verification pending',
        ),
        findsOneWidget,
      );
      expect(find.text('Patients'), findsNothing);
      await tester.pumpWidget(const SizedBox());
    });
  }
  for (final isOrder in [false, true]) {
    testWidgets('review and duplicate protection order=$isOrder', (
      tester,
    ) async {
      final f = Fixture();
      await f.show(tester);
      Future<void> tap(String text) async {
        final label = find.text(text);
        await tester.ensureVisible(label);
        await tester.tap(label);
        await tester.pumpAndSettle();
      }

      expect(find.text('Verified doctor'), findsOneWidget);
      expect(find.text('TEST ONLY Patient'), findsNothing);
      await tap('Patients');
      await tap('TEST ONLY Patient');
      expect(find.text('Medical timeline'), findsOneWidget);
      await tap(isOrder ? 'Laboratory orders' : 'New clinical entry');
      if (isOrder) {
        await tap('TEST ONLY assay · SYN');
        await tester.enterText(
          find.byKey(const ValueKey('Clinical indication')),
          'TEST ONLY text',
        );
        await tap('Review order');
      } else {
        await tester.enterText(
          find.byKey(const ValueKey('0-complaint')),
          'TEST ONLY input',
        );
        await tester.enterText(
          find.byKey(const ValueKey('0-findings')),
          'TEST ONLY text',
        );
        await tap('Review');
        expect(
          find.text('TEST ONLY Clinician · Unsigned clinical entry'),
          findsOneWidget,
        );
      }
      expect(f.posts, 0);
      f.pending = Completer<void>();
      final button = find.text(isOrder ? 'Confirm order' : 'Confirm and save');
      await tester.ensureVisible(button);
      await tester.tap(button);
      await tester.tap(button);
      await tester.pump();
      expect(f.posts, 1);
      f.pending!.complete();
      await tester.pumpAndSettle();
      expect(f.sent?['consent_id'], consent);
      expect(f.sent?['request_id'], isNotNull);
      if (isOrder) expect(f.sent?['test_codes'], ['SYN']);
      await tester.pumpWidget(const SizedBox());
    });
  }
}
