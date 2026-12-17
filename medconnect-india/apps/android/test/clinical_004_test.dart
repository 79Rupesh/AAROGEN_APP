import 'dart:convert';

import 'package:cryptography/cryptography.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/doctor_strings.dart';

void main() {
  test('CLINICAL-004 Ed25519 canonical prescription signing & verification', () async {
    final ed = Ed25519();
    final kp = await ed.newKeyPair();
    final pub = await kp.extractPublicKey();
    const canonical =
        'RX|RX-20261212-ABC123|v1|0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef|doc1|pat1';
    final sig = await ed.sign(utf8.encode(canonical), keyPair: kp);
    final ok = await ed.verify(
      utf8.encode(canonical),
      signature: Signature(sig.bytes, publicKey: pub),
    );
    expect(ok, isTrue);

    final tampered = await ed.verify(
      utf8.encode('${canonical}_tampered'),
      signature: Signature(sig.bytes, publicKey: pub),
    );
    expect(tampered, isFalse);
  });

  test('CLINICAL-004 Hindi doctor localization keys exist', () {
    expect(doctorHindi['Consultations & drafts'], isNotEmpty);
    expect(doctorHindi['Digital prescription draft'], isNotEmpty);
    expect(doctorHindi['Publish availability slot'], isNotEmpty);
    expect(doctorHindi['Finalize consultation'], isNotEmpty);
  });
}
