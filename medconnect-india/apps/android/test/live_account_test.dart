import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_contracts.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:http/http.dart' as http;

Future<String> readTestCode(Directory mailbox, String name) async {
  final file = File('${mailbox.path}/$name');
  for (var attempt = 0; attempt < 120; attempt++) {
    if (await file.exists()) {
      final value = (await file.readAsString()).trim();
      if (value.isNotEmpty) return value;
    }
    await Future<void>.delayed(const Duration(milliseconds: 250));
  }
  throw StateError(
    'The isolated delivery mailbox did not receive the expected test message.',
  );
}

void main() {
  const outbox = String.fromEnvironment('AAROGEN_TEST_OUTBOX');
  test(
    'isolated registration, SMS Health ID recovery and email reset',
    () async {
      final config = AppConfig.fromBuild();
      expect(config.apiBase.host, '127.0.0.1');
      final client = http.Client();
      addTearDown(client.close);
      final service = AuthService(ApiClient(config, client));
      final health = object(await service.api.request('GET', '/health'));
      expect(health['environment'], 'testing');
      final mailbox = Directory(outbox);
      const phone = '9870200001';
      const name = 'TEST ONLY Host Patient';
      const email = 'android002-host@example.com';
      const original = 'Synthetic-only.Host.Pass.002';
      const changed = 'Synthetic-only.Host.Reset.002';
      final receipt = await service.requestOtp(phone, OtpPurpose.registration);
      expect(receipt.resendDelay > Duration.zero, true);
      final enrollment = await readTestCode(
        mailbox,
        '919870200001-REGISTRATION',
      );
      await service.enrollPatient(
        const AccountRegistration(name, email, original),
        phone,
        enrollment,
        1991,
      );
      final tokens = await service.login(email, original);
      final profile = await service.me(tokens.access);
      expect(profile.verifiedPhone, true);
      expect(profile.workspaces.map((workspace) => workspace.role), [
        Role.patient,
      ]);

      await service.requestOtp(phone, OtpPurpose.recovery);
      final recovery = await readTestCode(mailbox, '919870200001-ID_RECOVERY');
      final result = await service.recoverHealthId(phone, recovery, name, 1991);
      expect(result.found, true);
      expect(result.healthId?.length, 14);

      await service.requestReset(email);
      final reset = await readTestCode(mailbox, 'android002-host-RESET');
      await service.confirmReset(reset, changed);
      await expectLater(
        service.me(tokens.access),
        throwsA(
          isA<ApiFailure>().having(
            (error) => error.problem,
            'problem',
            ApiProblem.unauthorized,
          ),
        ),
      );
      final next = await service.login(email, changed);
      await service.logout(next.access);
    },
    skip: outbox.isEmpty ? 'Requires the disposable ANDROID-002 runner' : false,
  );
}
