import 'dart:async';

import '../../core/api_client.dart';
import '../auth/auth_contracts.dart';
import '../auth/session_controller.dart';
import '../patient/booking_repository.dart';
import '../patient/patient_repository.dart';

bool clinicalGrant(JsonMap grant) =>
    grant['clinical_access'] == true && grant['scope'] == 'FULL_HISTORY';
bool validHealthId(String value) => RegExp(r'^[0-9]{14}$').hasMatch(value);
bool currentGrant(JsonMap grant) =>
    DateTime.tryParse(grant['expires_at'].toString())
        ?.isAfter(DateTime.now()) ==
    true;

final class DoctorRepository {
  DoctorRepository(this.session) : epoch = session.interactionEpoch;
  final SessionController session;
  final int epoch;
  final _cancel = Completer<void>();
  void dispose() {
    if (!_cancel.isCompleted) _cancel.complete();
  }

  bool get allowed =>
      !_cancel.isCompleted &&
      epoch == session.interactionEpoch &&
      session.workspace?.role == Role.doctor &&
      session.profile?.verifiedDoctor == true &&
      session.profile?.active == true;
  bool get branches => session.service.api.config.bookingBase != null;
  void guard() {
    if (!allowed) throw const ApiFailure(ApiProblem.forbidden);
  }

  Future<Object?> call(
    String path, {
    String method = 'GET',
    JsonMap? json,
    Map<String, String>? query,
    bool booking = false,
  }) async {
    guard();
    final value = await session.request(
      method,
      path,
      json: json,
      query: query,
      booking: booking,
      cancel: _cancel.future,
    );
    guard();
    return value;
  }

  Future<JsonMap> post(
    String path,
    JsonMap body, {
    bool booking = false,
  }) async =>
      object(await call(path, method: 'POST', json: body, booking: booking));
  Future<List<JsonMap>> list(
    String path, {
    Map<String, String>? query,
    bool booking = false,
  }) async => rows(await call(path, query: query, booking: booking), (v) => v);
  Future<JsonMap> profile() async {
    final data = object(await call('/doctors/me'));
    if (data['is_doctor'] != true ||
        data['is_doctor_verified'] != true ||
        data['email'] != session.profile?.email) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    resourceId(data, 'user_id');
    return data;
  }

  Future<List<JsonMap>> patients() async =>
      (await list('/doctors/patients')).where(currentGrant).toList();
  Future<JsonMap> confirm(JsonMap grant) async => (await patients()).firstWhere(
    (g) =>
        g['consent_id'] == resourceId(grant, 'consent_id') &&
        g['global_patient_id'] == resourceId(grant, 'global_patient_id') &&
        g['laboratory_id'] == grant['laboratory_id'] &&
        g['scope'] == grant['scope'] &&
        g['clinical_access'] == grant['clinical_access'],
    orElse: () => throw const ApiFailure(ApiProblem.forbidden),
  );
  Future<JsonMap> consent(
    String health,
    String lab,
    String scope,
    String purpose,
    int hours, {
    String? order,
  }) {
    if (!validHealthId(health) ||
        purpose.trim().length < 5 ||
        hours < 1 ||
        hours > 720 ||
        !{'FULL_HISTORY', 'SINGLE_ORDER'}.contains(scope)) {
      throw const ApiFailure(ApiProblem.validation);
    }
    return post('/doctors/consent-requests', {
      'permanent_patient_id': health,
      'disclosing_laboratory_id': resourceId({'lab': lab}, 'lab'),
      'purpose': purpose.trim(),
      'scope': scope,
      'duration_hours': hours,
      if (scope == 'SINGLE_ORDER') 'order_id': resourceId({'id': order}, 'id'),
    });
  }

  Future<List<JsonMap>> reports(JsonMap grant) async {
    final id = resourceId(grant, 'consent_id');
    return (await list('/doctors/reports', query: {'consent_id': id}))
        .where(
          (r) =>
              r['consent_id'] == id &&
              r['tenant_id'] == grant['laboratory_id'] &&
              {'FINAL', 'AMENDED'}.contains(r['status']),
        )
        .toList();
  }

  Future<List<JsonMap>> entries(JsonMap grant, int offset) async {
    if (!clinicalGrant(grant)) return [];
    final id = resourceId(grant, 'consent_id');
    return (await list(
      '/doctors/clinical-entries',
      query: {'consent_id': id, 'limit': '20', 'offset': '$offset'},
    )).where((e) => e['consent_id'] == id).toList();
  }

  Future<JsonMap> submit(JsonMap grant, String id, JsonMap details) =>
      post('/doctors/clinical-entries', {
        'request_id': id,
        'consent_id': resourceId(grant, 'consent_id'),
        'details': details,
      });
  Future<List<JsonMap>> sites(JsonMap grant) async {
    final lab = resourceId(grant, 'laboratory_id');
    return (await list(
      '/lab-booking/directory',
      query: {'laboratory_id': lab, 'limit': '25'},
      booking: true,
    )).where((b) => b['lab'] == lab).toList();
  }

  String _site(JsonMap grant, JsonMap site) {
    final lab = resourceId(grant, 'laboratory_id');
    if (site['lab'] != lab) throw const ApiFailure(ApiProblem.forbidden);
    return '/lab-booking/labs/$lab/branches/${resourceId(site, "site")}';
  }

  Future<List<JsonMap>> catalog(JsonMap grant, JsonMap? site, {String? day}) =>
      site == null
      ? list('/doctors/consents/${resourceId(grant, "consent_id")}/catalog')
      : list(
          '${_site(grant, site)}/catalog',
          query: {'day': day ?? apiDay(DateTime.now())},
          booking: true,
        );
  Future<List<JsonMap>> orders(JsonMap grant, JsonMap? site) => site == null
      ? list('/doctors/consents/${resourceId(grant, "consent_id")}/orders')
      : list(
          '${_site(grant, site)}/doctor-orders/${resourceId(grant, "consent_id")}',
          booking: true,
        );
  Future<JsonMap> order(
    JsonMap grant,
    JsonMap? site,
    String id,
    List<String> codes,
    String indication,
  ) => post(
    site == null
        ? '/doctors/test-orders'
        : '${_site(grant, site)}/doctor-orders',
    {
      'request_id': id,
      'consent_id': resourceId(grant, 'consent_id'),
      'test_codes': codes,
      'indication': indication.trim(),
    },
    booking: site != null,
  );

  // CLINICAL-004: Consultations, Prescriptions, Signing Keys, and Appointments
  Future<List<JsonMap>> consultations({String? consentId, String? status}) =>
      list(
        '/doctors/consultations',
        query: {
          'consent_id': ?consentId,
          'status_filter': ?status,
        },
      );

  Future<JsonMap> createConsultationDraft(
    JsonMap grant,
    String requestId,
    JsonMap payload,
  ) => post('/doctors/consultations', {
    'request_id': requestId,
    'consent_id': resourceId(grant, 'consent_id'),
    'payload': payload,
  });

  Future<JsonMap> updateConsultationDraft(
    String id,
    int expectedVersion,
    JsonMap payload,
  ) async => object(
    await call(
      '/doctors/consultations/$id',
      method: 'PUT',
      json: {'expected_version': expectedVersion, 'payload': payload},
    ),
  );

  Future<JsonMap> finalizeConsultation(String id, int expectedVersion) =>
      post('/doctors/consultations/$id/finalize', {
        'expected_version': expectedVersion,
        'explicit_confirm': true,
      });

  Future<JsonMap> amendConsultation(
    String id,
    String reason,
    JsonMap payload,
  ) => post('/doctors/consultations/$id/amend', {
    'amendment_reason': reason.trim(),
    'payload': payload,
  });

  Future<JsonMap> discardConsultationDraft(String id) =>
      post('/doctors/consultations/$id/discard', {});

  Future<List<JsonMap>> signingKeys() => list('/doctors/signing-keys');

  Future<JsonMap> signingKeyChallenge(String publicKeyHex) =>
      post('/doctors/signing-keys/challenge', {'public_key_hex': publicKeyHex});

  Future<JsonMap> enrollSigningKey(
    String publicKeyHex,
    String challengeToken,
    String popB64,
  ) => post('/doctors/signing-keys/enroll', {
    'public_key_hex': publicKeyHex,
    'challenge_token': challengeToken,
    'proof_of_possession_b64': popB64,
  });

  Future<List<JsonMap>> prescriptions({String? consentId, String? status}) =>
      list(
        '/doctors/prescriptions',
        query: {
          'consent_id': ?consentId,
          'status_filter': ?status,
        },
      );

  Future<JsonMap> createPrescriptionDraft(
    JsonMap grant,
    String requestId,
    JsonMap content, {
    String? consultationId,
  }) => post('/doctors/prescriptions', {
    'request_id': requestId,
    'consent_id': resourceId(grant, 'consent_id'),
    'consultation_id': ?consultationId,
    'content': content,
  });

  Future<JsonMap> preparePrescriptionIssue(String id) =>
      post('/doctors/prescriptions/$id/prepare-issue', {});

  Future<JsonMap> issuePrescription(
    String id, {
    String? signingKeyId,
    String? signatureEd25519,
    bool allowUnsigned = false,
  }) => post('/doctors/prescriptions/$id/issue', {
    'reviewed_confirm': true,
    'signing_key_id': ?signingKeyId,
    'signature_ed25519': ?signatureEd25519,
    'allow_unsigned': allowUnsigned,
  });

  Future<JsonMap> amendPrescription(
    String id,
    String reason,
    JsonMap content,
  ) => post('/doctors/prescriptions/$id/amend', {
    'amendment_reason': reason.trim(),
    'content': content,
  });

  Future<JsonMap> prescriptionPdf(String id) async =>
      object(await call('/doctors/prescriptions/$id/pdf'));

  Future<List<JsonMap>> availability() => list('/doctors/availability');

  Future<JsonMap> createAvailability(
    DateTime start,
    DateTime end, {
    String timezoneName = 'Asia/Kolkata',
  }) => post('/doctors/availability', {
    'slot_start': start.toUtc().toIso8601String(),
    'slot_end': end.toUtc().toIso8601String(),
    'timezone_name': timezoneName,
  });

  Future<List<JsonMap>> appointments() => list('/doctors/appointments');

  Future<JsonMap> cancelAppointment(String id, String reason) =>
      post('/appointments/doctors/$id/cancel', {'reason': reason.trim()});
}
