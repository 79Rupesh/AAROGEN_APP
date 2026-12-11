import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/patient/booking_repository.dart';
import 'package:health/features/patient/patient_repository.dart';
import 'package:health/features/patient/patient_vault.dart';
import 'package:health/features/patient/private_pdf.dart';
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';

import '../test/support.dart';

Future<JsonMap> _readFixture() async {
  const port = String.fromEnvironment('AAROGEN_ANDROID003_FIXTURE_PORT');
  if (int.tryParse(port) == null) {
    throw StateError('A disposable LAB-002 device fixture is required');
  }
  final file = File(
    '/data/data/com.aarogen.health/cache/aarogen-lab002-$port.json',
  );
  final deadline = DateTime.now().add(const Duration(seconds: 90));
  while (DateTime.now().isBefore(deadline)) {
    if (await file.exists()) {
      return object(jsonDecode(await file.readAsString()));
    }
    await Future<void>.delayed(const Duration(milliseconds: 250));
  }
  throw StateError('LAB-002 device fixture was not delivered');
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  const enabled = bool.fromEnvironment('AAROGEN_ANDROID003_LIVE');

  testWidgets(
    'live LAB-002 history, browser backup and secure Android PDF rendering',
    (tester) async {
      final config = AppConfig.fromBuild();
      expect(config.apiBase.host, '127.0.0.1');
      expect(config.bookingBase, config.apiBase);
      final api = ApiClient(
        config,
        http.Client(),
        timeout: const Duration(seconds: 35),
      );
      final session = SessionController(AuthService(api), MemoryStore());
      final repository = PatientRepository(session);
      final vault = PatientVault(repository);
      final cancel = Completer<void>();
      addTearDown(() {
        cancel.complete();
        vault.dispose();
        session.dispose();
        api.close();
      });
      late JsonMap report;
      final pdf = await tester.runAsync<Uint8List>(() async {
        final fixture = await _readFixture();
        String value(String fieldName) => field<String>(fixture, fieldName);
        await session.restore();
        await session.login(
          value('AAROGEN_TEST_PATIENT'),
          value('AAROGEN_TEST_PASSWORD'),
        );
        expect(
          session.state,
          SessionState.ready,
          reason: session.problem?.name,
        );
        final card = await repository.card(cancel.future);
        expect(card.healthId.length, 14);
        expect(card.qrText, contains('"type":"MEDCONNECT_PATIENT_CARD"'));
        final booking = BookingRepository(repository);
        final sites = await booking.directory(
          value('AAROGEN_TEST_DIRECTORY'),
          cancel.future,
        );
        expect(sites.any((site) => site['verified'] == true), isTrue);
        final site = sites.singleWhere(
          (row) => row['site'] == value('AAROGEN_TEST_SITE'),
        );
        final day = value('AAROGEN_TEST_DAY');
        final catalog = await booking.catalog(site, day, cancel.future);
        expect(
          catalog.any((row) => row['code'] == 'CBC' && row['home'] == true),
          isTrue,
        );
        final choice = booking.selection(['CBC'], '411001');
        final quote = await booking.quote(site, choice, day, cancel.future);
        final slots = rows(
          quote['slots'],
          (row) => field<String>(row, 'starts'),
        );
        expect(slots.length, greaterThan(1));
        final reservation = {
          ...choice,
          'request_id': bookingRequestId(),
          'starts': slots.first,
          'expected_total': quote['total'],
          'address': 'TEST ONLY emulator collection address',
        };
        final appointment = await booking.reserve(
          site,
          reservation,
          cancel.future,
        );
        final repeated = await booking.reserve(
          site,
          reservation,
          cancel.future,
        );
        expect(appointment['id'], repeated['id']);
        expect(appointment['status'], 'CONFIRMED');
        await booking.change(
          appointment,
          'TEST ONLY new slot',
          cancel.future,
          slot: slots[1],
        );
        final cancelled = await booking.change(
          appointment,
          'TEST ONLY cancellation',
          cancel.future,
        );
        expect(cancelled['status'], 'CANCELLED');
        final history = await booking.bookings(cancel.future);
        expect(
          history.any(
            (row) => row['reference'] == value('AAROGEN_TEST_BOOKING'),
          ),
          isTrue,
        );
        final notices = await booking.notifications(cancel.future);
        expect(notices.any((row) => row['kind'] == 'SAMPLE_COLLECTED'), isTrue);
        final reports = await repository.reportHistory(cancel.future);
        report = reports.singleWhere(
          (row) => row['report_id'] == value('AAROGEN_TEST_REPORT'),
        );
        expect(report['content_sha256'], value('AAROGEN_TEST_DIGEST'));
        final backup = value('AAROGEN_TEST_ENCRYPTED_BACKUP');
        await expectLater(
          vault.unlock(
            'TEST ONLY incorrect backup passphrase',
            cancel.future,
            backup: backup,
          ),
          throwsA(anything),
        );
        expect(vault.unlocked, isFalse);
        await vault.unlock(
          'TEST ONLY patient backup',
          cancel.future,
          backup: backup,
        );
        return vault.openReport(report, cancel.future);
      });
      expect(pdf, isNotNull);
      await tester.pumpWidget(
        MaterialApp(home: Scaffold(body: PrivatePdf(pdf!))),
      );
      await tester.pumpAndSettle();
      expect(find.byType(Image), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
      expect(pdf.every((byte) => byte == 0), isTrue);
      await tester.runAsync(() async {
        vault.lock();
        await expectLater(
          vault.openReport(report, cancel.future),
          throwsA(isA<ApiFailure>()),
        );
        await session.logout();
        await expectLater(
          () => repository.card(cancel.future),
          throwsA(isA<ApiFailure>()),
        );
      });
    },
    skip: !enabled,
  );
}
