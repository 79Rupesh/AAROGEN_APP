import 'dart:convert';

import 'package:flutter/foundation.dart';

import 'configuration.dart';

/// Layered network pinning and device-integrity policy for AAROGEN Android.
///
/// Production SPKI pins and Google Play Integrity server-side verification
/// remain blocked until approved production certificates and Play Console
/// project bindings are provisioned.
final class SecurityIntegrityPolicy {
  const SecurityIntegrityPolicy({
    required this.environment,
    required this.isDebugBuild,
    this.spkiPinsSha256 = const [],
  });

  final AppEnvironment environment;
  final bool isDebugBuild;
  final List<String> spkiPinsSha256;

  bool get requiresStrictTls => !environment.isDevelopment;

  // Local package binding is a release check, never a server attestation.
  bool acceptsSigner(Map<String, Object?>? signals, String expected) {
    final actual = signals?['signingCertSha256'];
    return signals?['isDebuggable'] == false &&
        RegExp(r'^[a-fA-F0-9]{64}$').hasMatch(expected) &&
        actual is String &&
        actual.toLowerCase() == expected.toLowerCase();
  }

  bool get hasConfiguredPins => spkiPinsSha256.toSet().length >= 2;

  /// Validates that release/production environments never run with debug
  /// flags or unpinned production origins when pinning is enforced.
  void validatePosture({bool enforcePins = false}) {
    if (environment == AppEnvironment.production && isDebugBuild) {
      throw StateError('Production environment cannot run in debug mode.');
    }
    if (enforcePins && requiresStrictTls && !hasConfiguredPins) {
      throw StateError(
        'Production/staging TLS pinning requires at least current and backup SPKI SHA-256 pins.',
      );
    }
    for (final pin in spkiPinsSha256) {
      if (base64Decode(pin).length != 32 ||
          base64Encode(base64Decode(pin)) != pin) {
        throw FormatException('Invalid base64 SHA-256 SPKI pin format.');
      }
    }
  }

  static SecurityIntegrityPolicy fromBuild([AppConfig? config]) {
    const rawPins = String.fromEnvironment('AAROGEN_SPKI_PINS');
    final pins = rawPins
        .split(',')
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .toList(growable: false);
    return SecurityIntegrityPolicy(
      environment: (config ?? AppConfig.fromBuild()).environment,
      isDebugBuild: kDebugMode,
      spkiPinsSha256: pins,
    );
  }
}
