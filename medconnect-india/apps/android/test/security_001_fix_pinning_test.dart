import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/app/integrity_policy.dart';
import 'package:health/app/pinned_http_client.dart';

void main() {
  test(
    'PinnedHttpClient enforces real SPKI SHA-256 pins on live TLS connections',
    () async {
      // Create an isolated test CA independently of the machine's OpenSSL configuration.
      final tmpDir = await Directory.systemTemp.createTemp('aarogen_tls_pin_');
      try {
        final keyPath = '${tmpDir.path}${Platform.pathSeparator}key.pem';
        final certPath = '${tmpDir.path}${Platform.pathSeparator}cert.pem';
        final config = File(
          '${tmpDir.path}${Platform.pathSeparator}openssl.cnf',
        );
        await config.writeAsString(
          '[req]\ndistinguished_name=subject\n[subject]\n',
        );
        final gen = await Process.run('openssl', [
          'req',
          '-config',
          config.path,
          '-x509',
          '-newkey',
          'rsa:2048',
          '-keyout',
          keyPath,
          '-out',
          certPath,
          '-days',
          '2',
          '-nodes',
          '-subj',
          '/CN=127.0.0.1',
          '-addext',
          'subjectAltName=IP:127.0.0.1,DNS:localhost',
        ]);
        if (gen.exitCode != 0) {
          fail('Could not create isolated TLS test certificate');
        }

        final certDerRes = await Process.run('openssl', [
          'x509',
          '-in',
          certPath,
          '-outform',
          'der',
        ], stdoutEncoding: null);
        expect(certDerRes.exitCode, 0);
        final certDer = certDerRes.stdout as List<int>;
        final spkiPin = await computeSpkiSha256Base64(
          Uint8List.fromList(certDer),
        );

        final serverCtx = SecurityContext()
          ..useCertificateChain(certPath)
          ..usePrivateKey(keyPath);
        final server = await HttpServer.bindSecure(
          InternetAddress.loopbackIPv4,
          0,
          serverCtx,
        );
        int requests = 0;
        server.listen((req) {
          requests++;
          req.response
            ..statusCode = 200
            ..write('ok');
          req.response.close();
        });

        try {
          final certPemBytes = await File(certPath).readAsBytes();
          const backupPin = 'BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB=';

          // 1. Valid cert + matching primary pin -> succeeds
          final okPolicy = SecurityIntegrityPolicy(
            environment: AppEnvironment.staging,
            isDebugBuild: false,
            spkiPinsSha256: [spkiPin, backupPin],
          );
          final okClient = createPinnedHttpClient(
            okPolicy,
            trustedRootPem: certPemBytes,
          );
          final okRes = await okClient.get(
            Uri.parse('https://127.0.0.1:${server.port}/ping'),
          );
          expect(okRes.statusCode, 200);
          expect(okRes.body, 'ok');
          okClient.close();

          // 2. Valid cert + matching backup pin -> succeeds
          final backupPolicy = SecurityIntegrityPolicy(
            environment: AppEnvironment.staging,
            isDebugBuild: false,
            spkiPinsSha256: [
              'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=',
              spkiPin,
            ],
          );
          final backupClient = createPinnedHttpClient(
            backupPolicy,
            trustedRootPem: certPemBytes,
          );
          final backupRes = await backupClient.get(
            Uri.parse('https://127.0.0.1:${server.port}/ping'),
          );
          expect(backupRes.statusCode, 200);
          backupClient.close();

          // 3. Valid cert + mismatched pin -> fails closed with HandshakeException
          final badPinPolicy = const SecurityIntegrityPolicy(
            environment: AppEnvironment.staging,
            isDebugBuild: false,
            spkiPinsSha256: [
              'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=',
              'BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB=',
            ],
          );
          final badPinClient = createPinnedHttpClient(
            badPinPolicy,
            trustedRootPem: certPemBytes,
          );
          await expectLater(
            badPinClient.get(
              Uri.parse('https://127.0.0.1:${server.port}/ping'),
            ),
            throwsA(isA<HandshakeException>()),
          );
          badPinClient.close();
          expect(
            requests,
            2,
            reason: 'Pin mismatch must be rejected before sending HTTP',
          );

          // 4. Untrusted cert (no trustedRootPem) -> fails closed even with matching pin
          final untrustedClient = createPinnedHttpClient(okPolicy);
          await expectLater(
            untrustedClient.get(
              Uri.parse('https://127.0.0.1:${server.port}/ping'),
            ),
            throwsA(isA<HandshakeException>()),
          );
          untrustedClient.close();

          // 5. Invalid hostname -> fails closed
          final wrongHostClient = createPinnedHttpClient(
            okPolicy,
            trustedRootPem: certPemBytes,
          );
          await expectLater(
            wrongHostClient.get(
              Uri.parse('https://wrong.localhost:${server.port}/ping'),
            ),
            throwsA(anyOf(isA<HandshakeException>(), isA<SocketException>())),
          );
          wrongHostClient.close();
        } finally {
          await server.close(force: true);
        }
      } finally {
        await tmpDir.delete(recursive: true);
      }
    },
  );
}
