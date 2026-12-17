import 'dart:async';
// TEST ONLY. A fresh migrated PostgreSQL database, never production services.
import 'dart:convert';
import 'dart:io' show ProcessInfo;

import 'package:flutter_test/flutter_test.dart';
import 'package:health/core/api_client.dart';
import 'package:health/app/configuration.dart';
import 'package:health/app/integrity_policy.dart';
import 'package:health/app/pinned_http_client.dart';
import 'package:health/features/auth/auth_contracts.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/doctor/doctor_repository.dart';
import 'package:health/features/doctor/doctor_vault.dart';
import 'package:health/features/lab/health_card_scanner.dart';
import 'package:health/features/lab/lab_repository.dart';
import 'package:health/features/lab/lab_workspace.dart';
import 'package:health/features/mobile/mobile_repository.dart';
import 'package:health/features/mobile/notice_center.dart';
import 'package:health/app/app_guard.dart';
import 'package:health/features/patient/booking_repository.dart';
import 'package:health/features/patient/clinical_records.dart';
import 'package:health/features/patient/patient_repository.dart';
import 'package:health/features/patient/private_pdf.dart';
import 'package:health/features/patient/patient_vault.dart';

import 'dart:typed_data';

import 'package:material_ui/material_ui.dart';
import 'package:http/http.dart' as http;
import 'package:health/app/strings.dart';
import 'package:health/features/patient/patient_dashboard.dart';

import '../test/support.dart';

const measuring = bool.fromEnvironment('AAROGEN_ANDROID007_LIVE');

class MeasureClient extends http.BaseClient {
  final http.Client _inner = _client();
  static http.Client _client() {
    final config = AppConfig.fromBuild();
    const root = String.fromEnvironment('BIFIX_ROOT');
    if (config.apiBase.scheme == 'http' && root.isEmpty) return http.Client();
    if (config.apiBase.toString() != 'https://127.0.0.1:18443' ||
        config.bookingBase != config.apiBase ||
        config.environment != AppEnvironment.sandbox ||
        root.isEmpty) {
      throw StateError('Expected isolated approved HTTPS fixture');
    }
    final policy = SecurityIntegrityPolicy.fromBuild(config);
    if (!policy.hasConfiguredPins) throw StateError('Missing test pins');
    return createPinnedHttpClient(policy, trustedRootPem: base64Decode(root));
  }

  static int calls = 0;
  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) {
    calls++;
    return _inner.send(request);
  }

  @override
  void close() => _inner.close();
}

class ScreenProbe {
  final Stopwatch watch = Stopwatch()..start();
  final int first = MeasureClient.calls;
  void record(String name) {
    debugPrint(
      'TEST ONLY PERF $name ms=${watch.elapsedMilliseconds} requests=${MeasureClient.calls - first}',
    );
  }
}

Future<void> otherStaffScreens(
  WidgetTester t,
  List<SessionController> sessions,
) async {
  for (final (i, role, heading) in [
    (1, Role.phlebotomist, 'Assigned home visits'),
    (2, Role.labAdmin, 'Branch overview'),
    (2, Role.branchAdmin, 'Branch overview'),
    (3, Role.technician, 'Assigned samples'),
    (4, Role.pathologist, 'Assigned reviews'),
  ]) {
    final probe = ScreenProbe();
    await t.pumpWidget(
      MaterialApp(home: LabWorkspace(sessions[i], changeLanguage: (_) {})),
    );
    final label = const Words(Locale('en')).role(role);
    final target = find.textContaining('$label ·');
    await waitForView(t, target);
    await t.ensureVisible(target.first);
    await t.tap(target.first);
    await waitForView(t, find.text(heading));
    probe.record(role.name);
    await t.pumpWidget(const SizedBox());
  }
}

Future<void> requestAmendment(
  ApiClient client,
  JsonMap f,
  JsonMap report,
) async {
  final a = object(object(f['staff'])['5']);
  final session = SessionController(AuthService(client), MemoryStore());
  try {
    await session.restore();
    await session.login(
      field<String>(a, 'email'),
      field<String>(f, 'password'),
    );
    if (session.workspace == null) {
      session.select(
        session.profile!.workspaces.singleWhere((x) => x.labId == f['lab']),
      );
    }
    final api = LabRepository(session);
    await api.factor(
      action: 'verify',
      data: {'code': field<String>(f, 'nextCode')},
    );
    final site = (await api.sites()).singleWhere(
      (s) => s.role == Role.technician && s.id == f['site'],
    );
    final queue = await api.list(site, '/corrections');
    final task = queue.singleWhere((o) => o['source'] == report['report_id']);
    final path = '/corrections/${task["family"]}';
    final details = object(await api.get(site, path));
    expect(details['role'], 'AUTHOR');
    expect(details['digest'], report['content_sha256']);
    final result = object(
      await api.change(site, path, {
        'action': 'REQUEST',
        'category': 'CLINICAL',
        'reason': 'TEST ONLY Android request',
        'source': details['source'],
        'source_version': details['source_version'],
        'digest': details['digest'],
        'request_id': bookingRequestId(),
      }),
    );
    expect(result['stage'], 'REQUESTED');
    debugPrint(
      'TEST ONLY Android correction request accepted after rendering both V1 PDFs',
    );
    await session.logout();
  } finally {
    session.dispose();
  }
}

Future<void> patientReportAcceptance(
  WidgetTester t,
  SessionController patient,
  JsonMap fixture,
) async {
  final repo = PatientRepository(patient);
  final vault = PatientVault(repo);
  final stop = Completer<void>();
  try {
    String? noticeOrder, noticeRoute;
    if (const bool.fromEnvironment('AAROGEN_ANDROID006_LIVE')) {
      final api = MobileRepository(patient, Role.patient);
      final corrected = fixture['corrected'] == true;
      if (measuring && !corrected) {
        final probe = ScreenProbe();
        await t.pumpWidget(MaterialApp(home: PatientDashboard(patient)));
        await waitForView(t, find.text('View health card'));
        probe.record('patient');
        await t.tap(find.text('Book tests'));
        await t.pump(const Duration(milliseconds: 600));
        await t.tap(find.text('Medical records'));
        await waitForView(t, find.text('Doctor records'));
        await t.pump(const Duration(milliseconds: 600));
        await t.pumpWidget(const SizedBox());
      }
      final kind = corrected ? 'REPORT_CORRECTED' : 'REPORT_RELEASED';
      final watch = Stopwatch()..start();
      await t.runAsync(() async {
        final rowsBefore = rows(
          (await api.page(category: 'booking'))['items'],
          (r) => r,
        );
        final bookingId = field<String>(
          rowsBefore.firstWhere((r) => r['kind'] == 'BOOKING_CONFIRMED'),
          'id',
        );
        await api.mark([bookingId], true);
        final after = rows(
          (await api.page(category: 'booking'))['items'],
          (r) => r,
        );
        expect(after.singleWhere((r) => r['id'] == bookingId)['read'], isTrue);
        expect(
          await mobileChannel.invokeMethod<String>('permission'),
          isIn(['settings', 'denied', 'granted']),
        );
        expect(
          await mobileChannel.invokeMethod<bool>('biometric'),
          isA<bool>(),
        );
        const device = AndroidProtection();
        expect(await device.available(), isA<bool>());
      });
      api.dispose();
      debugPrint(
        'TEST ONLY booking inbox GET POST GET read-back and native permission + security probe passed in ${watch.elapsedMilliseconds}ms',
      );
      final inbox = ScreenProbe();
      await t.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: Center(
              child: InboxButton(patient, Role.patient, (dest) {
                noticeRoute = dest.route;
                noticeOrder = dest.order;
              }),
            ),
          ),
        ),
      );
      await t.pump();
      watch.reset();
      await t.tap(find.byType(InboxButton));
      await waitForView(t, find.textContaining('Unread ·'));
      inbox.record('inbox');
      debugPrint(
        'TEST ONLY authorized first inbox page rendered in ${watch.elapsedMilliseconds}ms',
      );
      await t.pump(const Duration(milliseconds: 400));
      await t.tap(find.text('Documents'));
      await t.pump(const Duration(milliseconds: 250));
      await waitForView(t, find.textContaining('Unread ·'));
      await t.runAsync(() async {
        final check = MobileRepository(patient, Role.patient);
        final documents = rows(
          (await check.page(category: 'documents'))['items'],
          (r) => r,
        );
        check.dispose();
        expect(
          documents.any((item) => item['kind'] == kind),
          isTrue,
          reason: 'TEST ONLY missing expected report event in authorized server page',
        );
      });
      debugPrint(
        'TEST ONLY $kind event persisted and documents filter applied',
      );
      final notice = find.text(labels[kind]!);
      await waitForView(t, notice);
      await t.pump(const Duration(milliseconds: 500));
      await t.ensureVisible(notice.first);
      await t.pump(const Duration(milliseconds: 300));
      debugPrint(
        'TEST ONLY $kind center rendered in ${watch.elapsedMilliseconds}ms including test pumps',
      );
      await t.tap(notice.first);
      for (var i = 0; i < 160 && noticeOrder == null; i++) {
        await t.pump(const Duration(milliseconds: 250));
      }
      expect(noticeRoute, 'reports');
      expect(noticeOrder, isNotNull);
      await t.pumpWidget(const SizedBox());
    }
    late ScreenProbe document;
    late JsonMap selected;
    final bytes = await t.runAsync<Uint8List>(() async {
      final booking = field<String>(fixture, 'releasedBooking');
      final history = rows(
        await patient.get('/lab-booking/me', booking: true),
        (r) => r,
      );
      expect(
        history.any((b) => b['id'] == booking && b['order_id'] != null),
        isTrue,
      );
      final path =
          '/lab-booking/labs/${fixture["lab"]}/branches/${fixture["site"]}/bookings/$booking/workflow';
      final flow = object(await patient.get(path, booking: true));
      expect(rows(flow['samples'], (r) => r), isNotEmpty);
      final timeline = ScreenProbe();
      final reports = await repo.reportHistory(stop.future);
      timeline.record('reportList');
      final report = reports.singleWhere(
        (r) => r['report_id'] == fixture['report'],
      );
      expect(report['content_sha256'] == fixture['digest'], isTrue);
      if (noticeOrder != null) {
        expect(report['order_id'] == noticeOrder, isTrue);
      }
      await vault.unlock(
        'TEST ONLY patient backup',
        stop.future,
        backup: field<String>(fixture, 'patientBackup'),
      );
      selected = report;
      document = ScreenProbe();
      return vault.openReport(report, stop.future);
    });
    await t.pumpWidget(MaterialApp(home: Scaffold(body: PrivatePdf(bytes!))));
    await waitForView(t, find.byType(Image));
    document.record('verifiedPDF');
    await t.pumpWidget(const SizedBox());
    expect(bytes.every((b) => b == 0), isTrue);
    if (measuring && fixture['corrected'] != true) {
      // TEST ONLY. Re-authorize every read and discard the document after each close.
      for (var cycle = 1; cycle <= 3; cycle++) {
        final probe = ScreenProbe();
        final fresh = await t.runAsync<Uint8List>(
          () => vault.openReport(selected, stop.future),
        );
        await t.pumpWidget(
          MaterialApp(home: Scaffold(body: PrivatePdf(fresh!))),
        );
        await waitForView(t, find.byType(Image));
        probe.record('reopen$cycle');
        final opened = ProcessInfo.currentRss;
        await t.pumpWidget(const SizedBox());
        await t.pump(const Duration(milliseconds: 300));
        expect(fresh.every((b) => b == 0), isTrue);
        expect(find.byType(Image), findsNothing);
        debugPrint(
          'TEST ONLY viewer cycle=$cycle open_rss=$opened '
          'closed_rss=${ProcessInfo.currentRss}',
        );
      }
    }
    debugPrint(
      'TEST ONLY same released booking, patient sample history, verified PDF and clearing passed',
    );
  } finally {
    stop.complete();
    vault.dispose();
  }
}

Future<void> waitForView(WidgetTester t, Finder target) async {
  for (var i = 0; i < 160; i++) {
    await t.pump(const Duration(milliseconds: 250));
    if (target.evaluate().isNotEmpty) return;
  }
  fail('TEST ONLY screen did not reach the required state for $target');
}

Future<void> laboratoryAcceptance(
  WidgetTester t,
  ApiClient client,
  JsonMap f,
) async {
  final staff = object(f['staff']);
  String v(String name) => field<String>(f, name);
  final sessions = <SessionController>[];
  Future<LabRepository> login(String index) async {
    final a = object(staff[index]);
    final session = SessionController(AuthService(client), MemoryStore());
    sessions.add(session);
    await session.restore();
    await session.login(field<String>(a, 'email'), v('password'));
    if (session.workspace == null) {
      session.select(
        session.profile!.workspaces.singleWhere((x) => x.labId == v('lab')),
      );
    }
    final api = LabRepository(session);
    await expectLater(api.sites(), throwsA(isA<ApiFailure>()));
    await api.factor(
      action: 'verify',
      data: {'code': field<String>(a, 'code')},
    );
    return api;
  }

  Future<StaffSite> site(LabRepository api, Role role) async =>
      (await api.sites()).singleWhere(
        (s) => s.id == v('site') && s.role == role,
      );
  late LabRepository desk;
  try {
    await t.runAsync(() async {
      desk = await login('3');
      final s = await site(desk, Role.receptionist);
      final qr = jsonEncode({
        'issuer': 'MedConnect India National Network',
        'type': 'MEDCONNECT_PATIENT_CARD',
        'v': 1,
        'pid': v('health'),
      });
      final identity = await desk.resolve(s, scannedHealthId(qr));
      expect(identity['healthId'] == v('health'), isTrue);
      expect(
        (await desk.list(s, '/queue')).any((r) => r['id'] == v('desk')),
        isTrue,
      );
      await expectLater(
        desk.session.get(
          '${desk.root}/branches/${v("otherSite")}/queue',
          booking: true,
        ),
        throwsA(isA<ApiFailure>()),
      );
    });
    debugPrint(
      'TEST ONLY live staff login, step-up, wrong branch and Health ID passed',
    );
    final deskProbe = ScreenProbe();
    await t.pumpWidget(
      MaterialApp(home: LabWorkspace(desk.session, changeLanguage: (_) {})),
    );
    await waitForView(t, find.text('Choose an authorized branch'));
    await waitForView(t, find.textContaining('Site '));
    await t.tap(find.textContaining('Site ').first);
    await waitForView(t, find.text('Booking desk'));
    deskProbe.record('receptionist');
    await t.pumpWidget(const SizedBox());
    debugPrint('TEST ONLY live branch selection and booking desk rendered');
    await t.runAsync(() async {
      final s = await site(desk, Role.receptionist);
      final path = '/bookings/${v("desk")}';
      Future<JsonMap> checkin() async => object(
        await desk.change(s, '$path/check-in', {'health_id': v('health')}),
      );
      final order = resourceId(await checkin(), 'order_id');
      expect((await checkin())['order_id'], order);
      await desk.change(s, '$path/invoice', {});
      final flow = object(await desk.get(s, '$path/workflow'));
      expect(flow['order_id'], order);
      expect(flow['invoice_id'], isNotNull);
      final sample = rows(flow['samples'], (x) => x).single;
      final barcode = sampleLabel(field<String>(sample, 'barcode'));
      await desk.change(s, '$path/collect/$barcode', {});
      final cash = {
        'request_id': bookingRequestId(),
        'amount': flow['due'],
        'mode': 'CASH',
      };
      await desk.change(s, '$path/payment', cash);
      expect(
        object(await desk.get(s, '$path/workflow'))['payment_status'],
        'PAID',
      );
      debugPrint(
        'TEST ONLY native check-in, replay, order, invoice and recorded cash passed',
      );

      final collector = await login('4');
      final fieldSite = await site(collector, Role.phlebotomist);
      final home = '/visits/${v("visit")}';
      expect(
        (await collector.list(
          fieldSite,
          '/visits',
        )).any((x) => x['booking'] == v('visit')),
        isTrue,
      );
      final address = '/bookings/${v("visit")}/collection-address';
      expect(
        object(await collector.get(fieldSite, address))['address'] ==
            'TEST ONLY assigned visit',
        isTrue,
      );
      await expectLater(
        collector.get(fieldSite, '$path/collection-address'),
        throwsA(isA<ApiFailure>()),
      );
      final picked = object(
        await collector.change(fieldSite, '$home/collect', {
          'health_id': v('health'),
        }),
      );
      expect(picked['phase'], 'COLLECTED');
      await collector.change(fieldSite, '$home/handoff', {});
      await expectLater(
        collector.get(fieldSite, address),
        throwsA(isA<ApiFailure>()),
      );
      debugPrint(
        'TEST ONLY native assigned visit, collection, handoff and address denial passed',
      );

      final owner = await login('2');
      final branch = await site(owner, Role.labAdmin);
      final admin = await site(owner, Role.branchAdmin);
      expect(
        rows(object(await owner.get(branch, '/operations'))['staff'], (v) => v),
        isNotEmpty,
      );
      expect(
        await owner.list(branch, '/catalog', query: {'day': v('day')}),
        isNotEmpty,
      );
      expect(
        object(await owner.get(branch, '/booking-statistics'))['status'],
        isNotNull,
      );
      await expectLater(
        owner.get(branch, '/cases/$order'),
        throwsA(isA<ApiFailure>()),
      );
      await owner.confirm(v('password'));
      final assignment = object(
        await owner.change(admin, '/handoffs', {
          'order': order,
          'receiving_site': v('site'),
          'worker': object(staff['5'])['id'],
          'purpose': 'PROCESS',
          'expires': DateTime.now()
              .toUtc()
              .add(const Duration(minutes: 30))
              .toIso8601String(),
        }),
      );
      await owner.change(
        admin,
        '/handoffs/${resourceId(assignment, "id")}/accept',
        {},
      );
      debugPrint(
        'TEST ONLY native owner, explicit branch admin, D7 and dispatch passed',
      );

      final tech = await login('5');
      final lab = await site(tech, Role.technician);
      final task = (await tech.list(
        lab,
        '/bench',
      )).singleWhere((r) => r['barcode'] == barcode);
      expect(task['order_id'], order);
      final base = '/bench/$barcode';
      await tech.change(lab, '$base/receive', {});
      await expectLater(
        tech.change(lab, '$base/receive', {}),
        throwsA(isA<ApiFailure>()),
      );
      expect(
        (await tech.policies(lab)).any((p) => p['stage'] == 'ACTIVE'),
        isTrue,
      );
      final lot = (await tech.lots(lab)).single;
      final qc = await tech.recordControl(lab, resourceId(lot, 'id'), 10);
      expect(qc['status'], 'IN_CONTROL');
      await tech.change(lab, '$base/result', {
        'barcode': barcode,
        'parameter_code': task['parameter_code'],
        'parameter_name': task['parameter_name'],
        'unit': task['unit'],
        'raw_value': '11',
        'numeric_value': 11,
        'analyzer_serial': lot['serial'],
      });
      await tech.change(lab, '$base/review', {
        'result_ids': [task['result_id']],
      });
      final saved = (await tech.list(
        lab,
        '/bench',
      )).singleWhere((r) => r['barcode'] == barcode);
      expect(saved['result_status'] != 'RAW_MACHINE_UNVERIFIED', isTrue);
      await expectLater(
        tech.get(lab, '/cases/$order'),
        throwsA(isA<ApiFailure>()),
      );
      debugPrint(
        'TEST ONLY native receipt, duplicate denial, bound QC and technical review passed',
      );
      final pathologist = await login('7');
      final review = await site(pathologist, Role.pathologist);
      expect(await pathologist.list(review, '/review-tasks'), isNotEmpty);
      expect(await pathologist.list(review, '/assigned-cases'), isEmpty);
      await expectLater(
        pathologist.get(review, '/cases/$order'),
        throwsA(isA<ApiFailure>()),
      );
      debugPrint(
        'TEST ONLY pathologist task visibility and unattested session denial passed',
      );
    });
    if (measuring) {
      await otherStaffScreens(t, sessions);
    }
    await t.runAsync(() async {
      for (final session in sessions) {
        await session.logout();
      }
    });
  } finally {
    for (final session in sessions) {
      session.dispose();
    }
  }
}

Future<void> clinicalAcceptance(
  WidgetTester t,
  DoctorRepository doctor,
  SessionController patient,
  JsonMap grant,
) async {
  final record = PatientRepository(patient);
  final cancel = Completer<void>();
  await t.runAsync(() async {
    final consent = resourceId(grant, 'consent_id');
    final payload = {
      'chief_complaint': 'TEST ONLY record',
      'clinical_findings': 'TEST ONLY synthetic',
    };
    final draft = await doctor.createConsultationDraft(
      grant,
      bookingRequestId(),
      payload,
    );
    final id = resourceId(draft, 'id');
    await doctor.updateConsultationDraft(id, 1, payload);
    final reopened = (await doctor.consultations(consentId: consent))
        .singleWhere((r) => r['id'] == id);
    expect(reopened['version'], 2);
    await doctor.finalizeConsultation(id, 2);
    debugPrint('TEST ONLY draft save, reopen and finalize passed');
    final doctorId = resourceId(await doctor.profile(), 'user_id');
    final key = DoctorVault(doctor, doctorId);
    try {
      final rx = await doctor.createPrescriptionDraft(
        grant,
        bookingRequestId(),
        {
          'medicines': [
            {
              for (final name in [
                'name',
                'dosage',
                'frequency',
                'route',
                'duration',
              ])
                name: 'TEST ONLY',
            },
          ],
        },
        consultationId: id,
      );
      final rxId = resourceId(rx, 'id');
      final prep = await doctor.preparePrescriptionIssue(rxId);
      final message = prescriptionPayload(
        rx,
        field<String>(prep, 'pdf_sha256'),
      );
      expect(prep['canonical_signing_payload'] == message, isTrue);
      final sig = await key.signPrescriptionPayload(message);
      debugPrint('TEST ONLY signing proof created');
      await doctor.issuePrescription(
        rxId,
        signingKeyId: sig.signingKeyId,
        signatureEd25519: sig.signatureB64,
      );
      final issued = (await record.prescriptions(cancel.future))
          .singleWhere((r) => r['id'] == rxId);
      debugPrint('TEST ONLY patient can read issued prescription');
      final bytes = await verifiedPrescription(
        issued,
        await doctor.prescriptionPdf(rxId),
      );
      bytes.fillRange(0, bytes.length, 0);
      final doc = await record.prescriptionPdf(rxId, cancel.future);
      await expectLater(
        verifiedPrescription(issued, {...doc, 'pdf_sha256': '0' * 64}),
        throwsA(isA<ApiFailure>()),
      );
    } finally {
      key.lock();
    }
    final start = DateTime.now().toUtc().add(const Duration(days: 4));
    await doctor.createAvailability(
      start,
      start.add(const Duration(minutes: 20)),
    );
    final slot = (await record.doctorAvailability(
      doctorId,
      cancel.future,
    )).first;
    await record.bookDoctorAppointment(
      resourceId(slot, 'id'),
      'TEST ONLY',
      bookingRequestId(),
      cancel.future,
    );
    expect(await doctor.appointments(), isNotEmpty);
    debugPrint(
      'TEST ONLY native consultation save, reopen, finalize, signing proof, prescription, verification and appointment passed',
    );
  });
  await t.pumpWidget(
    MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(child: ClinicalRecords(record)),
      ),
    ),
  );
  await waitForView(t, find.textContaining(' · SIGNED'));
  await t.tap(find.textContaining(' · SIGNED').first);
  await waitForView(t, find.byType(PrivatePdf));
  await waitForView(t, find.byType(Image));
  await t.tap(find.text('Close report'));
  await t.pumpWidget(const SizedBox());
  cancel.complete();
  debugPrint('TEST ONLY native patient prescription PDF displayed and closed');
}
