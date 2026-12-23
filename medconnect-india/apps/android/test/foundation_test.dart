import 'dart:async';

import 'package:material_ui/material_ui.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/app/theme.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_contracts.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'support.dart';

void main() {
  test(
    'offline startup retains encrypted refresh state for a safe retry',
    () async {
      final store = MemoryStore()..value = 'stored-fictional';
      var offline = true;
      final session = sessionFor((request) async {
        if (offline) throw http.ClientException('synthetic offline');
        return request.url.path.endsWith('/refresh')
            ? response(tokens)
            : response(patientProfile);
      }, store);
      addTearDown(session.dispose);
      await session.restore();
      expect(session.state, SessionState.unavailable);
      expect(session.profile, isNull);
      expect(store.value, 'stored-fictional');
      offline = false;
      await session.restore();
      expect(session.state, SessionState.ready);
    },
  );

  test(
    'logout revokes remotely even if local secure deletion must be retried',
    () async {
      final store = MemoryStore();
      var revoked = false;
      final session = sessionFor((request) async {
        if (request.url.path.endsWith('/logout')) {
          revoked = true;
          return response({});
        }
        return request.url.path.endsWith('/login')
            ? response(tokens)
            : response(patientProfile);
      }, store);
      addTearDown(session.dispose);
      await session.restore();
      await session.login('test@example.com', 'synthetic password');
      store.failClear = true;
      await session.logout();
      expect(revoked, true);
      expect(session.state, SessionState.unavailable);
      expect(session.profile, isNull);
      store.failClear = false;
      await session.restore();
      expect(session.state, SessionState.signedOut);
      expect(store.value, isNull);
    },
  );
  test('origin validates HTTPS, debug loopback and path canonicalization', () {
    expect(
      sampleConfig.endpoint('/auth/me').toString(),
      'http://10.0.2.2:8000/api/v1/auth/me',
    );
    expect(
      () => AppConfig.parse(
        environment: 'local',
        api: 'http://192.168.1.5',
        debug: true,
      ),
      throwsFormatException,
    );
    expect(
      () => AppConfig.parse(environment: 'local', api: '', debug: false),
      throwsFormatException,
    );
    for (final host in ['localhost.', 'api.localhost', '127.0.0.1', '[::1]', '10.0.2.2']) {
      expect(
        () => AppConfig.parse(
          environment: 'staging',
          api: 'https://$host',
          debug: false,
        ),
        throwsFormatException,
      );
    }
    expect(
      () => AppConfig.parse(
        environment: 'production',
        api: 'http://127.0.0.1',
        debug: true,
      ),
      throwsFormatException,
    );
    expect(
      () => AppConfig.parse(
        environment: 'staging',
        api: 'https://user:password@example.com',
        debug: true,
      ),
      throwsFormatException,
    );
    expect(
      () => sampleConfig.endpoint('/auth/../../outside'),
      throwsFormatException,
    );
    expect(
      () => sampleConfig.endpoint('//unexpected.example.com'),
      throwsFormatException,
    );
  });

  test('initializes branded light and dark theme', () {
    expect(Brand.theme(Brightness.light).colorScheme.primary, Brand.blue);
    expect(Brand.theme(Brightness.dark).brightness, Brightness.dark);
  });

  test(
    'API rejects redirects and hides error payload and credentials',
    () async {
      final client = ApiClient(
        sampleConfig,
        MockClient((req) async {
          expect(req.followRedirects, false);
          expect(req.headers['Authorization'], 'Bearer test-secret');
          expect(req.headers.containsKey('Cookie'), false);
          return response({'detail': 'sensitive server content'}, 403);
        }),
      );
      await expectLater(
        client.request('GET', '/auth/me', accessToken: 'test-secret'),
        throwsA(
          isA<ApiFailure>()
              .having((e) => e.problem, 'problem', ApiProblem.forbidden)
              .having(
                (e) => e.toString(),
                'safe string',
                allOf(
                  isNot(contains('sensitive')),
                  isNot(contains('test-secret')),
                ),
              ),
        ),
      );
      final redirect = ApiClient(
        sampleConfig,
        MockClient((_) async => http.Response('', 302)),
      );
      await expectLater(
        redirect.request('POST', '/auth/login'),
        throwsA(
          isA<ApiFailure>().having(
            (e) => e.problem,
            'problem',
            ApiProblem.invalidResponse,
          ),
        ),
      );
    },
  );

  test('offline, timeout and unexpected body are classified', () async {
    final mockOffline = ApiClient(
      sampleConfig,
      MockClient((_) async => throw http.ClientException('unsafe detail')),
    );
    final invalid = ApiClient(
      sampleConfig,
      MockClient((_) async => http.Response('<html>', 200)),
    );
    final wait = Completer<http.Response>();
    final timeout = ApiClient(
      sampleConfig,
      MockClient((_) => wait.future),
      timeout: Duration.zero,
    );
    for (final (client, issue) in [
      (mockOffline, ApiProblem.network),
      (invalid, ApiProblem.invalidResponse),
      (timeout, ApiProblem.timeout),
    ]) {
      await expectLater(
        client.request('GET', '/auth/me'),
        throwsA(isA<ApiFailure>().having((e) => e.problem, 'problem', issue)),
      );
    }
    wait.complete(response({}));
  });

  test('workspace derives from active server roles and does not accept local grants', () async {
    final session = sessionFor(
      (req) async => req.url.path.endsWith('login')
          ? response(tokens)
          : response({
              ...patientProfile,
              'is_doctor': true,
              'memberships': [
                {
                  'role': 'TECHNICIAN',
                  'laboratory_id': 'test-a',
                  'laboratory_name': 'Test A',
                  'is_active': true,
                },
                {
                  'role': 'PATHOLOGIST',
                  'laboratory_id': 'test-b',
                  'laboratory_name': 'Test B',
                  'is_active': false,
                },
              ],
            }),
    );
    addTearDown(session.dispose);
    await session.restore();
    await session.login('member@example.com', 'synthetic password');
    expect(session.state, SessionState.selecting);
    expect(session.profile!.workspaces.map((w) => w.role), [
      Role.patient,
      Role.doctor,
      Role.technician,
    ]);
    expect(
      session.select((
        role: Role.branchAdmin,
        labId: 'test-a',
        labName: 'Test A',
      )),
      false,
    );
    expect(
      session.select((
        role: Role.technician,
        labId: 'wrong',
        labName: 'Test B',
      )),
      false,
    );
    expect(session.select(session.profile!.workspaces.last), true);
    expect(session.workspace?.labId, 'test-a');
  });

  test('refresh coalesces concurrent 401s and a revoked refresh clears the account', () async {
    final store = MemoryStore();
    int refreshes = 0;
    var revocation = false;
    final session = sessionFor((req) async {
      if (req.url.path.endsWith('/login')) return response(tokens);
      if (req.url.path.endsWith('/me')) return response(patientProfile);
      if (req.url.path.endsWith('/refresh')) {
        refreshes++;
        if (revocation) return response({}, 401);
        expect(req.body, contains('refresh-fictional'));
        return response({
          ...tokens,
          'access_token': 'rotated',
          'refresh_token': 'next-refresh',
        });
      }
      if (revocation || req.headers['Authorization'] != 'Bearer rotated') {
        return response({}, 401);
      }
      return response([]);
    }, store);
    addTearDown(session.dispose);
    await session.restore();
    await session.login('patient@example.com', 'test password');
    await Future.wait([
      session.get('/patients/me/reports'),
      session.get('/patients/me/test-orders'),
    ]);
    expect(refreshes, 1);
    expect(store.value, 'next-refresh');
    revocation = true;
    await expectLater(
      session.get('/patients/me/reports'),
      throwsA(isA<ApiFailure>()),
    );
    expect(session.workspace, isNull);
    expect(session.profile, isNull);
    expect(store.value, isNull);
    expect(session.state, SessionState.signedOut);
  });

  test(
    'logout clears account data before a different account can sign in',
    () async {
      final store = MemoryStore();
      var second = false;
      final session = sessionFor((req) async {
        if (req.url.path.endsWith('/logout')) return response({});
        if (req.url.path.endsWith('/login')) return response(tokens);
        return response({
          ...patientProfile,
          'full_name': second
              ? 'Second synthetic user'
              : 'First synthetic user',
        });
      }, store);
      addTearDown(session.dispose);
      await session.restore();
      await session.login('first@example.com', 'first test password');
      await session.logout();
      expect(session.profile, isNull);
      expect(store.value, isNull);
      second = true;
      await session.login('second@example.com', 'second test password');
      expect(session.profile!.name, 'Second synthetic user');
    },
  );
}
