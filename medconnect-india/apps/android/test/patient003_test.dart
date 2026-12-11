import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/patient/booking_repository.dart';
import 'package:health/features/patient/patient_repository.dart';
import 'package:http/testing.dart';

import 'support.dart';

const lab = 'b321bad3-513c-4d82-a076-cc9acc810eba';
const site = 'dbd5742a-361e-4f2a-9fd3-44d21dbb7ebc';

void main() {
  test('renders only the existing active Health Card QR contract', () {
    final card = {
      'permanent_patient_id': '00123456789012',
      'card_status': 'ACTIVE',
      'qr_payload': {
        'v': 1,
        'type': 'MEDCONNECT_PATIENT_CARD',
        'pid': '00123456789012',
        'issuer': 'MedConnect India National Network',
        'unexpected_private_field': 'TEST ONLY',
      },
    };
    expect(jsonDecode(PatientCard.fromJson(card).qrText!), {
      'v': 1,
      'type': 'MEDCONNECT_PATIENT_CARD',
      'pid': '00123456789012',
      'issuer': 'MedConnect India National Network',
    });
    expect(
      PatientCard.fromJson({...card, 'card_status': 'REVOKED'}).qrText,
      isNull,
    );
    expect(
      PatientCard.fromJson({
        ...card,
        'qr_payload': {'pid': '98765432100000'},
      }).qrText,
      isNull,
    );
  });

  test(
    'rejects mobile booking and PHR sandbox origins outside local debug',
    () {
      expect(
        () => AppConfig.parse(
          environment: 'production',
          api: 'https://api.example.org',
          booking: 'https://api.example.org',
          debug: false,
        ),
        throwsFormatException,
      );
      expect(
        () => AppConfig.parse(
          environment: 'sandbox',
          api: 'http://127.0.0.1:8000',
          phr: 'https://unrelated.example.org',
          debug: true,
        ),
        throwsFormatException,
      );
    },
  );

  test(
    'booking preserves opaque quote total and the exact idempotent retry body',
    () async {
      final bodies = <String>[];
      final config = AppConfig.parse(
        environment: 'local',
        api: 'http://127.0.0.1:8000',
        booking: 'http://127.0.0.1:8200',
        debug: true,
      );
      final session = SessionController(
        AuthService(
          ApiClient(
            config,
            MockClient((request) async {
              if (request.url.path.endsWith('/auth/login')) {
                return response(tokens);
              }
              if (request.url.path.endsWith('/auth/me')) {
                return response(patientProfile);
              }
              expect(request.url.port, 8200);
              expect(
                request.headers['Authorization'],
                'Bearer access-fictional',
              );
              if (request.url.path.endsWith('/directory')) {
                expect(request.url.queryParameters['q'], 'TEST ONLY & lab');
                return response([]);
              }
              if (request.url.path.endsWith('/availability')) {
                expect(jsonDecode(request.body), {
                  'codes': ['CBC'],
                  'method': 'HOME',
                  'pin': '411001',
                  'day': '2026-12-13',
                });
                return response({'total': '125.50', 'slots': []});
              }
              bodies.add(request.body);
              return bodies.length == 1
                  ? response({}, 503)
                  : response({'reference': 'TEST-ONLY'});
            }),
          ),
        ),
        MemoryStore(),
      );
      addTearDown(session.dispose);
      await session.restore();
      await session.login('patient@example.com', 'TEST ONLY');
      final cancel = Completer<void>();
      addTearDown(cancel.complete);
      final repo = BookingRepository(PatientRepository(session));
      await repo.directory('TEST ONLY & lab', cancel.future);
      final branch = {'lab': lab, 'site': site};
      final selection = repo.selection(['CBC'], '411001');
      final quote = await repo.quote(
        branch,
        selection,
        '2026-12-13',
        cancel.future,
      );
      final id = bookingRequestId();
      final body = {
        ...selection,
        'request_id': id,
        'expected_total': quote['total'],
        'starts': '2026-12-13T10:00:00+05:30',
        'address': 'TEST ONLY Address',
      };
      await expectLater(
        repo.reserve(branch, body, cancel.future),
        throwsA(isA<ApiFailure>()),
      );
      final result = await repo.reserve(branch, body, cancel.future);
      expect(result['reference'], 'TEST-ONLY');
      expect(bodies[0], bodies[1]);
      expect((jsonDecode(bodies[1]) as Map)['expected_total'], '125.50');
    },
  );
}
