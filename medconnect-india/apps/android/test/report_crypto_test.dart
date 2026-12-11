import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:cryptography/cryptography.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/patient/report_crypto.dart';

void main() {
  final fixture = object(
    jsonDecode(
      File('test/fixtures/android003_test_only_report.json').readAsStringSync(),
    ),
  );
  final listed = object(fixture['listed']);
  final bundle = object(fixture['bundle']);
  Uint8List seed() => base64Decode(field<String>(fixture, 'seed'));
  final denied = throwsA(
    isA<ApiFailure>().having(
      (failure) => failure.problem,
      'problem',
      ApiProblem.invalidResponse,
    ),
  );

  test(
    'opens a TEST ONLY report produced with the actual Python crypto helpers',
    () async {
      final privateSeed = seed();
      final pdf = await openVerifiedReport(listed, bundle, privateSeed);
      try {
        expect(ascii.decode(pdf.take(5).toList()), '%PDF-');
        expect(
          hexBytes((await Sha256().hash(pdf)).bytes),
          bundle['content_sha256'],
        );
      } finally {
        pdf.fillRange(0, pdf.length, 0);
        privateSeed.fillRange(0, privateSeed.length, 0);
      }
    },
  );

  test('fails closed for another recipient, a tampered record, revoked signer and wrong report version', () async {
    final privateSeed = seed();
    final wrongSeed = Uint8List.fromList(List.filled(32, 7));
    final signature = field<String>(bundle, 'signature_ed25519');
    final ciphertext = b64Bytes(
      field<String>(bundle, 'ciphertext'),
      max: maxPrivateDocumentBytes,
    );
    ciphertext[8] ^= 2;
    try {
      await expectLater(openVerifiedReport(listed, bundle, wrongSeed), denied);
      for (final (field, value) in <(String, Object)>[
        ('report_version', 2),
        ('signer_key_status', 'REVOKED'),
        ('report_id', 'unrelated'),
        ('nonce', 'invalid'),
        ('ciphertext', base64Encode(ciphertext)),
        (
          'signature_ed25519',
          '${signature[0] == 'A' ? 'B' : 'A'}${signature.substring(1)}',
        ),
        ('content_sha256', List.filled(64, '0').join()),
      ]) {
        await expectLater(
          openVerifiedReport(listed, {...bundle, field: value}, privateSeed),
          denied,
        );
      }
    } finally {
      privateSeed.fillRange(0, privateSeed.length, 0);
      wrongSeed.fillRange(0, wrongSeed.length, 0);
    }
  });
}
