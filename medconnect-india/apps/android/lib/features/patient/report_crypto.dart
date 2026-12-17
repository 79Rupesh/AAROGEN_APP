import 'dart:convert';
import 'dart:isolate';
import 'dart:math';
import 'dart:typed_data';

import 'package:cryptography/cryptography.dart';

import '../../core/api_client.dart';

const maxPrivateDocumentBytes = 16 * 1024 * 1024;
final _aes = AesGcm.with256bits();
final _x25519 = X25519();
final _hkdf = Hkdf(hmac: Hmac.sha256(), outputLength: 32);

String hexBytes(List<int> bytes) =>
    bytes.map((byte) => byte.toRadixString(16).padLeft(2, '0')).join();

Uint8List _hex(String input, int length) {
  if (input.length != length * 2 ||
      !RegExp(r'^[0-9a-fA-F]+$').hasMatch(input)) {
    throw const FormatException();
  }
  return Uint8List.fromList([
    for (var index = 0; index < input.length; index += 2)
      int.parse(input.substring(index, index + 2), radix: 16),
  ]);
}

Uint8List b64Bytes(String input, {int? length, int max = 128}) {
  if (input.length > ((max + 2) ~/ 3) * 4 ||
      !RegExp(r'^[A-Za-z0-9+/]+={0,2}$').hasMatch(input)) {
    throw const FormatException();
  }
  final decoded = base64Decode(input);
  final canonical = base64Encode(decoded);
  if (decoded.length > max ||
      (length != null && decoded.length != length) ||
      (input != canonical && input != canonical.replaceAll('=', ''))) {
    throw const FormatException();
  }
  return decoded;
}

SecretBox _box(Uint8List sealed, Uint8List iv) {
  if (sealed.length <= 16) throw const FormatException();
  return SecretBox(
    Uint8List.sublistView(sealed, 0, sealed.length - 16),
    nonce: iv,
    mac: Mac(Uint8List.sublistView(sealed, sealed.length - 16)),
  );
}

Future<String> publicKeyForSeed(Uint8List seed) async {
  if (seed.length != 32) throw const FormatException();
  final key = await _x25519.newKeyPairFromSeed(seed);
  try {
    return base64Encode((await key.extractPublicKey()).bytes);
  } finally {
    key.destroy();
  }
}

Future<Uint8List> _unwrap(JsonMap capsule, Uint8List seed) async {
  final remote = b64Bytes(
    field<String>(capsule, 'ephemeral_public_key'),
    length: 32,
  );
  final nonce = b64Bytes(field<String>(capsule, 'nonce'), length: 12);
  final encrypted = b64Bytes(
    field<String>(capsule, 'encrypted_dek'),
    length: 48,
  );
  final aad = optionalField<String>(capsule, 'aad_context') ?? '';
  final key = await _x25519.newKeyPairFromSeed(seed);
  SecretKey? shared, kek;
  try {
    shared = await _x25519.sharedSecretKey(
      keyPair: key,
      remotePublicKey: SimplePublicKey(remote, type: KeyPairType.x25519),
    );
    if ((await shared.extractBytes()).every((byte) => byte == 0)) {
      throw const FormatException();
    }
    kek = await _hkdf.deriveKey(
      secretKey: shared,
      nonce: List.filled(32, 0),
      info: utf8.encode('medconnect-dek-encapsulation'),
    );
    return Uint8List.fromList(
      await _aes.decrypt(
        _box(encrypted, nonce),
        secretKey: kek,
        aad: utf8.encode(aad),
      ),
    );
  } finally {
    key.destroy();
    shared?.destroy();
    kek?.destroy();
  }
}

/// Uses the signer identity and current report metadata from authenticated FastAPI.
Future<Uint8List> openVerifiedReport(
  JsonMap listed,
  JsonMap bundle,
  Uint8List seed, {
  ({String owner, String patient, String consent, JsonMap key})? doctor,
}) async {
  Uint8List? plaintext;
  Uint8List? dek;
  SecretKey? documentKey;
  try {
    if (field<String>(listed, 'report_id') !=
            field<String>(bundle, 'report_id') ||
        field<String>(listed, 'report_number') !=
            field<String>(bundle, 'report_number') ||
        (doctor == null && listed['has_patient_capsule'] != true) ||
        seed.length != 32 ||
        !{'FINAL', 'AMENDED'}.contains(listed['status'])) {
      throw const FormatException();
    }
    if ((listed['lifecycle'] != null &&
            listed['lifecycle'] != bundle['lifecycle']) ||
        (bundle['lifecycle'] != null &&
            !{'CURRENT', 'SUPERSEDED'}.contains(bundle['lifecycle']))) {
      throw const FormatException();
    }
    final digest = field<String>(bundle, 'content_sha256').toLowerCase();
    _hex(digest, 32);
    if (listed['content_sha256'] != null &&
        listed['content_sha256'] != digest) {
      throw const FormatException();
    }
    final status = bundle['signer_key_status'];
    final payload = field<String>(bundle, 'metadata_payload');
    if (payload.length > 4096 || status == 'REVOKED') {
      throw const FormatException();
    }
    final version = listed['version'] ?? bundle['report_version'];
    if (listed['version'] != null &&
        bundle['report_version'] != listed['version']) {
      throw const FormatException();
    }
    final capsule = object(
      bundle[doctor == null ? 'key_capsule' : 're_encrypted_key_capsule'],
    );
    if (doctor != null) {
      final key = doctor.key;
      final fingerprint = field<String>(key, 'key_fingerprint');
      final keyVersion = field<int>(key, 'key_version');
      final aad =
          'medconnect:v1:consent=${doctor.consent}:patient=${doctor.patient}:doctor=${doctor.owner}'
          ':report=${listed['report_id']}:dkey_ver=$keyVersion:dkey_fp=$fingerprint';
      if (bundle['decryption_allowed'] != true ||
          bundle['has_re_encrypted_capsule'] != true ||
          bundle['order_id'] != field<String>(listed, 'order_id') ||
          bundle['tenant_id'] != field<String>(listed, 'tenant_id') ||
          bundle['consent_id'] != doctor.consent ||
          listed['consent_id'] != doctor.consent ||
          !DateTime.parse(field<String>(listed, 'consent_expires_at'))
              .isAfter(DateTime.now()) ||
          key['status'] != 'ACTIVE' ||
          status != 'ACTIVE' ||
          listed['version'] == null ||
          listed['content_sha256'] != digest ||
          await publicKeyForSeed(seed) != key['public_key_b64'] ||
          capsule['doctor_key_id'] != field<String>(key, 'id') ||
          capsule['doctor_key_version'] != keyVersion ||
          capsule['doctor_key_fingerprint'] != fingerprint ||
          capsule['aad_context'] != aad) {
        throw const FormatException();
      }
    }
    if (payload.startsWith('aarogen-report:')) {
      final recipient = doctor == null
          ? await publicKeyForSeed(seed)
          : field<String>(bundle, 'patient_public_key');
      b64Bytes(recipient, length: 32);
      final order = field<String>(listed, 'order_id');
      final tenant = field<String>(listed, 'tenant_id');
      final expected = 'aarogen-report:v1:$tenant:$order:$recipient:$digest';
      final amendment =
          payload.startsWith('$expected:amends:') &&
          RegExp(r'^[a-f0-9-]{36}:[a-f0-9]{64}$')
              .hasMatch(payload.substring(expected.length + 8));
      if (status != 'ACTIVE') throw const FormatException();
      if (payload.startsWith('aarogen-report:v2:') ||
          listed['issuance'] != null ||
          bundle['issuance'] != null) {
        final meta = object(bundle['issuance']);
        final item = object(listed['issuance']);
        const keys = [
          'id',
          'number',
          'source',
          'key',
          'site',
          'challenge',
          'issued',
          'context',
        ];
        if (version is! int ||
            version < 2 ||
            meta['number'] != version ||
            meta['id'] != listed['report_id'] ||
            bundle['order_id'] != order ||
            bundle['tenant_id'] != tenant ||
            keys.any((k) => meta[k] == null || meta[k] != item[k]) ||
            payload !=
                [
                  'aarogen-report',
                  'v2',
                  tenant,
                  order,
                  recipient,
                  digest,
                  for (final key in keys) meta[key],
                ].join(':')) {
          throw const FormatException();
        }
      } else if (version == 1
          ? payload != expected
          : version is! int || version < 2 || !amendment) {
        throw const FormatException();
      }
    } else {
      final reportNumber = field<String>(bundle, 'report_number');
      if (version is! int ||
          version < 1 ||
          !payload.startsWith('$reportNumber:v$version:') ||
          !payload.endsWith(':$digest')) {
        throw const FormatException();
      }
    }
    final signatureText = field<String>(bundle, 'signature_ed25519');
    final signature = signatureText.length == 128
        ? _hex(signatureText, 64)
        : b64Bytes(signatureText, length: 64);
    final signer = SimplePublicKey(
      _hex(field<String>(bundle, 'signer_public_key_hex'), 32),
      type: KeyPairType.ed25519,
    );
    if (!await Ed25519().verify(
      utf8.encode(payload),
      signature: Signature(signature, publicKey: signer),
    )) {
      throw const FormatException();
    }
    dek = await _unwrap(capsule, seed);
    if (dek.length != 32) throw const FormatException();
    documentKey = SecretKeyData(dek);
    final encrypted = b64Bytes(
      field<String>(bundle, 'ciphertext'),
      max: maxPrivateDocumentBytes + 16,
    );
    final nonce = b64Bytes(field<String>(bundle, 'nonce'), length: 12);
    plaintext = Uint8List.fromList(
      await _aes.decrypt(_box(encrypted, nonce), secretKey: documentKey),
    );
    if (plaintext.length < 5 ||
        ascii.decode(plaintext.sublist(0, 5), allowInvalid: true) != '%PDF-' ||
        hexBytes((await Sha256().hash(plaintext)).bytes) != digest) {
      throw const FormatException();
    }
    final verified = plaintext;
    plaintext = null;
    return verified;
  } catch (_) {
    throw const ApiFailure(ApiProblem.invalidResponse);
  } finally {
    documentKey?.destroy();
    if (dek != null) dek.fillRange(0, dek.length, 0);
    if (plaintext != null) plaintext.fillRange(0, plaintext.length, 0);
  }
}

final class PatientKeyEnvelope {
  PatientKeyEnvelope.fromJson(JsonMap value)
    : iterations = field<int>(value, 'iterations'),
      salt = b64Bytes(field<String>(value, 'salt'), length: 16),
      iv = b64Bytes(field<String>(value, 'iv'), length: 12),
      ciphertext = b64Bytes(field<String>(value, 'ciphertext'), length: 48),
      publicKey = base64Encode(
        b64Bytes(field<String>(value, 'publicKey'), length: 32),
      ),
      created = field<String>(value, 'created_at') {
    if (value['version'] != '1.0' ||
        value['kdf'] != 'PBKDF2-HMAC-SHA256' ||
        iterations < 100000 ||
        iterations > 2000000 ||
        DateTime.tryParse(created) == null) {
      throw const FormatException();
    }
  }

  factory PatientKeyEnvelope.parse(String raw) {
    if (raw.length > 8192) throw const FormatException();
    return PatientKeyEnvelope.fromJson(object(jsonDecode(raw)));
  }

  final int iterations;
  final Uint8List salt, iv, ciphertext;
  final String publicKey, created;

  String serialize() => jsonEncode({
    'version': '1.0',
    'kdf': 'PBKDF2-HMAC-SHA256',
    'iterations': iterations,
    'salt': base64Encode(salt),
    'iv': base64Encode(iv),
    'ciphertext': base64Encode(ciphertext),
    'publicKey': publicKey,
    'created_at': created,
  });

  Future<Uint8List> unlock(String passphrase, String registeredKey) {
    if (passphrase.isEmpty ||
        passphrase.length > 512 ||
        publicKey != base64Encode(b64Bytes(registeredKey, length: 32))) {
      throw const FormatException();
    }
    return Isolate.run(() => _unlock(passphrase));
  }

  Future<Uint8List> _unlock(String passphrase) async {
    final key = await _passwordKey(passphrase, salt, iterations);
    Uint8List? seed;
    try {
      seed = Uint8List.fromList(
        await _aes.decrypt(_box(ciphertext, iv), secretKey: key),
      );
      if (await publicKeyForSeed(seed) != publicKey) {
        throw const FormatException();
      }
      final result = seed;
      seed = null;
      return result;
    } finally {
      key.destroy();
      if (seed != null) seed.fillRange(0, seed.length, 0);
    }
  }

  static Future<PatientKeyEnvelope> create(String passphrase) {
    if (passphrase.length < 8 || passphrase.length > 512) {
      throw const FormatException();
    }
    return Isolate.run(() async {
      final seed = _randomBytes(32);
      final salt = _randomBytes(16);
      final key = await _passwordKey(passphrase, salt, 600000);
      try {
        final box = await _aes.encrypt(seed, secretKey: key);
        return PatientKeyEnvelope.fromJson({
          'version': '1.0',
          'kdf': 'PBKDF2-HMAC-SHA256',
          'iterations': 600000,
          'salt': base64Encode(salt),
          'iv': base64Encode(box.nonce),
          'ciphertext': base64Encode([...box.cipherText, ...box.mac.bytes]),
          'created_at': DateTime.now().toUtc().toIso8601String(),
          'publicKey': await publicKeyForSeed(seed),
        });
      } finally {
        key.destroy();
        seed.fillRange(0, seed.length, 0);
      }
    });
  }

  static Uint8List _randomBytes(int count) {
    final random = Random.secure();
    return Uint8List.fromList(List.generate(count, (_) => random.nextInt(256)));
  }

  static Future<SecretKey> _passwordKey(
    String passphrase,
    Uint8List salt,
    int iterations,
  ) async {
    final password = SecretKeyData(utf8.encode(passphrase));
    try {
      return await Pbkdf2(
        macAlgorithm: Hmac.sha256(),
        iterations: iterations,
        bits: 256,
      ).deriveKey(secretKey: password, nonce: salt);
    } finally {
      password.destroy();
    }
  }
}
