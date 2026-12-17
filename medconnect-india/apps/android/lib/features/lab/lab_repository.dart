import 'dart:async';

import '../../core/api_client.dart';
import '../auth/auth_contracts.dart';
import '../auth/session_controller.dart';
import '../patient/patient_repository.dart';

typedef StaffSite = ({Role role, String id, String name, JsonMap grant});

String healthId(String input) {
  if (!RegExp(r'^[0-9]{14}$').hasMatch(input)) {
    throw const ApiFailure(ApiProblem.validation);
  }
  return input;
}

String sampleLabel(String value) {
  if (!RegExp(r'^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$').hasMatch(value)) {
    throw const ApiFailure(ApiProblem.validation);
  }
  return value;
}

List<StaffSite> authorizedSites(Workspace workspace, List<JsonMap> data) {
  final result = <StaffSite>[];
  for (final item in data) {
    final role = Role.staff(field<String>(item, 'membership'));
    if (role == null || role != workspace.role || workspace.labId == null) {
      continue;
    }
    void add(Role approved) {
      result.add((
        role: approved,
        id: resourceId(item, 'site'),
        name: field<String>(item, 'branch'),
        grant: item,
      ));
    }

    if (role == Role.labAdmin && item['owner'] == true) add(role);
    if (item['assigned'] != true || item['status'] != 'ACTIVE') continue;
    if (role == Role.labAdmin) {
      if (item['branch_admin'] == true) add(Role.branchAdmin);
    } else if (role != Role.branchAdmin || item['branch_admin'] == true) {
      add(role);
    }
  }
  return result;
}

class LabRepository {
  LabRepository(this.session)
    : workspace = session.workspace!,
      epoch = session.interactionEpoch;
  final SessionController session;
  final Workspace workspace;
  final int epoch;
  final _stop = Completer<void>();
  String get lab => resourceId({'lab': workspace.labId}, 'lab');
  String get root => '/lab-booking/labs/$lab';
  bool get allowed =>
      !_stop.isCompleted &&
      session.interactionEpoch == epoch &&
      session.state == SessionState.ready &&
      session.workspace == workspace &&
      session.profile?.active == true &&
      session.profile!.workspaces.contains(workspace) &&
      workspace.labId != null &&
      session.service.api.config.bookingBase != null &&
      session.service.api.config.environment.isDevelopment;

  void guard() {
    if (!allowed) throw const ApiFailure(ApiProblem.forbidden);
  }

  void dispose() {
    if (!_stop.isCompleted) _stop.complete();
  }

  Future<Object?> _call(
    String path, {
    String method = 'GET',
    JsonMap? data,
    Map<String, String>? query,
    bool booking = true,
  }) async {
    guard();
    final result = await session.request(
      method,
      path,
      booking: booking,
      json: data,
      query: query,
      cancel: _stop.future,
    );
    guard();
    return result;
  }

  Future<JsonMap> factor({String? action, JsonMap? data}) async => object(
    await _call(
      '/auth/mfa/${action ?? "status"}',
      booking: false,
      data: data,
      method: action == null ? 'GET' : 'POST',
    ),
  );
  Future<List<StaffSite>> sites({int offset = 0}) async => authorizedSites(
    workspace,
    rows(
      await _call('$root/workspaces', query: {'offset': '$offset'}),
      (x) => x,
    ),
  );
  Future<void> verify(StaffSite selected, int offset) async {
    final current = await sites(offset: offset);
    if (!current.any(
      (s) =>
          s.id == selected.id &&
          s.role == selected.role &&
          [
            'profile',
            'roster',
            'dispatch',
            'owner',
            'branch_admin',
          ].every((key) => s.grant[key] == selected.grant[key]),
    )) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
  }

  String _base(StaffSite s) => '$root/branches/${s.id}';
  Future<Object?> get(
    StaffSite s,
    String suffix, {
    Map<String, String>? query,
  }) => _call('${_base(s)}$suffix', query: query);
  Future<List<JsonMap>> list(
    StaffSite s,
    String suffix, {
    Map<String, String>? query,
  }) async => rows(await get(s, suffix, query: query), (x) => x);
  Future<List<JsonMap>> policies(StaffSite s) async => rows(
    await _call('$root/quality/policies', query: {'site': s.id}),
    (x) => x,
  );
  Future<List<JsonMap>> lots(StaffSite s) async =>
      rows(await _call('$root/quality/branches/${s.id}/lots'), (x) => x);
  Future<JsonMap> recordControl(
    StaffSite s,
    String lot,
    double observed,
  ) async => object(
    await _call(
      '$root/quality/branches/${s.id}/runs',
      method: 'POST',
      data: {'qc_lot_id': lot, 'observed_value': observed},
    ),
  );
  Future<List<JsonMap>> inventory() async => rows(
    await _call('/laboratories/$lab/reagents', booking: false),
    (x) => x,
  );
  Future<void> confirm(String password) async {
    await _call(
      '$root/session/confirm',
      method: 'POST',
      data: {'password': password},
    );
  }

  Future<Object?> change(
    StaffSite s,
    String suffix,
    JsonMap data, {
    bool put = false,
  }) {
    if (suffix.startsWith('/corrections/') &&
        (s.role != Role.technician ||
            !const {
              'REQUEST',
              'ANSWER',
              'SAVE',
              'SUBMIT',
            }.contains(data['action']))) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    if (s.role == Role.pathologist ||
        suffix.contains('/cases/') ||
        suffix.contains('signing-key')) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    return _call(
      '${_base(s)}$suffix',
      method: put ? 'PUT' : 'POST',
      data: data,
    );
  }

  Future<Object?> administer(
    StaffSite s,
    String suffix,
    JsonMap data, {
    bool application = false,
  }) {
    if (s.role != Role.labAdmin && s.role != Role.branchAdmin) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    final path = '/lab-booking/sandbox/laboratories/$lab/branches';
    return _call(
      application ? path : '$path/${s.id}$suffix',
      method: 'POST',
      data: data,
    );
  }

  Future<JsonMap> resolve(StaffSite s, String id) async {
    if (s.role != Role.receptionist) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    final reply = object(await change(s, '/resolve-card', {'pid': id}));
    if (reply['valid'] != true ||
        reply['consent_required'] != true ||
        reply['card_status'] != 'ACTIVE' ||
        (!id.startsWith('MC-') && id != reply['permanent_patient_id'])) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    return {
      'healthId': healthId(field<String>(reply, 'permanent_patient_id')),
      'name': field<String>(reply, 'patient_name'),
    };
  }
}
