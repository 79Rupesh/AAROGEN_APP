import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/doctor/doctor_repository.dart';
import 'package:health/features/doctor/doctor_vault.dart';
import 'package:health/features/doctor/doctor_workspace.dart';
import 'package:health/features/patient/booking_repository.dart';
import 'package:health/features/patient/private_pdf.dart';
import 'package:health/features/patient/report_crypto.dart';
import 'package:health/features/patient/report_version.dart';
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';

import '../test/support.dart';
import 'lab002_fixture.dart';
import 'lab005_live.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  const enabled = bool.fromEnvironment('AAROGEN_ANDROID004_LIVE');
  testWidgets(
    'TEST ONLY live doctor session, patient approval, consultation, orders, browser vault, signed PDF and revocation',
    (tester) async {
      final config = AppConfig.fromBuild();
      expect(config.apiBase.host, '127.0.0.1');
      expect(config.bookingBase, config.apiBase);
      final api = ApiClient(
        config,
        MeasureClient(),
        timeout: const Duration(seconds: 40),
      );
      final doctor = SessionController(AuthService(api), MemoryStore());
      final patient = SessionController(AuthService(api), MemoryStore());
      final denied = isA<ApiFailure>().having(
        (e) => e.problem,
        'access',
        ApiProblem.forbidden,
      );
      late DoctorRepository repo;
      late DoctorVault vault;
      late JsonMap grant, report, fixture;
      String v(String key) => field<String>(fixture, key);
      addTearDown(() {
        patient.dispose();
        doctor.dispose();
        api.close();
      });
      await tester.runAsync(() async {
        fixture = await readLabFixture();
        debugPrint('TEST ONLY Android doctor fixture delivered');
      });
      if (const bool.fromEnvironment('AAROGEN_ANDROID005_LIVE')) {
        await laboratoryAcceptance(tester, api, fixture);
      }
      await tester.runAsync(() async {
        await doctor.restore();
        await doctor.login(v('doctor'), v('password'));
        expect(doctor.state, SessionState.ready);
        debugPrint('TEST ONLY Doctor sign in complete');
        repo = DoctorRepository(doctor);
        await expectLater(repo.profile(), throwsA(denied));
        await patient.restore();
        await patient.login(v('patient'), v('password'));
        await expectLater(patient.get('/doctors/patients'), throwsA(denied));
      });
      debugPrint('TEST ONLY unauthorized roles checked');
      await repo.post('/auth/mfa/verify', {'code': v('code')});
      expect((await repo.profile())['is_doctor_verified'], isTrue);
      debugPrint('TEST ONLY Android MFA verified');
      Future<void> visible(String label) async {
        for (int i = 0; i < 120; i++) {
          await tester
              .pump(const Duration(milliseconds: 250))
              .timeout(const Duration(seconds: 10));
          if (find.text(label).evaluate().isNotEmpty) return;
        }
        fail('Expected doctor workspace control missing: $label');
      }

      final doctorProbe = ScreenProbe();
      await tester
          .pumpWidget(
            MaterialApp(home: DoctorWorkspace(doctor, changeLanguage: (_) {})),
          )
          .timeout(const Duration(seconds: 30));
      debugPrint('TEST ONLY Android doctor widget mounted');
      await visible('Verified doctor');
      doctorProbe.record('doctor');
      debugPrint('TEST ONLY Android doctor dashboard verified');
      await tester.tap(find.text('Patients'));
      await visible('Authorized patients');
      if (const bool.fromEnvironment('AAROGEN_ANDROID005_LIVE')) {
        // The dashboard already contains an "Authorized patients" count.
        // Wait for the authorized patient list to finish its own request.
        final authorized = (await repo.patients()).singleWhere(
          (p) => p['consent_id'] == v('consent'),
        );
        expect(authorized['permanent_patient_id'], v('health'));
        final row = find.text(field<String>(authorized, 'full_name'));
        await waitForView(tester, row);
        expect(row, findsOneWidget);
        await tester.ensureVisible(row);
        await tester.tap(row);
        await waitForView(tester, find.text('Consultations'));
        await tester.ensureVisible(find.text('Consultations'));
        await tester.tap(find.text('Consultations'));
        await waitForView(tester, find.text('Consultations & drafts'));
        debugPrint(
          'TEST ONLY doctor selected authorized patient and opened consultation form',
        );
      }
      await tester.pumpWidget(const SizedBox());
      if (const bool.fromEnvironment('AAROGEN_ANDROID005_LIVE')) {
        final selected = (await repo.patients()).singleWhere(
          (r) => r['consent_id'] == v('consent'),
        );
        await clinicalAcceptance(tester, repo, patient, selected);
        await patientReportAcceptance(tester, patient, fixture);
      }
      debugPrint('TEST ONLY Patient list visible');
      final pdf = await tester.runAsync<Uint8List>(() async {
        final profile = await repo.profile();
        grant = (await repo.patients()).singleWhere(
          (p) => p['consent_id'] == v('consent'),
        );
        expect(clinicalGrant(grant), isTrue);
        final request = await repo.consent(
          v('health'),
          v('lab'),
          'FULL_HISTORY',
          'TEST ONLY scoped access',
          1,
        );
        final cid = request['id'];
        expect(request['status'], 'PENDING');
        final path = '/doctors/clinical-entries';
        await expectLater(
          doctor.get(path, query: {'consent_id': '$cid'}),
          throwsA(denied),
        );
        await patient.request(
          'POST',
          '/consent/$cid/approve',
          json: {'clinical_access': false},
        );
        final readOnly = (await repo.patients()).singleWhere(
          (p) => p['consent_id'] == cid,
        );
        expect(clinicalGrant(readOnly), isFalse);
        final detail = {
          'kind': 'Consultation',
          'complaint': 'TEST ONLY synthetic input',
          'findings': 'TEST ONLY synthetic text',
        };
        await expectLater(
          repo.submit(readOnly, bookingRequestId(), detail),
          throwsA(denied),
        );
        await patient.request('POST', '/consent/$cid/revoke', json: {});
        await expectLater(repo.confirm(readOnly), throwsA(denied));
        debugPrint('TEST ONLY Android consent decisions verified');
        final requestId = bookingRequestId();
        final created = await repo.submit(grant, requestId, detail);
        expect(
          (await repo.submit(grant, requestId, detail))['id'],
          created['id'],
        );
        final saved = (await repo.entries(
          grant,
          0,
        )).singleWhere((e) => e['id'] == created['id']);
        expect(saved['doctor'], profile['full_name']);
        expect(saved['details'], detail);
        final own = rows(
          await patient.get('/patients/me/medical-history'),
          (e) => e,
        );
        expect(own.any((e) => e['id'] == created['id']), isTrue);
        final site = (await repo.sites(grant))
            .singleWhere((s) => s['site'] == v('site'));
        final tests = await repo.catalog(grant, site, day: v('day'));
        expect(tests.any((t) => t['code'] == 'CBC'), isTrue);
        debugPrint('TEST ONLY Android consultation and catalog verified');
        final orderId = bookingRequestId();
        Future<JsonMap> order() =>
            repo.order(grant, site, orderId, ['CBC'], 'TEST ONLY native order');
        final placed = await order();
        expect((await order())['id'], placed['id']);
        expect(
          (await repo.orders(
            grant,
            site,
          )).where((r) => r['id'] == placed['id']).length,
          1,
        );
        expect(
          (await repo.orders(grant, null)).any((r) => r['id'] == placed['id']),
          isTrue,
        );
        report = (await repo.reports(grant))
            .singleWhere((r) => r['report_id'] == v('report'));
        expect(report['content_sha256'], v('digest'));
        vault = DoctorVault(repo, field<String>(profile, 'user_id'));
        debugPrint('TEST ONLY Android order and release metadata verified');
        const pass = 'TEST ONLY doctor backup';
        await expectLater(
          vault.unlock('TEST ONLY incorrect', backup: v('backup')),
          throwsA(anything),
        );
        expect(vault.unlocked, isFalse);
        await vault.unlock(pass, backup: v('backup'));
        final exported = await vault.export();
        vault.lock();
        await vault.unlock(pass, backup: exported);
        final bundle = object(
          await doctor.get(
            '/doctors/reports/${v("report")}/capsule',
            query: {'consent_id': v('consent')},
          ),
        );
        final key = object(profile['encryption_key']);
        final seed = await PatientKeyEnvelope.parse(exported)
            .unlock(pass, field<String>(key, 'public_key_b64'));
        try {
          final capsule = object(bundle['re_encrypted_key_capsule']);
          final original = await openVerifiedReport(
            report,
            bundle,
            seed,
            doctor: (
              owner: vault.owner,
              patient: field<String>(grant, 'global_patient_id'),
              consent: v('consent'),
              key: key,
            ),
          );
          original.fillRange(0, original.length, 0);
          debugPrint(
            'TEST ONLY Android signed recipient and original digest verified',
          );
          for (final change in <JsonMap>[
            {
              're_encrypted_key_capsule': {
                ...capsule,
                'doctor_key_id': bookingRequestId(),
              },
            },
            {'signature_ed25519': '00' * 64},
            {'ciphertext': 'AAAA'},
            {'signer_key_status': 'REVOKED'},
            {'report_version': -1},
            {'order_id': bookingRequestId()},
          ]) {
            await expectLater(
              openVerifiedReport(
                report,
                {...bundle, ...change},
                seed,
                doctor: (
                  owner: vault.owner,
                  patient: field<String>(grant, 'global_patient_id'),
                  consent: v('consent'),
                  key: key,
                ),
              ),
              throwsA(isA<ApiFailure>()),
            );
          }
        } finally {
          seed.fillRange(0, seed.length, 0);
        }
        debugPrint('TEST ONLY Android vault and tamper denials verified');
        return vault.open(grant, report);
      });
      expect(pdf, isNotNull);
      await tester.pumpWidget(
        MaterialApp(home: Scaffold(body: PrivatePdf(pdf!))),
      );
      await tester.pumpAndSettle(
        const Duration(milliseconds: 100),
        EnginePhase.sendSemanticsUpdate,
        const Duration(seconds: 90),
      );
      expect(find.byType(Image), findsOneWidget);
      await tester.pumpWidget(const SizedBox());
      expect(pdf.every((b) => b == 0), isTrue);
      debugPrint('TEST ONLY Android PDF rendered and cleared');
      if (const bool.fromEnvironment('AAROGEN_CLINICAL005_LIVE')) {
        await tester.runAsync(() async {
          await requestAmendment(api, fixture, report);
          for (var retry = 0; retry < 70; retry++) {
            await Future<void>.delayed(const Duration(seconds: 2));
            final family = (await repo.reports(grant))
                .where((e) => e['order_id'] == report['order_id']);
            if (family.length < 2) continue;
            final active = family.singleWhere(
              (e) => e['lifecycle'] == 'CURRENT',
            );
            final prior = family.singleWhere(
              (e) => e['lifecycle'] == 'SUPERSEDED',
            );
            expect(versionLabel(prior), 'Superseded. See the latest report.');
            expect(prior['content_sha256'], v('digest'));
            expect(active['version'], 2);
            expect(versionLabel(active), 'Corrected report · Current');
            expect(object(active['issuance'])['source'], prior['report_id']);
            report = active;
            return;
          }
          fail('TEST ONLY workstation did not issue V2');
        });
        await patientReportAcceptance(tester, patient, {
          ...fixture,
          'report': report['report_id'],
          'corrected': true,
          'digest': report['content_sha256'],
        });
        final amended = await tester.runAsync<Uint8List>(() async {
          await expectLater(
            vault.open(grant, {
              ...report,
              'issuance': {
                ...object(report['issuance']),
                'source': report['report_id'],
              },
            }),
            throwsA(isA<ApiFailure>()),
          );
          return vault.open(grant, report);
        });
        await tester.pumpWidget(
          MaterialApp(home: Scaffold(body: PrivatePdf(amended!))),
        );
        await waitForView(tester, find.byType(Image));
        await tester.pumpWidget(const SizedBox());
        expect(amended.every((b) => b == 0), isTrue);
        debugPrint(
          'TEST ONLY Android superseded history, patient and doctor V2, wrong source denial and clearing passed',
        );
      }
      await tester.runAsync(() async {
        await patient.request(
          'POST',
          '/consent/${v("consent")}/revoke',
          json: {},
        );
        await expectLater(vault.open(grant, report), throwsA(denied));
        await expectLater(
          repo.submit(grant, bookingRequestId(), {
            'kind': 'Consultation',
            'complaint': 'TEST ONLY',
            'findings': 'TEST ONLY',
          }),
          throwsA(denied),
        );
        expect(await repo.patients(), isEmpty);
        vault.lock();
        await doctor.logout();
        debugPrint('TEST ONLY PERF total requests=${MeasureClient.calls}');
        await patient.logout();
        expect(repo.allowed, isFalse);
        debugPrint('TEST ONLY report revocation and both logouts passed');
        repo.dispose();
      });
      scenarioComplete = true;
    },
    skip: !enabled,
  );
}
