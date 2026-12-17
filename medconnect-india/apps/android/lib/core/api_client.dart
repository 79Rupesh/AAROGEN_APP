import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import '../app/configuration.dart';

enum ApiProblem {
  network,
  timeout,
  invalidResponse,
  unauthorized,
  sessionExpired,
  forbidden,
  notFound,
  conflict,
  validation,
  throttled,
  unavailable,
  cancelled,
  storage,
  verificationInvalid,
  verificationExpired,
  verificationAttempts,
  verificationCooldown,
  deliveryUnconfirmed,
}

final class ApiFailure implements Exception {
  const ApiFailure(this.problem, {this.retryAfter});
  final ApiProblem problem;
  final Duration? retryAfter;
  // Deliberately excludes endpoint, credentials and response payload.
  @override
  String toString() => 'AAROGEN request failed (${problem.name})';
}

typedef JsonMap = Map<String, Object?>;
typedef PrivateDocument = ({String contentType, Uint8List bytes});

final class ApiClient {
  ApiClient(
    this.config,
    this.client, {
    this.timeout = const Duration(seconds: 15),
  });

  final AppConfig config;
  final http.Client client;
  final Duration timeout;

  Future<Object?> request(
    String method,
    String path, {
    JsonMap? json,
    String? accessToken,
    Future<void>? cancel,
    Map<String, String>? query,
    bool booking = false,
    bool phr = false,
    String? idempotencyKey,
    String? documentGrant,
  }) async {
    final abort = Completer<void>();
    if (cancel != null) {
      unawaited(
        cancel.then((_) {
          if (!abort.isCompleted) abort.complete();
        }),
      );
    }
    try {
      final req =
          http.AbortableRequest(
              method,
              config.endpoint(path, query: query, booking: booking, phr: phr),
              abortTrigger: abort.future,
            )
            ..followRedirects = false
            // Local ADB tunnels can outlive the development server's idle
            // connection during key derivation. Never replay a clinical write.
            ..persistentConnection = config.apiBase.scheme == 'https'
            ..headers['Accept'] = documentGrant == null
                ? 'application/json'
                : 'application/pdf, image/jpeg, image/png'
            ..headers['Cache-Control'] = 'no-store';
      if ((idempotencyKey != null || documentGrant != null) && !phr) {
        throw const ApiFailure(ApiProblem.validation);
      }
      if (idempotencyKey != null) {
        req.headers['Idempotency-Key'] = idempotencyKey;
      }
      if (documentGrant != null) {
        req.headers['X-Document-Token'] = documentGrant;
      }
      if (accessToken != null) {
        req.headers['Authorization'] = 'Bearer $accessToken';
      }
      if (json != null) {
        req.headers['Content-Type'] = 'application/json';
        req.body = jsonEncode(json);
      }
      final response = await client
          .send(req)
          .then(_boundedResponse)
          .timeout(
            timeout,
            onTimeout: () {
              if (!abort.isCompleted) abort.complete();
              throw const ApiFailure(ApiProblem.timeout);
            },
          );
      if (response.statusCode >= 200 && response.statusCode < 300) {
        if (response.statusCode == 204 || response.bodyBytes.isEmpty) {
          return null;
        }
        final contentType = (response.headers['content-type'] ?? '')
            .split(';')
            .first
            .trim();
        if (documentGrant != null) {
          if (!{
                'application/pdf',
                'image/jpeg',
                'image/png',
              }.contains(contentType) ||
              response.bodyBytes.length > 10 * 1024 * 1024) {
            throw const ApiFailure(ApiProblem.invalidResponse);
          }
          return (
            contentType: contentType,
            bytes: Uint8List.fromList(response.bodyBytes),
          );
        }
        if (!contentType.contains('application/json')) {
          throw const ApiFailure(ApiProblem.invalidResponse);
        }
        return jsonDecode(utf8.decode(response.bodyBytes));
      }
      final seconds = int.tryParse(response.headers['retry-after'] ?? '');
      final code = response.headers['x-aarogen-error-code'];
      throw ApiFailure(
        switch ((response.statusCode, code)) {
          (400, 'OTP_INVALID') => ApiProblem.verificationInvalid,
          (400, 'OTP_EXPIRED') => ApiProblem.verificationExpired,
          (400, 'OTP_ATTEMPTS') => ApiProblem.verificationAttempts,
          (429, 'OTP_COOLDOWN') => ApiProblem.verificationCooldown,
          (503, 'OTP_DELIVERY_UNCONFIRMED') => ApiProblem.deliveryUnconfirmed,
          (401, _) => ApiProblem.unauthorized,
          (403, _) => ApiProblem.forbidden,
          (404, _) => ApiProblem.notFound,
          (409, _) => ApiProblem.conflict,
          (400 || 413 || 422, _) => ApiProblem.validation,
          (429, _) => ApiProblem.throttled,
          (>= 500, _) => ApiProblem.unavailable,
          _ => ApiProblem.invalidResponse,
        },
        retryAfter: seconds != null && seconds > 0 && seconds <= 3600
            ? Duration(seconds: seconds)
            : null,
      );
    } on http.RequestAbortedException {
      throw const ApiFailure(ApiProblem.cancelled);
    } on http.ClientException {
      throw const ApiFailure(ApiProblem.network);
    } on FormatException {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
  }

  Future<http.Response> _boundedResponse(http.StreamedResponse streamed) async {
    const limit = 24 * 1024 * 1024;
    final buffer = BytesBuilder(copy: false);
    await for (final chunk in streamed.stream) {
      if (buffer.length + chunk.length > limit) {
        throw const ApiFailure(ApiProblem.invalidResponse);
      }
      buffer.add(chunk);
    }
    return http.Response.bytes(
      buffer.takeBytes(),
      streamed.statusCode,
      headers: streamed.headers,
    );
  }

  void close() => client.close();
}

JsonMap object(Object? value) {
  if (value is! Map<String, Object?>) {
    throw const ApiFailure(ApiProblem.invalidResponse);
  }
  return value;
}

List<T> rows<T>(Object? value, T Function(JsonMap) decode) {
  if (value is! List<Object?>) {
    throw const ApiFailure(ApiProblem.invalidResponse);
  }
  return value.map((item) => decode(object(item))).toList(growable: false);
}

T field<T>(JsonMap json, String key) {
  final value = json[key];
  if (value is! T) throw const ApiFailure(ApiProblem.invalidResponse);
  return value;
}

T? optionalField<T>(JsonMap json, String key) =>
    json[key] == null ? null : field<T>(json, key);
