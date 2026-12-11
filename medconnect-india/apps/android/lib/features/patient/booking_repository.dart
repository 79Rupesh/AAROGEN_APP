import 'dart:math';

import '../../core/api_client.dart';
import 'patient_repository.dart';

String bookingRequestId() {
  final random = Random.secure();
  final bytes = List.generate(16, (_) => random.nextInt(256));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  final parts = bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
  return [
    parts.substring(0, 8),
    parts.substring(8, 12),
    parts.substring(12, 16),
    parts.substring(16, 20),
    parts.substring(20),
  ].join('-');
}

String apiDay(DateTime value) => value.toIso8601String().split('T').first;

final class BookingRepository {
  const BookingRepository(this.patient);

  static const _base = '/lab-booking';
  final PatientRepository patient;

  String _site(JsonMap row) =>
      '$_base/labs/${resourceId(row, 'lab')}/branches/${resourceId(row, 'site')}';

  Future<List<JsonMap>> directory(
    String search,
    Future<void> cancel, {
    int offset = 0,
  }) => patient.list(
    '$_base/directory',
    cancel,
    booking: true,
    query: {'q': search.trim(), 'offset': '$offset', 'limit': '25'},
  );

  Future<List<JsonMap>> bookings(Future<void> cancel, {int offset = 0}) =>
      patient.list(
        '$_base/me',
        cancel,
        booking: true,
        query: {'offset': '$offset'},
      );

  Future<List<JsonMap>> notifications(Future<void> cancel, {int offset = 0}) =>
      patient.list(
        '$_base/me/notifications',
        cancel,
        booking: true,
        query: {'offset': '$offset'},
      );

  Future<List<JsonMap>> catalog(
    JsonMap site,
    String day,
    Future<void> cancel,
  ) => patient.list(
    '${_site(site)}/catalog',
    cancel,
    booking: true,
    query: {'day': day},
  );

  JsonMap selection(List<String> codes, String? pin) => {
    'codes': codes,
    'method': pin == null ? 'BRANCH' : 'HOME',
    'pin': pin,
  };

  Future<JsonMap> quote(
    JsonMap site,
    JsonMap choice,
    String day,
    Future<void> cancel,
  ) async => object(
    await patient.request(
      'POST',
      '${_site(site)}/availability',
      cancel,
      json: {...choice, 'day': day},
      readOnly: true,
      booking: true,
    ),
  );

  Future<JsonMap> reserve(
    JsonMap site,
    JsonMap body,
    Future<void> cancel,
  ) async => object(
    await patient.request(
      'POST',
      '${_site(site)}/bookings',
      cancel,
      json: body,
      booking: true,
    ),
  );

  Future<JsonMap> change(
    JsonMap booking,
    String reason,
    Future<void> cancel, {
    String? slot,
  }) async {
    final action = slot == null ? 'cancel' : 'reschedule';
    return object(
      await patient.request(
        'POST',
        '${_site(booking)}/bookings/${resourceId(booking, 'id')}/$action',
        cancel,
        json: {'reason': reason, 'starts': ?slot},
        booking: true,
      ),
    );
  }
}
