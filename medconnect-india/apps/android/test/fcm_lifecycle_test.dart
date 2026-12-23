import 'package:flutter_test/flutter_test.dart';
import 'package:health/features/auth/auth_contracts.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/mobile/fcm_lifecycle.dart';

import 'support.dart';

class _MockFcmTokenSource implements FcmTokenSource {
  _MockFcmTokenSource({required this.configured, this.token = 'fcm-tok-1'});
  final bool configured;
  String? token;
  NotificationPermissionState perm = NotificationPermissionState.granted;

  @override
  bool get isConfigured => configured;

  @override
  Future<NotificationPermissionState> requestPermission() async => perm;

  @override
  Future<String?> getToken() async => token;
}

SessionController _readySession(String email) {
  final s = sessionFor((_) async => response({}));
  s.state = SessionState.ready;
  s.profile = Profile.fromJson({
    ...patientProfile,
    'email': email,
  });
  return s;
}

void main() {
  test('unconfigured FCM marks liveDeliveryBlocked and skips registration', () async {
    final coord = FcmLifecycleCoordinator(
      tokenSource: const UnconfiguredFcmTokenSource(),
      registerDevice: (_) async => 'dev-1',
      revokeDevice: (_) async {},
    );
    expect(coord.liveDeliveryBlocked, isTrue);
    final session = _readySession('user1@example.in');
    final ok = await coord.syncForSession(session);
    expect(ok, isFalse);
    expect(coord.activeDeviceId, isNull);
  });

  test('account switch, token refresh, logout, and opaque ref navigation', () async {
    final revoked = <String>[];
    final navigated = <String>[];
    var seq = 0;
    final src = _MockFcmTokenSource(configured: true, token: 'tok-a');
    final coord = FcmLifecycleCoordinator(
      tokenSource: src,
      registerDevice: (t) async => 'dev-${++seq}',
      revokeDevice: (id) async => revoked.add(id),
      onNavigateRef: navigated.add,
    );
    expect(coord.liveDeliveryBlocked, isFalse);

    final s1 = _readySession('user1@example.in');
    expect(await coord.syncForSession(s1), isTrue);
    expect(coord.activeDeviceId, 'dev-1');

    // Token refresh revokes dev-1 and registers dev-2
    expect(await coord.handleTokenRefresh(s1, 'tok-b'), isTrue);
    expect(revoked, ['dev-1']);
    expect(coord.activeDeviceId, 'dev-2');

    // Account switch revokes dev-2 before registering dev-3
    final s2 = _readySession('user2@example.in');
    expect(await coord.syncForSession(s2), isTrue);
    expect(revoked, ['dev-1', 'dev-2']);
    expect(coord.activeDeviceId, 'dev-3');

    // Opaque UUID ref accepted; non-UUID/PHI rejected
    const validUuid = '11111111-2222-3333-4444-555555555555';
    expect(
      coord.handleIncomingMessage(
        s2,
        {'ref': 'aarogen://inbox/$validUuid'},
        foreground: false,
      ),
      isTrue,
    );
    expect(navigated, [validUuid]);
    expect(
      coord.handleIncomingMessage(
        s2,
        {'ref': 'patient-name-leak'},
        foreground: false,
      ),
      isFalse,
    );

    // Logout revokes dev-3
    await coord.handleLogoutOrRevocation();
    expect(revoked, ['dev-1', 'dev-2', 'dev-3']);
    expect(coord.activeDeviceId, isNull);
  });
}
