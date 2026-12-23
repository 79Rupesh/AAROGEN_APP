import '../auth/session_controller.dart';
import 'mobile_repository.dart';

enum NotificationPermissionState { unknown, granted, denied, permanentlyDenied }

abstract class FcmTokenSource {
  bool get isConfigured;
  Future<NotificationPermissionState> requestPermission();
  Future<String?> getToken();
}

class UnconfiguredFcmTokenSource implements FcmTokenSource {
  const UnconfiguredFcmTokenSource();

  @override
  bool get isConfigured => false;

  @override
  Future<NotificationPermissionState> requestPermission() async =>
      NotificationPermissionState.denied;

  @override
  Future<String?> getToken() async => null;
}

class FcmLifecycleCoordinator {
  FcmLifecycleCoordinator({
    required this.tokenSource,
    required this.registerDevice,
    required this.revokeDevice,
    this.onNavigateRef,
  });

  final FcmTokenSource tokenSource;
  final Future<String?> Function(String token) registerDevice;
  final Future<void> Function(String deviceId) revokeDevice;
  final void Function(String refId)? onNavigateRef;

  NotificationPermissionState _permission = NotificationPermissionState.unknown;
  String? _activeUserId;
  String? _activeDeviceId;
  String? _activeToken;

  NotificationPermissionState get permission => _permission;
  bool get liveDeliveryBlocked => !tokenSource.isConfigured;
  String? get activeDeviceId => _activeDeviceId;

  Future<bool> syncForSession(SessionController session) async {
    final accountKey = session.profile?.email;
    if (session.state != SessionState.ready || accountKey == null) {
      await handleLogoutOrRevocation();
      return false;
    }
    if (_activeUserId != null && _activeUserId != accountKey) {
      await handleLogoutOrRevocation();
    }
    _permission = await tokenSource.requestPermission();
    if (_permission != NotificationPermissionState.granted ||
        !tokenSource.isConfigured) {
      return false;
    }
    final token = await tokenSource.getToken();
    if (token == null || token.isEmpty) return false;
    final deviceId = await registerDevice(token);
    if (deviceId == null || deviceId.isEmpty) return false;
    _activeUserId = accountKey;
    _activeToken = token;
    _activeDeviceId = deviceId;
    return true;
  }

  Future<bool> handleTokenRefresh(
    SessionController session,
    String nextToken,
  ) async {
    if (session.state != SessionState.ready ||
        !tokenSource.isConfigured ||
        nextToken.isEmpty) {
      return false;
    }
    if (_activeToken == nextToken && _activeDeviceId != null) return true;
    if (_activeDeviceId != null) {
      await revokeDevice(_activeDeviceId!);
    }
    final deviceId = await registerDevice(nextToken);
    if (deviceId == null || deviceId.isEmpty) return false;
    _activeUserId = session.profile?.email;
    _activeToken = nextToken;
    _activeDeviceId = deviceId;
    return true;
  }

  Future<void> handleLogoutOrRevocation() async {
    final deviceId = _activeDeviceId;
    _activeUserId = null;
    _activeToken = null;
    _activeDeviceId = null;
    if (deviceId != null) {
      await revokeDevice(deviceId);
    }
  }

  /// Accepts only opaque `aarogen://inbox/<uuid>` or UUID `ref` payloads (zero PHI).
  bool handleIncomingMessage(
    SessionController session,
    Map<String, Object?> data, {
    required bool foreground,
  }) {
    if (session.state != SessionState.ready) return false;
    final rawRef = data['ref']?.toString();
    final ref = notificationRef(rawRef) ??
        (rawRef != null &&
                RegExp(
                  r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
                ).hasMatch(rawRef)
            ? rawRef
            : null);
    if (ref == null) return false;
    if (!foreground) {
      onNavigateRef?.call(ref);
    }
    return true;
  }
}
