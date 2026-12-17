// TEST ONLY. Mocked channel responses never establish hardware or provider acceptance.
import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';
import 'package:health/app/app_guard.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_contracts.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/mobile/mobile_repository.dart';
import 'package:health/features/mobile/notice_center.dart';

import 'support.dart';

const ref = '00000000-0000-4000-8000-111111111111';

class Scenario {
  bool read = false, offline = false, expired = false;
  int minimum = 1;
  bool maintenance = false;
  int pages = 0, writes = 0;
  final deviceCalls = <String>[];
  JsonMap prefs = {
    'push': false,
    'email': false,
    'sms': false,
    'booking': true,
    'appointments': true,
    'reminders': true,
    'operations': true,
    'language': 'en',
  };
  late SessionController session;
  late MobileRepository api;
  Future<void> init() async {
    final config = AppConfig.parse(
      environment: 'local',
      api: 'http://10.0.2.2:8000',
      booking: 'http://10.0.2.2:8001',
      debug: true,
    );
    session = SessionController(
      AuthService(ApiClient(config, MockClient(serve))),
      MemoryStore(),
    );
    await session.restore();
    await session.login('test@example.com', 'TEST ONLY');
    expect(session.state, SessionState.ready);
    api = MobileRepository(session, Role.patient);
  }

  Future<http.Response> serve(http.Request req) async {
    final path = req.url.path;
    if (path.endsWith('/auth/login')) return response(tokens);
    if (path.endsWith('/auth/logout')) return response({});
    if (expired) return response({}, 401);
    if (path.endsWith('/auth/me')) return response(patientProfile);
    if (path.endsWith('/inbox')) {
      pages++;
      expect(req.url.queryParameters['workspace'], 'PATIENT');
      if (offline) return response({}, 503);
      return response({
        'unread': read ? 0 : 1,
        'total': 1,
        'items': [
          {
            'id': ref,
            'kind': 'REPORT_CORRECTED',
            'read': read,
            'due': '2026-01-20T12:13:00Z',
          },
        ],
      });
    }
    if (path.endsWith('/inbox/read')) {
      writes++;
      if (offline) return response({}, 503);
      read = object(jsonDecode(req.body))['read'] as bool;
      return response({'read': read});
    }
    if (path.contains('/devices')) {
      deviceCalls.add(req.method);
      return response({});
    }
    if (path.endsWith('/preferences')) {
      if (req.method == 'PUT') prefs = object(jsonDecode(req.body));
      return response(prefs);
    }
    if (path.endsWith('/version')) {
      if (offline) return response({}, 503);
      return response({
        'maintenance': maintenance,
        'minimum': minimum,
        'latest': 10,
      });
    }
    if (path.endsWith('/open')) {
      return response({'route': 'reports', 'order': ref});
    }
    throw StateError('Unexpected TEST ONLY endpoint');
  }
}

class Protection implements DeviceProtection {
  int value = 1;
  bool allow = false;
  @override
  Future<int> load() async => value;
  @override
  Future<bool> available() async => true;
  @override
  Future<void> write(int minutes) async {
    value = minutes;
  }

  @override
  Future<bool> confirm(bool hindi) async => allow;
}

void main() {
  testWidgets(
    'An observed mandatory update persists offline and maintenance gates the navigator',
    (t) async {
      final s = Scenario()..minimum = 10;
      await s.init();
      final bridge =
          TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      bridge.setMockMethodCallHandler(
        mobileChannel,
        (call) async =>
            call.method == 'build' ? {'version': '0.8.0', 'build': 9} : null,
      );
      addTearDown(() => bridge.setMockMethodCallHandler(mobileChannel, null));
      final protection = Protection()..value = 0;
      await t.pumpWidget(
        MaterialApp(
          builder: (context, child) => AppGuard(
            session: s.session,
            protection: protection,
            child: child!,
          ),
          home: const Scaffold(body: Text('TEST ONLY workspace')),
        ),
      );
      await t.pumpAndSettle();
      expect(find.text('Update required'), findsOneWidget);
      expect(find.text('TEST ONLY workspace'), findsNothing);
      s.offline = true;
      await t.tap(find.text('Retry'));
      await t.pumpAndSettle();
      expect(find.text('Update required'), findsOneWidget);
      s
        ..offline = false
        ..minimum = 1
        ..maintenance = true;
      await t.tap(find.text('Retry'));
      await t.pumpAndSettle();
      expect(find.text('Under maintenance'), findsOneWidget);
      s.maintenance = false;
      await t.tap(find.text('Retry'));
      await t.pumpAndSettle();
      expect(find.text('TEST ONLY workspace'), findsOneWidget);
    },
  );
  test(
    'Only opaque internal references and current workspace destinations',
    () {
      const good = 'aarogen://inbox/$ref';
      expect(notificationRef(good), ref);
      for (final value in [
        null,
        'mailto:test',
        'https://inbox/$ref',
        'aarogen://inbox/1',
        '$good?token=x',
        '$good#pdf',
        '$good/',
        'aarogen://inbox/../$ref',
      ]) {
        expect(notificationRef(value), isNull);
      }
      for (final row in [
        {'route': 'https://example.com'},
        {'route': 'reports', 'order': '../file'},
        {'route': 'work'},
      ]) {
        expect(
          () => validateDestination(row, Role.patient),
          throwsA(isA<ApiFailure>()),
        );
      }
      expect(
        () => validateDestination({
          'route': 'reports',
          'order': ref,
        }, Role.doctor),
        throwsA(isA<ApiFailure>()),
      );
      expect(roles.values.toSet(), hasLength(8));
    },
  );
  test('Transient reads retry once, disposal cancels retries, no replay for writes', () async {
    final s = Scenario()..offline = true;
    await s.init();
    await expectLater(s.api.page(), throwsA(isA<ApiFailure>()));
    expect(s.pages, 2);
    await expectLater(s.api.mark([ref], true), throwsA(isA<ApiFailure>()));
    expect(s.writes, 1);
    final pending = s.api.page();
    await Future<void>.delayed(const Duration(milliseconds: 50));
    s.api.dispose();
    await expectLater(pending, throwsA(isA<ApiFailure>()));
    expect(s.pages, 3);
  });
  test(
    'Device refresh is ordered and logout invalidates the previous inbox',
    () async {
      final s = Scenario();
      await s.init();
      final binding = DeviceBinding(s.api, ref);
      await binding.start(
        Stream.fromIterable(['TEST ONLY 1', 'TEST ONLY 2']),
        () => fail('unexpected error'),
      );
      await Future<void>.delayed(const Duration(milliseconds: 30));
      await binding.stop();
      expect(s.deviceCalls, ['PUT', 'PUT', 'DELETE']);
      await s.session.logout();
      await s.session.login('other@example.com', 'TEST ONLY');
      expect(s.api.valid, isFalse);
      await expectLater(s.api.open(ref), throwsA(isA<ApiFailure>()));
      expect(s.pages, 0);
    },
  );
  test('Expired session denies old notification', () async {
    final s = Scenario();
    await s.init();
    s.expired = true;
    await expectLater(s.api.open(ref), throwsA(isA<ApiFailure>()));
    expect(s.api.valid, isFalse);
  });
  testWidgets('Inbox read, unread and authorized open', (t) async {
    final s = Scenario();
    await s.init();
    Destination? dest;
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: InboxButton(s.session, Role.patient, (value) => dest = value),
        ),
      ),
    );
    await t.pumpAndSettle();
    expect(find.text('1'), findsOneWidget);
    await t.tap(find.byTooltip('Notifications'));
    await t.pumpAndSettle();
    expect(find.text('Unread · 1'), findsOneWidget);
    await t.tap(find.text('Mark this page as read'));
    await t.pumpAndSettle();
    expect(find.text('Unread · 0'), findsOneWidget);
    await t.tap(find.byTooltip('Mark unread'));
    await t.pumpAndSettle();
    expect(s.read, isFalse);
    await t.tap(find.text(labels['REPORT_CORRECTED']!));
    await t.pumpAndSettle();
    expect(dest?.order, ref);
  });
  testWidgets('Hindi notification and scaled narrow screen, offline retry', (
    t,
  ) async {
    final s = Scenario();
    await s.init();
    t.view.physicalSize = const Size(340, 760);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    await t.pumpWidget(
      MaterialApp(
        locale: const Locale('hi'),
        supportedLocales: const [Locale('hi')],
        localizationsDelegates: GlobalMaterialLocalizations.delegates,
        builder: (context, child) => MediaQuery(
          data: MediaQuery.of(context)
              .copyWith(textScaler: const TextScaler.linear(1.3)),
          child: child!,
        ),
        home: NoticeCenter(s.api),
      ),
    );
    await t.pumpAndSettle();
    expect(find.textContaining('रिपोर्ट सुधारी गई'), findsOneWidget);
    s.offline = true;
    await t.tap(find.byIcon(Icons.refresh));
    await t.pumpAndSettle();
    expect(find.textContaining('रिपोर्ट सुधारी गई'), findsNothing);
    expect(s.pages, 3);
    expect(t.takeException(), isNull);
  });
  for (final status in ['granted', 'denied', 'settings']) {
    testWidgets('Preferences and Android permission $status', (t) async {
      final s = Scenario();
      await s.init();
      final calls = <String>[];
      final bridge =
          TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
      bridge.setMockMethodCallHandler(mobileChannel, (call) async {
        calls.add(call.method);
        return switch (call.method) {
          'permission' => status,
          'build' => {'version': '0.8.0', 'build': 9},
          'request' => 'granted',
          _ => null,
        };
      });
      addTearDown(() => bridge.setMockMethodCallHandler(mobileChannel, null));
      await t.pumpWidget(MaterialApp(home: MobileSettings(s.api)));
      await t.pumpAndSettle();
      await t.tap(find.text('Push notifications'));
      await t.pumpAndSettle();
      expect(s.prefs['push'], isTrue);
      final target = find.text(switch (status) {
        'denied' => 'Request permission',
        'settings' => 'Open settings',
        _ => 'Allowed',
      });
      await t.scrollUntilVisible(
        target,
        200,
        scrollable: find.byType(Scrollable).first,
      );
      if (status != 'granted') {
        await t.tap(target);
        await t.pumpAndSettle();
        expect(calls, contains(status == 'denied' ? 'request' : 'settings'));
      }
      expect(find.text('Request permission'), findsNothing);
    });
  }
  testWidgets(
    'App lock cancellation, inactivity, background and sign-out recovery',
    (t) async {
      final s = Scenario();
      await s.init();
      final protection = Protection();
      await t.pumpWidget(
        MaterialApp(
          home: AppGuard(
            session: s.session,
            protection: protection,
            child: const Text('TEST ONLY private'),
          ),
        ),
      );
      await t.pumpAndSettle();
      await t.tap(find.text('Unlock'));
      await t.pumpAndSettle();
      expect(find.text('TEST ONLY private'), findsNothing);
      protection.allow = true;
      await t.tap(find.text('Unlock'));
      await t.pumpAndSettle();
      expect(find.text('TEST ONLY private'), findsOneWidget);
      await t.pump(const Duration(minutes: 1));
      expect(find.text('Unlock'), findsOneWidget);
      await t.tap(find.text('Unlock'));
      await t.pumpAndSettle();
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.paused);
      t.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await t.pumpAndSettle();
      expect(find.text('TEST ONLY private'), findsNothing);
      await t.tap(find.text('Sign out and reset app lock'));
      await t.pumpAndSettle();
      expect(protection.value, 0);
      expect(s.session.state, SessionState.signedOut);
    },
  );
}
