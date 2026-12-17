import 'dart:convert';

import '../../core/api_client.dart';
import '../auth/auth_contracts.dart';
import '../auth/session_controller.dart';

String resourceId(JsonMap value, String key) {
  final id = field<String>(value, key);
  if (!RegExp(r'^[a-fA-F0-9]{8}(-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}$')
      .hasMatch(id)) {
    throw const ApiFailure(ApiProblem.invalidResponse);
  }
  return id;
}

final class PatientCard {
  PatientCard.fromJson(JsonMap value)
    : healthId = field<String>(value, 'permanent_patient_id'),
      name = optionalField<String>(value, 'full_name'),
      issued = optionalField<String>(value, 'card_issued_at'),
      status = field<String>(value, 'card_status'),
      qr = value['qr_payload'] == null ? null : object(value['qr_payload']) {
    if (!RegExp(r'^[0-9]{14}$').hasMatch(healthId)) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
  }

  final String healthId, status;
  final String? name, issued;
  final JsonMap? qr;

  String? get qrText {
    final payload = qr;
    if (status != 'ACTIVE' ||
        payload == null ||
        payload['v'] != 1 ||
        payload['type'] != 'MEDCONNECT_PATIENT_CARD' ||
        payload['pid'] != healthId ||
        payload['issuer'] != 'MedConnect India National Network') {
      return null;
    }
    return jsonEncode({
      'v': 1,
      'type': payload['type'],
      'pid': healthId,
      'issuer': payload['issuer'],
    });
  }
}

typedef Summary = ({String title, String? detail});

final class PatientRepository {
  const PatientRepository(this.session);
  final SessionController session;
  bool get hasBooking => session.service.api.config.bookingBase != null;

  Future<Object?> request(
    String method,
    String path,
    Future<void> cancel, {
    JsonMap? json,
    Map<String, String>? query,
    bool booking = false,
    bool readOnly = false,
  }) {
    if (session.workspace?.role != Role.patient) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    if (booking && !hasBooking) throw const ApiFailure(ApiProblem.unavailable);
    return session.request(
      method,
      path,
      cancel: cancel,
      json: json,
      query: query,
      booking: booking,
      readOnly: readOnly,
    );
  }

  Future<PatientCard> card(Future<void> cancel) async => PatientCard.fromJson(
    object(await request('GET', '/patients/card', cancel)),
  );

  Future<List<JsonMap>> list(
    String path,
    Future<void> cancel, {
    Map<String, String>? query,
    bool booking = false,
  }) async => rows(
    await request('GET', path, cancel, query: query, booking: booking),
    (row) => row,
  );

  Future<List<Summary>> reports(Future<void> cancel) async => [
    for (final row in await list('/patients/me/reports', cancel))
      (
        title: field<String>(row, 'test_title'),
        detail: field<String>(row, 'laboratory_name'),
      ),
  ];

  Future<List<JsonMap>> reportHistory(Future<void> cancel) =>
      list('/patients/me/reports', cancel, booking: hasBooking);

  Future<JsonMap> encryptedReport(String id, Future<void> cancel) async =>
      object(
        await request(
          'GET',
          '/patients/reports/$id/encrypted',
          cancel,
          booking: hasBooking,
        ),
      );

  Future<List<JsonMap>> history(Future<void> cancel) =>
      list('/patients/me/medical-history', cancel);

  Future<List<JsonMap>> orders(Future<void> cancel) =>
      list('/patients/me/test-orders', cancel);

  Future<List<JsonMap>> consents(Future<void> cancel) =>
      list('/consent/me', cancel);

  Future<List<JsonMap>> accessHistory(Future<void> cancel) =>
      list('/consent/me/history', cancel);

  Future<void> consentAction(
    JsonMap row,
    String action,
    Future<void> cancel, {
    bool clinical = false,
  }) async {
    if (!{'approve', 'reject', 'revoke'}.contains(action)) {
      throw const ApiFailure(ApiProblem.validation);
    }
    if (clinical &&
        (action != 'approve' ||
            row['scope'] != 'FULL_HISTORY' ||
            row['requesting_doctor_verified'] != true)) {
      throw const ApiFailure(ApiProblem.validation);
    }
    final id = resourceId(row, 'id');
    await request(
      'POST',
      '/consent/$id/$action',
      cancel,
      json: action == 'approve' ? {'clinical_access': clinical} : null,
    );
  }

  Future<JsonMap> profile(Future<void> cancel) async =>
      object(await request('GET', '/patients/me/profile', cancel));

  Future<void> saveProfile(JsonMap data, Future<void> cancel) async {
    await request('PUT', '/patients/me/profile', cancel, json: data);
  }

  // CLINICAL-004: Consultations, Prescriptions, and Doctor Appointments
  Future<List<JsonMap>> consultations(Future<void> cancel) async =>
      rows(await request('GET', '/patients/me/consultations', cancel), (v) => v);

  Future<List<JsonMap>> prescriptions(Future<void> cancel) async =>
      rows(await request('GET', '/patients/me/prescriptions', cancel), (v) => v);

  Future<JsonMap> prescriptionPdf(String id, Future<void> cancel) async =>
      object(await request('GET', '/patients/me/prescriptions/$id/pdf', cancel));

  Future<List<JsonMap>> doctorAvailability(
    String doctorId,
    Future<void> cancel,
  ) async =>
      rows(await request('GET', '/doctors/$doctorId/availability', cancel), (v) => v);

  Future<JsonMap> bookDoctorAppointment(
    String slotId,
    String reason,
    String idempotencyKey,
    Future<void> cancel,
  ) async => object(
    await request(
      'POST',
      '/appointments/doctors',
      cancel,
      json: {
        'slot_id': slotId,
        'reason': reason.trim(),
        'idempotency_key': idempotencyKey,
      },
    ),
  );

  Future<List<JsonMap>> doctorAppointments(Future<void> cancel) async =>
      rows(await request('GET', '/patients/me/appointments', cancel), (v) => v);

  Future<JsonMap> cancelDoctorAppointment(
    String id,
    String reason,
    Future<void> cancel,
  ) async => object(
    await request(
      'POST',
      '/appointments/doctors/$id/cancel',
      cancel,
      json: {'reason': reason.trim()},
    ),
  );
}
