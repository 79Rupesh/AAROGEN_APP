import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:cryptography/cryptography.dart';
import 'package:http/http.dart' as http;
import 'package:http/io_client.dart';

import 'integrity_policy.dart';

/// Reads an ASN.1 DER TLV header and returns (headerLength, contentLength).
(int, int) _readDerLength(Uint8List bytes, int offset) {
  final first = bytes[offset];
  if ((first & 0x80) == 0) {
    return (1, first);
  }
  final numBytes = first & 0x7F;
  if (numBytes == 0 || numBytes > 4 || offset + 1 + numBytes > bytes.length) {
    throw const FormatException('Invalid DER length');
  }
  var len = 0;
  for (var i = 0; i < numBytes; i++) {
    len = (len << 8) | bytes[offset + 1 + i];
  }
  return (1 + numBytes, len);
}

/// Extracts the SubjectPublicKeyInfo (SPKI) DER bytes from an X.509 certificate.
Uint8List extractSpkiDer(Uint8List certDer) {
  if (certDer.isEmpty || certDer[0] != 0x30) {
    throw const FormatException('Expected X.509 Certificate SEQUENCE');
  }
  final (certLenBytes, _) = _readDerLength(certDer, 1);
  var pos = 1 + certLenBytes;

  // tbsCertificate SEQUENCE
  if (certDer[pos] != 0x30) {
    throw const FormatException('Expected tbsCertificate SEQUENCE');
  }
  final (tbsLenBytes, tbsLen) = _readDerLength(certDer, pos + 1);
  pos += 1 + tbsLenBytes;
  final tbsEnd = pos + tbsLen;

  // Optional [0] EXPLICIT version tag (0xA0)
  var fieldIndex = 0;
  if (pos < tbsEnd && certDer[pos] == 0xA0) {
    final (vLenBytes, vLen) = _readDerLength(certDer, pos + 1);
    pos += 1 + vLenBytes + vLen;
    fieldIndex = 1;
  } else {
    fieldIndex = 1; // v1 omits version; next is serialNumber
  }

  // Fields 1..5: serialNumber, signature, issuer, validity, subject -> Field 6: subjectPublicKeyInfo
  while (fieldIndex < 6 && pos < tbsEnd) {
    final (fLenBytes, fLen) = _readDerLength(certDer, pos + 1);
    pos += 1 + fLenBytes + fLen;
    fieldIndex++;
  }
  if (pos >= tbsEnd || certDer[pos] != 0x30) {
    throw const FormatException('SubjectPublicKeyInfo SEQUENCE not found');
  }
  final (spkiLenBytes, spkiLen) = _readDerLength(certDer, pos + 1);
  final totalSpkiLen = 1 + spkiLenBytes + spkiLen;
  return Uint8List.sublistView(certDer, pos, pos + totalSpkiLen);
}

Future<String> computeSpkiSha256Base64(Uint8List certDer) async {
  final spki = extractSpkiDer(certDer);
  final digest = await Sha256().hash(spki);
  return base64Encode(digest.bytes);
}

bool _constantTimeContains(List<String> pins, String candidate) {
  var matched = false;
  final cBytes = utf8.encode(candidate);
  for (final pin in pins) {
    final pBytes = utf8.encode(pin);
    if (pBytes.length != cBytes.length) continue;
    var diff = 0;
    for (var i = 0; i < pBytes.length; i++) {
      diff |= pBytes[i] ^ cBytes[i];
    }
    if (diff == 0) matched = true;
  }
  return matched;
}

/// Verifies certificate validity window and SPKI pin list without ever falling back to trust-all.
Future<bool> verifyPinnedCertificate(
  X509Certificate cert,
  List<String> expectedPinsSha256, {
  DateTime? nowUtc,
}) async {
  if (expectedPinsSha256.isEmpty) {
    return false;
  }
  final now = nowUtc ?? DateTime.now().toUtc();
  if (now.isBefore(cert.startValidity.toUtc()) ||
      now.isAfter(cert.endValidity.toUtc())) {
    return false;
  }
  final actualPin = await computeSpkiSha256Base64(cert.der);
  return _constantTimeContains(expectedPinsSha256, actualPin);
}

/// Creates an HTTP client enforcing normal TLS validation + SPKI pin verification.
http.Client createPinnedHttpClient(
  SecurityIntegrityPolicy policy, {
  List<int>? trustedRootPem,
}) {
  final context = SecurityContext(withTrustedRoots: trustedRootPem == null);
  if (trustedRootPem != null) {
    context.setTrustedCertificatesBytes(trustedRootPem);
  }
  final inner = HttpClient(context: context);
  // Verify the exact socket that will carry HTTP headers and credentials.
  inner.findProxy = (_) => 'DIRECT';
  inner.connectionTimeout = const Duration(seconds: 15);
  inner.connectionFactory = (uri, host, port) async {
    if (uri.scheme != 'https' ||
        policy.spkiPinsSha256.isEmpty ||
        host != null) {
      throw const HandshakeException('Pinned HTTPS is required.');
    }
    final task = await SecureSocket.startConnect(
      uri.host,
      uri.port,
      context: context,
    );
    final checked = task.socket.then<Socket>((socket) async {
      try {
        final cert = socket.peerCertificate;
        if (cert == null ||
            !await verifyPinnedCertificate(cert, policy.spkiPinsSha256)) {
          throw const HandshakeException(
            'TLS SPKI public-key pin verification failed.',
          );
        }
        return socket;
      } catch (_) {
        socket.destroy();
        throw const HandshakeException(
          'TLS SPKI public-key pin verification failed.',
        );
      }
    });
    return ConnectionTask.fromSocket(checked, task.cancel);
  };
  return IOClient(inner);
}
