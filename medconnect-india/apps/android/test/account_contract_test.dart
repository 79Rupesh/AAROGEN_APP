import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_contracts.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'support.dart';

void main() {
  final invalidResponse = throwsA(
    isA<ApiFailure>().having(
      (error) => error.problem,
      'problem',
      ApiProblem.invalidResponse,
    ),
  );

  test(
    'OTP receipts and Health ID success require a valid server response',
    () {
      expect(
        OtpReceipt.fromJson({'success': true, 'resend_after_seconds': 60})
            .resendDelay,
        const Duration(minutes: 1),
      );
      expect(() => OtpReceipt.fromJson({'success': false}), invalidResponse);
      expect(
        () => HealthIdResult.fromJson({
          'found': true,
          'permanent_patient_id': '123',
        }),
        invalidResponse,
      );
      final pending = HealthIdResult.fromJson({
        'found': false,
        'challenge_type': 'BIRTH_YEAR',
      });
      expect(pending.found, false);
      expect(pending.challenge, 'BIRTH_YEAR');
    },
  );

  test('doctor workspace requires the backend doctor flag', () {
    expect(
      Profile.fromJson({
        ...patientProfile,
        'account_type': 'DOCTOR',
        'is_doctor': false,
      }).workspaces,
      isEmpty,
    );
    expect(
      Profile.fromJson({
        ...patientProfile,
        'account_type': 'DOCTOR',
        'is_doctor': true,
      }).workspaces.single.role,
      Role.doctor,
    );
    expect(
      Profile.fromJson({...patientProfile, 'is_phone_verified': true})
          .verifiedPhone,
      true,
    );
  });

  test('maps device-safe failures without revealing payloads', () async {
    final cases = {
      401: ApiProblem.unauthorized,
      403: ApiProblem.forbidden,
      404: ApiProblem.notFound,
      409: ApiProblem.conflict,
      422: ApiProblem.validation,
      429: ApiProblem.throttled,
      500: ApiProblem.unavailable,
    };
    for (final entry in cases.entries) {
      final client = MockClient(
        (_) async => http.Response('opaque internal details', entry.key),
      );
      try {
        await expectLater(
          ApiClient(sampleConfig, client).request('GET', '/health'),
          throwsA(
            isA<ApiFailure>()
                .having((failure) => failure.problem, 'problem', entry.value)
                .having(
                  (failure) => failure.toString().contains('opaque'),
                  'redacted',
                  false,
                ),
          ),
        );
      } finally {
        client.close();
      }
    }
    final throttled = ApiClient(
      sampleConfig,
      MockClient(
        (_) async => http.Response(
          'private provider data',
          429,
          headers: {
            'x-aarogen-error-code': 'OTP_COOLDOWN',
            'retry-after': '19',
          },
        ),
      ),
    );
    addTearDown(throttled.close);
    await expectLater(
      throttled.request('POST', '/patients/otp/request'),
      throwsA(
        isA<ApiFailure>()
            .having(
              (error) => error.problem,
              'problem',
              ApiProblem.verificationCooldown,
            )
            .having(
              (error) => error.retryAfter,
              'cooldown',
              const Duration(seconds: 19),
            ),
      ),
    );
  });

  test(
    'duplicate failed sign-in submissions generate a single credential request',
    () async {
      final gate = Completer<http.Response>();
      var requests = 0;
      final session = sessionFor((_) {
        requests++;
        return gate.future;
      });
      addTearDown(session.dispose);
      await session.restore();
      final first = session.login(
        'synthetic@example.com',
        'Synthetic-only password',
      );
      final duplicate = session.login(
        'synthetic@example.com',
        'Synthetic-only password',
      );
      gate.complete(response({}, 401));
      await Future.wait([first, duplicate]);
      expect(requests, 1);
      expect(session.problem, ApiProblem.unauthorized);
    },
  );
}
