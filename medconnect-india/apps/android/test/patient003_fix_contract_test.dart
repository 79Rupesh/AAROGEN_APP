import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/lab/health_card_scanner.dart';
import 'package:health/features/patient/document_repository.dart';

void main() {
  test('explicit environment rejects absent origins and unintended credential forwarding', () {
    expect(
      () => AppConfig.parse(environment: 'emulator', api: '', debug: true),
      throwsFormatException,
    );
    final emulator = AppConfig.parse(
      environment: 'emulator',
      api: 'http://10.0.2.2:8000',
      phr: 'http://10.0.2.2:8002',
      debug: true,
    );
    expect(emulator.endpoint('/auth/me').host, '10.0.2.2');
    expect(
      emulator.endpoint('/phr/patients/fixture/documents', phr: true).port,
      8002,
    );
    final staging = AppConfig.parse(
      environment: 'staging',
      api: 'https://staging.example.test',
      debug: false,
    );
    expect(staging.endpoint('/auth/me').scheme, 'https');
    expect(
      () => AppConfig.parse(
        environment: 'staging',
        api: 'http://10.0.2.2:8000',
        debug: true,
      ),
      throwsFormatException,
    );
    expect(
      () => AppConfig.parse(
        environment: 'sandbox',
        api: 'https://device.example.test',
        phr: 'http://127.0.0.1:8002',
        debug: true,
      ),
      throwsFormatException,
    );
    expect(
      () => AppConfig.parse(
        environment: 'sandbox',
        api: 'https://device.example.test',
        phr: 'https://other.example.test',
        debug: true,
      ),
      throwsFormatException,
    );
  });

  test('native QR decoding only accepts the existing opaque card envelope', () {
    final card = <String, Object>{
      'v': 1,
      'type': 'MEDCONNECT_PATIENT_CARD',
      'issuer': 'MedConnect India National Network',
      'pid': '00000000001230',
    };
    expect(scannedHealthId(jsonEncode(card)), '00000000001230');
    expect(
      scannedHealthId(
        jsonEncode({...card, 'pid': 'MC-P-22222-22222-22222-22222-222222-2'}),
      ),
      'MC-P-22222-22222-22222-22222-222222-2',
    );
    for (final raw in [
      '00000000001230',
      jsonEncode({...card, 'v': 2}),
      jsonEncode({...card, 'issuer': 'unexpected'}),
      jsonEncode({...card, 'token': 'TEST ONLY'}),
      jsonEncode({...card, 'pid': 'MC-P-28INVALID'}),
    ]) {
      expect(() => scannedHealthId(raw), throwsA(isA<ApiFailure>()));
    }
  });

  test(
    'document retry identity is stable across re-selection and owner scoped',
    () async {
      final bytes = Uint8List.fromList(utf8.encode('%PDF-1.7 TEST ONLY'));
      final a = await PreparedDocument.fromBytes(
        'owner-a',
        'Test title',
        'application/pdf',
        bytes,
      );
      final retry = await PreparedDocument.fromBytes(
        'owner-a',
        ' Test title ',
        'application/pdf',
        bytes,
      );
      final b = await PreparedDocument.fromBytes(
        'owner-b',
        'Test title',
        'application/pdf',
        bytes,
      );
      final renamed = await PreparedDocument.fromBytes(
        'owner-a',
        'New title',
        'application/pdf',
        bytes,
      );
      expect(a.idempotencyKey, retry.idempotencyKey);
      expect(a.idempotencyKey, isNot(b.idempotencyKey));
      expect(a.idempotencyKey, isNot(renamed.idempotencyKey));
      await expectLater(
        PreparedDocument.fromBytes('owner-a', 'Test title', 'image/png', bytes),
        throwsA(isA<ApiFailure>()),
      );
      await expectLater(
        PreparedDocument.fromBytes(
          'owner-a',
          'Test title',
          'application/pdf',
          Uint8List(documentSizeLimit + 1),
        ),
        throwsA(isA<ApiFailure>()),
      );
    },
  );
}
