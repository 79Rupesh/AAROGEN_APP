import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/app.dart';

import 'support.dart';

void main() {
  testWidgets(
    'patient consent waits for explicit confirmation and reloads the server state',
    (tester) async {
      const grant = 'de6a7d05-c703-4f2a-9831-507c0526aaa9';
      var status = 'PENDING';
      final actions = <String>[];
      final now = DateTime.now().toUtc();
      final session = sessionFor((request) async {
        final path = request.url.path;
        if (path.endsWith('/auth/login')) return response(tokens);
        if (path.endsWith('/auth/me')) return response(patientProfile);
        if (path.endsWith('/patients/card')) {
          return response({
            'permanent_patient_id': '00123456789012',
            'card_status': 'ACTIVE',
          });
        }
        if (path.endsWith('/consent/me')) {
          return response([
            {
              'id': grant,
              'status': status,
              'scope': 'FULL_HISTORY',
              'requesting_doctor_name': 'TEST ONLY Doctor',
              'requesting_doctor_verified': true,
              'purpose': 'TEST ONLY follow-up',
              'created_at': now.toIso8601String(),
              'expires_at': now.add(const Duration(hours: 1)).toIso8601String(),
            },
          ]);
        }
        if (request.method == 'POST' &&
            path.endsWith('/consent/$grant/approve')) {
          expect(jsonDecode(request.body), {'clinical_access': false});
          actions.add('approve');
          status = 'ACTIVE';
          return response({'status': status});
        }
        if (request.method == 'POST' &&
            path.endsWith('/consent/$grant/revoke')) {
          actions.add('revoke');
          status = 'REVOKED';
          return response({'status': status});
        }
        return response([]);
      });
      addTearDown(session.dispose);
      await tester.pumpWidget(
        AarogenApp(config: sampleConfig, session: session),
      );
      await tester.pumpAndSettle();
      await session.login('patient@example.com', 'TEST ONLY');
      await tester.pumpAndSettle();

      await tester.tap(find.text('Consent Management'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('TEST ONLY Doctor'));
      await tester.pumpAndSettle();
      expect(find.text('TEST ONLY follow-up'), findsOneWidget);
      await tester.tap(find.text('Approve'));
      await tester.pumpAndSettle();
      expect(actions, isEmpty);
      await tester.tap(find.text('Confirm'));
      await tester.pumpAndSettle();
      expect(actions, ['approve']);

      await tester.tap(find.text('TEST ONLY Doctor'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Revoke'));
      await tester.pumpAndSettle();
      expect(actions, ['approve']);
      await tester.tap(find.text('Confirm'));
      await tester.pumpAndSettle();
      expect(actions, ['approve', 'revoke']);
      expect(find.textContaining('REVOKED'), findsOneWidget);
    },
  );
}
