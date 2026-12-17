import 'dart:convert';
import 'dart:typed_data';

import 'package:cryptography/cryptography.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../../core/api_client.dart';
import '../patient/patient_repository.dart';
import '../patient/report_crypto.dart';
import 'doctor_repository.dart';

/// Only encrypted browser-compatible envelopes are persisted. The local slot is
/// distinct from the patient slot even when a person holds both roles.
final class DoctorVault {
  DoctorVault(this.repo, this.owner);
  final DoctorRepository repo;
  final String owner;
  static const _store = FlutterSecureStorage();
  String get _slot {
    final config = repo.session.service.api.config;
    return 'aarogen.doctor.${config.environment.name}.${config.apiBase.origin}.$owner';
  }

  Uint8List? _seed;
  int _generation = 0;
  bool get unlocked => _seed != null;
  void lock() {
    _generation++;
    final seed = _seed;
    _seed = null;
    seed?.fillRange(0, seed.length, 0);
    final s = _signingSeed;
    _signingSeed = null;
    _signingKeyId = null;
    s?.fillRange(0, s.length, 0);
  }

  Future<JsonMap?> _registration() async {
    final me = await repo.profile();
    if (me['user_id'] != owner) throw const ApiFailure(ApiProblem.forbidden);
    return me['encryption_key'] == null ? null : object(me['encryption_key']);
  }

  void _check(int generation) {
    repo.guard();
    if (generation != _generation) throw const ApiFailure(ApiProblem.cancelled);
  }

  Future<String> export() async {
    final generation = _generation;
    final registered = await _registration();
    final envelope = PatientKeyEnvelope.parse(
      await _store.read(key: _slot) ?? '',
    );
    _check(generation);
    if (registered?['public_key_b64'] != envelope.publicKey ||
        registered?['status'] != 'ACTIVE') {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    return envelope.serialize();
  }

  Future<void> unlock(
    String passphrase, {
    String? backup,
    bool enroll = false,
  }) async {
    lock();
    final generation = _generation;
    final registration = await _registration();
    final raw = await _store.read(key: _slot);
    _check(generation);
    if (enroll != (registration == null) ||
        (enroll && backup != null) ||
        (registration != null && registration['status'] != 'ACTIVE')) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    final envelope = backup != null
        ? PatientKeyEnvelope.parse(backup)
        : raw != null
        ? PatientKeyEnvelope.parse(raw)
        : enroll
        ? await PatientKeyEnvelope.create(passphrase)
        : throw const ApiFailure(ApiProblem.storage);
    if (raw != null &&
        PatientKeyEnvelope.parse(raw).publicKey != envelope.publicKey) {
      throw const ApiFailure(ApiProblem.conflict);
    }
    final seed = await envelope.unlock(
      passphrase,
      registration == null
          ? envelope.publicKey
          : field<String>(registration, 'public_key_b64'),
    );
    try {
      _check(generation);
      if (enroll) {
        // Preserve the encrypted candidate if the response is lost. A retry
        // proves the same key and never requests an implicit rotation.
        if (raw == null) {
          await _store.write(key: _slot, value: envelope.serialize());
        }
        _check(generation);
        final challenge = await repo.post('/doctors/encryption-key/challenge', {
          'public_key_b64': envelope.publicKey,
        });
        final proof = await _proof(seed, envelope.publicKey, challenge);
        _check(generation);
        final key = await repo.post('/doctors/encryption-key', {
          'public_key_b64': envelope.publicKey,
          'challenge_id': resourceId(challenge, 'challenge_id'),
          'create_only': true,
          'pop_mac_b64': proof,
        });
        if (key['public_key_b64'] != envelope.publicKey ||
            key['status'] != 'ACTIVE') {
          throw const ApiFailure(ApiProblem.invalidResponse);
        }
      } else if (backup != null) {
        await _store.write(key: _slot, value: envelope.serialize());
      }
      _check(generation);
      _seed = Uint8List.fromList(seed);
    } finally {
      seed.fillRange(0, seed.length, 0);
    }
  }

  Future<String> _proof(
    Uint8List seed,
    String publicKey,
    JsonMap challenge,
  ) async {
    final x = X25519();
    final key = await x.newKeyPairFromSeed(seed);
    SecretKey? shared, derived;
    try {
      final nonce = field<String>(challenge, 'challenge_nonce_b64');
      shared = await x.sharedSecretKey(
        keyPair: key,
        remotePublicKey: SimplePublicKey(
          b64Bytes(
            field<String>(challenge, 'server_ephemeral_public_key_b64'),
            length: 32,
          ),
          type: KeyPairType.x25519,
        ),
      );
      if ((await shared.extractBytes()).every((b) => b == 0)) {
        throw const FormatException();
      }
      derived = await Hkdf(hmac: Hmac.sha256(), outputLength: 32).deriveKey(
        secretKey: shared,
        nonce: b64Bytes(nonce),
        info: utf8.encode('medconnect-doctor-key-pop'),
      );
      return base64Encode(
        (await Hmac.sha256().calculateMac(
          utf8.encode('enroll:$owner:$publicKey:$nonce'),
          secretKey: derived,
        )).bytes,
      );
    } finally {
      key.destroy();
      shared?.destroy();
      derived?.destroy();
    }
  }

  Future<Uint8List> open(JsonMap grant, JsonMap report) async {
    final generation = _generation;
    final key = await _registration();
    if (key == null || !unlocked) throw const ApiFailure(ApiProblem.forbidden);
    final consent = resourceId(grant, 'consent_id');
    final bundle = object(
      await repo.call(
        '/doctors/reports/${resourceId(report, "report_id")}/capsule',
        query: {'consent_id': consent},
      ),
    );
    _check(generation);
    final pdf = await openVerifiedReport(
      report,
      bundle,
      _seed!,
      doctor: (
        owner: owner,
        patient: resourceId(grant, 'global_patient_id'),
        consent: consent,
        key: key,
      ),
    );
    try {
      await repo.confirm(grant);
      _check(generation);
      return pdf;
    } catch (_) {
      pdf.fillRange(0, pdf.length, 0);
      rethrow;
    }
  }

  // CLINICAL-004: Separate Ed25519 signing keypair (never reused from X25519 encryption key)
  Uint8List? _signingSeed;
  String? _signingKeyId;
  bool get hasSigningKey => _signingSeed != null && _signingKeyId != null;

  String get _signingSlot => '$_slot.ed25519';

  Future<void> lockSigningKey() async {
    final s = _signingSeed;
    _signingSeed = null;
    _signingKeyId = null;
    s?.fillRange(0, s.length, 0);
  }

  Future<JsonMap> enrollOrLoadSigningKey() async {
    repo.guard();
    final existingKeys = await repo.signingKeys();
    final active = existingKeys.cast<JsonMap?>().firstWhere(
      (k) => k?['status'] == 'ACTIVE',
      orElse: () => null,
    );
    final storedHex = await _store.read(key: _signingSlot);
    if (active != null && storedHex != null && storedHex.length == 64) {
      final seed = Uint8List.fromList([
        for (int i = 0; i < 64; i += 2)
          int.parse(storedHex.substring(i, i + 2), radix: 16),
      ]);
      final kp = await Ed25519().newKeyPairFromSeed(seed);
      final pub = await kp.extractPublicKey();
      final pubHex = pub.bytes
          .map((b) => b.toRadixString(16).padLeft(2, '0'))
          .join();
      if (pubHex == active['public_key_hex']) {
        _signingSeed = seed;
        _signingKeyId = active['id'].toString();
        return active;
      }
      seed.fillRange(0, seed.length, 0);
    }

    if (active != null) throw const ApiFailure(ApiProblem.forbidden);
    // Generate fresh Ed25519 keypair and enroll with PoP
    final kp = await Ed25519().newKeyPair();
    final seedBytes = Uint8List.fromList(await kp.extractPrivateKeyBytes());
    final pub = await kp.extractPublicKey();
    final pubHex = pub.bytes
        .map((b) => b.toRadixString(16).padLeft(2, '0'))
        .join();
    final challenge = await repo.signingKeyChallenge(pubHex);
    final token = challenge['challenge_token'].toString();
    final sig = await Ed25519().sign(utf8.encode(token), keyPair: kp);
    final popB64 = base64Encode(sig.bytes);
    final enrolled = await repo.enrollSigningKey(pubHex, token, popB64);
    final seedHex = seedBytes
        .map((b) => b.toRadixString(16).padLeft(2, '0'))
        .join();
    await _store.write(key: _signingSlot, value: seedHex);
    _signingSeed = seedBytes;
    _signingKeyId = enrolled['id'].toString();
    return enrolled;
  }

  Future<({String signingKeyId, String signatureB64})> signPrescriptionPayload(
    String canonicalPayload,
  ) async {
    repo.guard();
    if (_signingSeed == null || _signingKeyId == null) {
      await enrollOrLoadSigningKey();
    }
    final kp = await Ed25519().newKeyPairFromSeed(_signingSeed!);
    final sig = await Ed25519().sign(
      utf8.encode(canonicalPayload),
      keyPair: kp,
    );
    return (
      signingKeyId: _signingKeyId!,
      signatureB64: base64Encode(sig.bytes),
    );
  }
}
