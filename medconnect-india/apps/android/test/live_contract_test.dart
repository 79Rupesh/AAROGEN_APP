import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_contracts.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:http/http.dart' as http;

void main() {
  const enabled = bool.fromEnvironment('AAROGEN_TEST_LIVE');
  test(
    'FastAPI native bearer registration, refresh and revocation',
    () async {
      final config = AppConfig.fromBuild();
      expect(config.apiBase.host, '127.0.0.1');
      final client = http.Client();
      addTearDown(client.close);
      final healthResponse = await client.get(config.endpoint('/health'));
      expect(healthResponse.statusCode, 200);
      final service = AuthService(ApiClient(config, client));
      final health = object(await service.api.request('GET', '/health'));
      expect(health['environment'], 'testing');
      expect(health['database_connected'], true);

      final suffix = DateTime.now().microsecondsSinceEpoch;
      final email = 'android001.$suffix@example.com';
      final password = 'Synthetic-only.Check.$suffix!';
      await service.register(
        AccountRegistration('TEST ONLY Android', email, password),
      );
      final first = await service.login(email, password);
      final profile = await service.me(first.access);
      expect(profile.email == email, true);
      expect(profile.active, true);
      expect(profile.workspaces.map((item) => item.role), [Role.patient]);
      final refreshed = await service.refresh(first.refresh);
      expect(refreshed.refresh != first.refresh, true);
      final refreshedProfile = await service.me(refreshed.access);
      expect(refreshedProfile.email == email, true);
      await service.logout(refreshed.access);
      final unauthorized = throwsA(
        isA<ApiFailure>().having(
          (e) => e.problem,
          'problem',
          ApiProblem.unauthorized,
        ),
      );
      await expectLater(service.me(refreshed.access), unauthorized);
      await expectLater(service.refresh(refreshed.refresh), unauthorized);
    },
    skip: enabled
        ? false
        : 'Requires the disposable ANDROID-001 FastAPI runner',
  );
}
