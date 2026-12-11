import 'dart:convert';
import 'dart:typed_data';

import 'package:cryptography/cryptography.dart';

import '../../core/api_client.dart';
import 'patient_repository.dart';

const documentSizeLimit = 10 * 1024 * 1024;

final class PreparedDocument {
  PreparedDocument._(
    this.patient,
    this.idempotencyKey,
    this.digest,
    this._body,
  );

  final String patient;
  final String idempotencyKey;
  final String digest;
  final JsonMap _body;

  static Future<PreparedDocument> fromBytes(
    String patient,
    String title,
    String mime,
    Uint8List bytes,
  ) async {
    final normalized = title.trim();
    if (normalized.length < 2 ||
        normalized.length > 255 ||
        bytes.length > documentSizeLimit ||
        !_matchesMime(mime, bytes)) {
      throw const ApiFailure(ApiProblem.validation);
    }
    final digest = _hex((await Sha256().hash(bytes)).bytes);
    final fingerprint = Uint8List.fromList(
      (await Sha256().hash(
        utf8.encode(
          jsonEncode([
            'aarogen-phr-upload-v1',
            patient,
            normalized,
            mime,
            digest,
          ]),
        ),
      )).bytes.take(16).toList(),
    );
    // Scope retries to the same owner, exact title, MIME and bytes, including
    // after the screen closes. The backend remains responsible for deduplication.
    fingerprint[6] = (fingerprint[6] & 0x0f) | 0x80;
    fingerprint[8] = (fingerprint[8] & 0x3f) | 0x80;
    final hex = _hex(fingerprint);
    final key =
        '${hex.substring(0, 8)}-${hex.substring(8, 12)}-'
        '${hex.substring(12, 16)}-${hex.substring(16, 20)}-${hex.substring(20)}';
    return PreparedDocument._(patient, key, digest, {
      'title': normalized,
      'content_type': mime,
      'file_base64': base64Encode(bytes),
    });
  }

  static String _hex(List<int> bytes) =>
      bytes.map((byte) => byte.toRadixString(16).padLeft(2, '0')).join();

  static bool _matchesMime(String mime, Uint8List bytes) {
    final prefix = switch (mime) {
      'application/pdf' => const [37, 80, 68, 70, 45],
      'image/jpeg' => const [255, 216, 255],
      'image/png' => const [137, 80, 78, 71, 13, 10, 26, 10],
      _ => const <int>[],
    };
    if (prefix.isEmpty || bytes.length <= prefix.length) return false;
    for (var i = 0; i < prefix.length; i++) {
      if (bytes[i] != prefix[i]) return false;
    }
    return true;
  }
}

final class DocumentRepository {
  const DocumentRepository(this.patient);
  final PatientRepository patient;

  String selectionOwner(String id) {
    final session = patient.session;
    return '${session.service.api.config.apiBase.origin}:$id:${session.interactionEpoch}';
  }

  static String _path(String owner) => '/phr/patients/$owner/documents';

  Future<String> owner(Future<void> cancel) async {
    final user = object(await patient.request('GET', '/auth/me', cancel));
    if (user['global_patient_id'] == null) {
      throw const ApiFailure(ApiProblem.notFound);
    }
    return resourceId(user, 'global_patient_id');
  }

  Future<List<JsonMap>> list(Future<void> cancel, {int offset = 0}) async {
    final id = await owner(cancel);
    return rows(
      await patient.session.request(
        'GET',
        _path(id),
        cancel: cancel,
        phr: true,
        query: {'offset': '$offset'},
      ),
      (row) => row,
    );
  }

  Future<JsonMap> upload(PreparedDocument document, Future<void> cancel) async {
    final id = await owner(cancel);
    if (id != document.patient) throw const ApiFailure(ApiProblem.forbidden);
    final receipt = object(
      await patient.session.request(
        'POST',
        '${_path(id)}/upload',
        cancel: cancel,
        phr: true,
        idempotencyKey: document.idempotencyKey,
        json: document._body,
      ),
    );
    resourceId(receipt, 'document_id');
    if (field<String>(receipt, 'sha256_digest') != document.digest ||
        field<String>(receipt, 'scan_status').isEmpty) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
    return receipt;
  }

  Future<PrivateDocument> download(JsonMap row, Future<void> cancel) async {
    final id = await owner(cancel);
    final path = '${_path(id)}/${resourceId(row, 'document_id')}';
    final grant = object(
      await patient.session.request(
        'POST',
        '$path/download-authorization',
        cancel: cancel,
        phr: true,
      ),
    );
    final token = field<String>(grant, 'token');
    if (token.isEmpty || token.length > 4096) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
    final file = await patient.session.request(
      'GET',
      '$path/download',
      cancel: cancel,
      phr: true,
      documentGrant: token,
    );
    if (file is! PrivateDocument) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
    if (file.contentType != row['content_type'] ||
        file.bytes.length > documentSizeLimit ||
        !PreparedDocument._matchesMime(file.contentType, file.bytes)) {
      file.bytes.fillRange(0, file.bytes.length, 0);
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
    return file;
  }
}
