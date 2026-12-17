import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/app/strings.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_contracts.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/lab/health_card_scanner.dart';
import 'package:health/features/lab/lab_workspace.dart';
import 'package:health/features/lab/lab_repository.dart';
import 'package:health/features/patient/clinical_records.dart';
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';

import 'support.dart';

const lab = 'aaaaaaaa-1111-4444-aaaa-aaaaaaaaaaaa';
const site = 'bbbbbbbb-1111-4444-bbbb-bbbbbbbbbbbb';
const id = 'cccccccc-1111-4444-cccc-cccccccccccc';

class StaffFixture {
  StaffFixture(this.code);
  final String code;
  bool revoked = false, verified = true;
  Duration validity = const Duration(minutes: 10);
  String account = 'first@example.invalid';
  int mutations = 0;
  Completer<void>? pending;
  JsonMap? body;
  JsonMap get grant => {
    'site': site,
    'branch': 'TEST ONLY branch',
    'status': 'ACTIVE',
    'membership': code,
    'assigned': true,
    'owner': code == 'LAB_ADMIN',
    'branch_admin': code == 'LAB_ADMIN',
    'site_verified': true,
  };
  String stage = 'CONFIRMED';
  JsonMap get booking => {
    'id': id,
    'reference': 'TEST ONLY booking',
    'status': stage,
    'method': 'BRANCH',
    'items': [
      {'name': 'TEST ONLY item', 'price': 12},
    ],
    'total': 12,
    'order_id': stage == 'CONFIRMED' ? null : id,
  };
  late final session = SessionController(
    AuthService(
      ApiClient(
        AppConfig.parse(
          environment: 'emulator',
          api: 'http://127.0.0.1:8000',
          booking: 'http://127.0.0.1:8001',
          debug: true,
        ),
        MockClient((request) async {
          final path = request.url.path;
          if (path.endsWith('/login')) return response(tokens);
          if (path.endsWith('/logout')) return response({});
          if (path.endsWith('/auth/me')) {
            return response({
              ...patientProfile,
              'email': account,
              'account_type': 'STAFF',
              'memberships': [
                {
                  'is_active': true,
                  'role': code,
                  'laboratory_id': lab,
                  'laboratory_name': 'TEST ONLY lab',
                },
              ],
            });
          }
          if (path.endsWith('/mfa/status')) {
            return response({
              'verified': verified,
              'enabled': true,
              'expires_at': DateTime.now().add(validity).toIso8601String(),
            });
          }
          if (path.endsWith('/workspaces')) {
            return response(revoked ? [] : [grant]);
          }
          if (path.endsWith('/operations')) {
            return response({
              'staff': [
                {
                  'id': id,
                  'approved_role': 'TECHNICIAN',
                  'full_name': 'TEST ONLY staff',
                  'current': true,
                  'status': 'ACTIVE',
                },
              ],
              'invoices': [
                for (final amount in [0, 1])
                  {
                    'id': amount == 0 ? id : lab,
                    'status': 'UNPAID',
                    'paid_amount': amount,
                    'total_amount': 12,
                    'revision': 2,
                  },
              ],
            });
          }
          if (path.endsWith('/booking-statistics')) {
            return response({'status': 'UNPUBLISHED'});
          }
          if (path.endsWith('/schedule')) {
            return response({
              'opens': '09:00',
              'closes': '10:00',
              'timezone': 'UTC',
            });
          }
          if (path.endsWith('/queue')) return response([booking]);
          if (path.endsWith('/workflow')) {
            return response({
              'order_id': booking['order_id'],
              'invoice_id': id,
              'payment_status': 'UNPAID',
              'due': 12,
              'samples': [],
              'reports': [],
            });
          }
          if (path.endsWith('/visits')) {
            return response([
              {
                'booking': id,
                'phase': 'ASSIGNED',
                'reference': 'TEST ONLY home',
              },
              {
                'booking': lab,
                'phase': 'COLLECTED',
                'reference': 'TEST ONLY handoff',
              },
            ]);
          }
          if (path.endsWith('/corrections')) {
            return response([
              {'order_number': 'TEST ONLY order', 'family': id, 'version': 1},
            ]);
          }
          if (path.endsWith('/corrections/$id') && request.method == 'GET') {
            return response({
              'role': 'AUTHOR',
              'family': id,
              'source': lab,
              'stage': 'ISSUED',
              'source_version': 1,
              'history': [],
              'digest': 'a' * 64,
            });
          }
          if (path.endsWith('/bench')) {
            return response([
              {
                'barcode': 'BAR-TEST',
                'sample_status': 'COLLECTED',
                'parameter_name': 'TEST ONLY test',
                'order_id': id,
              },
              {
                'barcode': 'BAR-OTHER',
                'sample_status': 'RECEIVED_LAB',
                'parameter_name': 'TEST ONLY other',
                'result_status': 'RAW_MACHINE_UNVERIFIED',
                'order_id': lab,
                'observed': 'TEST ONLY',
              },
            ]);
          }
          if (path.endsWith('/policies')) {
            return response([
              {
                'spec': {
                  'sop': 'TEST ONLY SOP',
                  'version': 'V1',
                  'warning': 'HOLD',
                  'levels': ['TEST ONLY'],
                },
                'stage': 'ACTIVE',
              },
            ]);
          }
          if (path.endsWith('/review-tasks')) {
            return response([
              {'id': id, 'status': 'ACCEPTED', 'purpose': 'VERIFY'},
            ]);
          }
          if (path.endsWith('/catalog') || path.endsWith('/assigned-cases')) {
            return response([]);
          }
          if (request.method == 'POST') {
            mutations++;
            body = object(jsonDecode(request.body));
            await pending?.future;
            if (path.endsWith('/check-in')) stage = 'CHECKED_IN';
            return response({'status': stage});
          }
          return response({}, 403);
        }),
      ),
    ),
    MemoryStore(),
  );
  Future<void> show(WidgetTester t) async {
    t.view.physicalSize = const Size(760, 1880);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.resetPhysicalSize);
    addTearDown(t.view.resetDevicePixelRatio);
    await session.restore();
    await session.login('TEST ONLY', 'TEST ONLY');
    addTearDown(session.dispose);
    await t.pumpWidget(
      MaterialApp(home: LabWorkspace(session, changeLanguage: (_) {})),
    );
    await t.pumpAndSettle();
  }
}

Future<void> tap(WidgetTester t, String label) async {
  final item = find.text(label);
  await t.ensureVisible(item);
  await t.tap(item);
  await t.pumpAndSettle();
}

void main() {
  test('TEST ONLY grants fail closed and require explicit branch admin', () {
    final f = StaffFixture('LAB_ADMIN');
    const owner = (role: Role.labAdmin, labId: lab, labName: 'TEST ONLY');
    expect(Role.staff('UNKNOWN'), isNull);
    expect(
      authorizedSites(owner, [
        {...f.grant, 'branch_admin': false},
      ]).single.role,
      Role.labAdmin,
    );
    expect(
      authorizedSites(owner, [
        {...f.grant, 'assigned': false, 'owner': false},
      ]),
      isEmpty,
    );
    expect(
      authorizedSites(owner, [
        {...f.grant, 'membership': 'TECHNICIAN'},
      ]),
      isEmpty,
    );
    expect(const Words(Locale('hi'))('Assigned samples'), 'आवंटित नमूने');
  });
  test('strict identity and sample scans, no private data in QR contract', () {
    final card = {
      'v': 1,
      'type': 'MEDCONNECT_PATIENT_CARD',
      'issuer': 'MedConnect India National Network',
      'pid': '12345678901234',
    };
    expect(healthId(scannedHealthId(jsonEncode(card))), card['pid']);
    for (final raw in [
      '123',
      '',
      jsonEncode({...card, 'token': 'TEST ONLY'}),
      jsonEncode({...card, 'type': 'OTHER'}),
    ]) {
      expect(() => scannedHealthId(raw), throwsA(isA<ApiFailure>()));
    }
    expect(() => healthId('1234567890123X'), throwsA(isA<ApiFailure>()));
    expect(() => sampleLabel('../unknown'), throwsA(isA<ApiFailure>()));
  });
  testWidgets('MFA expiry removes the open booking and its identity fields', (
    t,
  ) async {
    final f = StaffFixture('RECEPTIONIST')
      ..validity = const Duration(seconds: 12);
    await f.show(t);
    await tap(t, 'TEST ONLY branch');
    await tap(t, 'TEST ONLY booking · CONFIRMED');
    await tap(t, 'Check in and create order');
    await t.enterText(
      find.byKey(const ValueKey('Patient Health ID')),
      '12345678901234',
    );
    f.verified = false;
    await t.pump(const Duration(seconds: 15));
    await t.pumpAndSettle();
    expect(find.text('Verify laboratory session'), findsOneWidget);
    expect(find.text('12345678901234'), findsNothing);
    expect(f.mutations, 0);
    await t.pumpWidget(const SizedBox());
  });
  testWidgets('a new account scope retires the old staff repository', (
    t,
  ) async {
    final f = StaffFixture('TECHNICIAN');
    await f.show(t);
    final repo = LabRepository(f.session);
    expect(repo.allowed, isTrue);
    await t.pumpWidget(const SizedBox());
    await f.session.revalidate();
    // Foreground validation keeps the same login. A second login must not
    // revive the first repository, even with an identical role and branch.
    expect(f.session.profile!.email, 'first@example.invalid');
    await f.session.logout();
    expect(repo.allowed, isFalse);
    f.account = 'second@example.invalid';
    await f.session.login(f.account, 'TEST ONLY');
    expect(f.session.state, SessionState.ready);
    expect(f.session.profile!.email, f.account);
    expect(repo.allowed, isFalse);
    await expectLater(repo.sites(), throwsA(isA<ApiFailure>()));
    final next = LabRepository(f.session);
    expect((await next.sites()).single.id, site);
    next.dispose();
    repo.dispose();
  });
  test('unsigned or mismatched prescription cannot be rendered', () async {
    await expectLater(
      verifiedPrescription(
        {'id': id, 'status': 'DRAFT'},
        {'prescription_id': id, 'status': 'DRAFT'},
      ),
      throwsA(isA<ApiFailure>()),
    );
  });
  testWidgets('fresh second factor required before even listing branches', (
    t,
  ) async {
    final f = StaffFixture('TECHNICIAN')..verified = false;
    await f.show(t);
    expect(find.text('Verify laboratory session'), findsOneWidget);
    expect(find.text('TEST ONLY branch'), findsNothing);
    await t.pumpWidget(const SizedBox());
  });
  for (final (code, heading, labels) in [
    (
      'LAB_ADMIN',
      'Branch overview',
      ['Staff assignments', 'Apply for a branch'],
    ),
    ('BRANCH_ADMIN', 'Branch overview', ['Branch invoices']),
    ('RECEPTIONIST', 'Booking desk', ['Search bookings', 'Scan Health ID']),
    (
      'PHLEBOTOMIST',
      'Assigned home visits',
      ['Confirm collection', 'Confirm handoff'],
    ),
    (
      'TECHNICIAN',
      'Assigned samples',
      [
        'Receive sample',
        'Analyzer result',
        'Submit technical review',
        'Quality control',
      ],
    ),
    ('PATHOLOGIST', 'Assigned reviews', ['Quality control']),
  ]) {
    testWidgets('TEST ONLY $code branch scope, actions and revocation', (
      t,
    ) async {
      final f = StaffFixture(code == 'BRANCH_ADMIN' ? 'LAB_ADMIN' : code);
      await f.show(t);
      final item = find.text('TEST ONLY branch');
      await t.tap(code == 'BRANCH_ADMIN' ? item.last : item.first);
      await t.pumpAndSettle();
      expect(find.text(heading), findsOneWidget);
      for (final label in labels) {
        expect(find.text(label), findsOneWidget);
      }
      expect(find.text('Sign and release'), findsNothing);
      if (code == 'LAB_ADMIN' || code == 'BRANCH_ADMIN') {
        expect(find.textContaining('UNPAID'), findsNWidgets(2));
        expect(
          find.text('Void unpaid invoice'),
          code == 'BRANCH_ADMIN' ? findsOneWidget : findsNothing,
        );
      }
      if (code == 'TECHNICIAN' || code == 'PATHOLOGIST') {
        expect(
          find.textContaining('Warning disposition · HOLD'),
          findsOneWidget,
        );
        expect(
          find.textContaining('Control levels · TEST ONLY'),
          findsOneWidget,
        );
      }
      if (code == 'PATHOLOGIST') {
        final api = LabRepository(f.session);
        final site = (await api.sites()).single;
        expect(
          () => api.change(site, '/cases/$id/release', {}),
          throwsA(isA<ApiFailure>()),
        );
        api.dispose();
      }
      if (code == 'RECEPTIONIST') {
        await tap(t, 'TEST ONLY booking · CONFIRMED');
        await tap(t, 'Check in and create order');
        await t.enterText(
          find.byKey(const ValueKey('Patient Health ID')),
          '12345678901234',
        );
        await tap(t, 'Review');
        f.pending = Completer<void>();
        final submit = find.text('Confirm and submit');
        await t.tap(submit);
        await t.tap(submit);
        await t.pump();
        expect(f.mutations, 1);
        expect(f.body, {'health_id': '12345678901234'});
        f.pending!.complete();
        await t.pumpAndSettle();
        expect(find.text('Record cash payment'), findsOneWidget);
      }
      f.revoked = true;
      await t.pump(const Duration(seconds: 21));
      await t.pumpAndSettle();
      expect(find.text(heading), findsNothing);
      expect(find.text('No active assignment'), findsOneWidget);
      await t.pumpWidget(const SizedBox());
    });
  }
}
