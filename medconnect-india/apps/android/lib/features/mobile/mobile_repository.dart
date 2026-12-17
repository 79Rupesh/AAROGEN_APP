import 'dart:async';

import '../../core/api_client.dart';
import '../auth/session_controller.dart';
import '../auth/auth_contracts.dart';

const root = '/lab-booking/mobile';
const roles = {
  Role.patient: 'PATIENT',
  Role.doctor: 'DOCTOR',
  Role.labAdmin: 'OWNER',
  Role.branchAdmin: 'BRANCH_ADMIN',
  Role.technician: 'TECHNICIAN',
  Role.receptionist: 'RECEPTIONIST',
  Role.pathologist: 'PATHOLOGIST',
  Role.phlebotomist: 'PHLEBOTOMIST',
};
final _ref = RegExp(
  r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
);

String? notificationRef(String? raw) {
  const prefix = 'aarogen://inbox/';
  if (raw == null ||
      !raw.startsWith(prefix) ||
      raw.length != prefix.length + 36) {
    return null;
  }
  final id = raw.substring(prefix.length);
  return _ref.hasMatch(id) ? id : null;
}

typedef Destination = ({String route, String? order});
Destination validateDestination(JsonMap row, Role role) {
  final route = field<String>(row, 'route');
  final allowed = switch (role) {
    Role.doctor => {'appointments', 'consents', 'reports'},
    Role.patient => {
      'bookings',
      'appointments',
      'consents',
      'reports',
      'prescriptions',
    },
    _ => {'work'},
  };
  final id = optionalField<String>(row, 'order');
  if (!allowed.contains(route) ||
      (id != null &&
          (role != Role.patient || route != 'reports' || !_ref.hasMatch(id)))) {
    throw const ApiFailure(ApiProblem.forbidden);
  }
  return (route: route, order: id);
}

class MobileRepository {
  MobileRepository(this.session, this.role, {this.site})
    : workspace = session.workspace,
      epoch = session.interactionEpoch;
  final SessionController session;
  final Role role;
  final Workspace? workspace;
  final int epoch;
  final String? site;
  final cancel = Completer<void>();
  bool get valid =>
      !cancel.isCompleted &&
      session.state == SessionState.ready &&
      session.interactionEpoch == epoch &&
      session.workspace == workspace &&
      workspace != null &&
      (workspace!.role == role ||
          (role == Role.branchAdmin && workspace!.role == Role.labAdmin));
  Map<String, String> get scope => {
    'workspace': roles[role]!,
    'lab': ?workspace?.labId,
    'site': ?site,
  };
  Future<JsonMap> call(
    String method,
    String path, {
    JsonMap? data,
    Map<String, String>? query,
  }) async {
    if (!valid) throw const ApiFailure(ApiProblem.cancelled);
    Future<Object?> send() => session.request(
      method,
      '$root$path',
      booking: true,
      cancel: cancel.future,
      json: data,
      query: query,
    );
    Object? result;
    try {
      result = await send();
    } on ApiFailure catch (e) {
      if (method != 'GET' ||
          !{
            ApiProblem.network,
            ApiProblem.timeout,
            ApiProblem.unavailable,
          }.contains(e.problem)) {
        rethrow;
      }
      await Future.any([
        cancel.future,
        Future<void>.delayed(const Duration(milliseconds: 350)),
      ]);
      if (!valid) throw const ApiFailure(ApiProblem.cancelled);
      result = await send();
    }
    if (!valid) throw const ApiFailure(ApiProblem.cancelled);
    return object(result);
  }

  Future<JsonMap>? _pendingBadge;

  // Share only concurrent badge reads in this workspace. Never retain results.
  Future<JsonMap> unread() {
    if (!valid) throw const ApiFailure(ApiProblem.cancelled);
    final current = _pendingBadge;
    if (current != null) return current;
    late final Future<JsonMap> pending;
    pending = call('GET', '/inbox', query: {...scope, 'count_only': 'true'})
        .whenComplete(() {
          if (identical(_pendingBadge, pending)) _pendingBadge = null;
        });
    return _pendingBadge = pending;
  }

  Future<JsonMap> page({int offset = 0, String? category, int limit = 25}) =>
      call(
        'GET',
        '/inbox',
        query: {
          ...scope,
          'offset': '$offset',
          'limit': '$limit',
          'category': ?category,
        },
      );
  Future<JsonMap> mark(List<String> ids, bool read) async {
    final saved = await call(
      'POST',
      '/inbox/read',
      query: scope,
      data: {'ids': ids, 'read': read},
    );
    _pendingBadge = null;
    return saved;
  }

  Future<Destination> open(String ref) async {
    if (!_ref.hasMatch(ref)) throw const ApiFailure(ApiProblem.validation);
    final destination = validateDestination(
      await call('POST', '/inbox/$ref/open', query: scope),
      role,
    );
    _pendingBadge = null;
    return destination;
  }

  Future<JsonMap> preferences() => call('GET', '/preferences');
  Future<JsonMap> save(JsonMap prefs) =>
      call('PUT', '/preferences', data: prefs);
  Future<JsonMap> policy() => call('GET', '/version');
  Future<JsonMap> bind(String installation, String token) => call(
    'PUT',
    '/devices',
    data: {'installation': installation, 'token': token},
  );
  Future<JsonMap> unbind(String installation) {
    if (!_ref.hasMatch(installation)) {
      throw const ApiFailure(ApiProblem.validation);
    }
    return call('DELETE', '/devices/$installation');
  }

  void dispose() {
    if (!cancel.isCompleted) cancel.complete();
  }
}

/// The approved provider will supply its token stream. Never persist or print tokens here.
class DeviceBinding {
  DeviceBinding(this.api, this.installation);
  final MobileRepository api;
  final String installation;
  StreamSubscription<String>? _subscription;
  Future<void> _chain = Future.value();
  bool active = false;
  Future<void> start(Stream<String> updates, void Function() onError) async {
    if (active) return;
    active = true;
    _subscription = updates.listen((token) {
      _chain = _chain.then((_) async {
        if (!active || !api.valid) return;
        try {
          await api.bind(installation, token);
        } on ApiFailure {
          onError();
        }
      });
    }, onError: (_) => onError());
  }

  Future<void> stop() async {
    active = false;
    await _subscription?.cancel();
    await _chain;
    if (api.valid) await api.unbind(installation);
  }
}
