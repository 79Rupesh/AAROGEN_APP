import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/app/integrity_policy.dart';
import 'package:health/app/pinned_http_client.dart';

void main() {
  test('TEST ONLY TLS rotation, expiry, IP mismatch, interruption and cleartext denial', () async {
    final folder = await Directory.systemTemp.createTemp('aarogen007-');
    addTearDown(() => folder.delete(recursive: true));
    String path(String name) => '${folder.path}/$name';
    final result = await Process.run(
      Platform.isWindows ? 'python' : 'python3',
      ['../../scripts/android007_tls_fixture.py', folder.path],
    );
    expect(result.exitCode, 0, reason: result.stderr.toString());
    Future<String> pin(String id) async =>
        computeSpkiSha256Base64(await File(path('$id.der')).readAsBytes());
    final trust = await File(path('root.pem')).readAsBytes();
    final active = await pin('current'), replacement = await pin('replacement');
    expect(active, isNot(replacement));
    var accepted = 0;
    Future<void> exchange(String id, List<String> pins, bool allowed) async {
      final ctx = SecurityContext()
        ..useCertificateChain(path('$id.pem'))
        ..usePrivateKey(path('$id.key'));
      final server = await HttpServer.bindSecure(
        InternetAddress.loopbackIPv4,
        0,
        ctx,
      );
      server.listen((req) {
        accepted++;
        req.response.write('TEST ONLY');
        req.response.close();
      });
      final policy = SecurityIntegrityPolicy(
        environment: AppEnvironment.staging,
        isDebugBuild: false,
        spkiPinsSha256: pins,
      )..validatePosture(enforcePins: true);
      final client = createPinnedHttpClient(policy, trustedRootPem: trust);
      try {
        final uri = Uri.parse('https://127.0.0.1:${server.port}/');
        if (allowed) {
          expect((await client.get(uri)).body, 'TEST ONLY');
        } else {
          await expectLater(
            client.get(uri),
            throwsA(isA<HandshakeException>()),
          );
        }
      } finally {
        client.close();
        await server.close(force: true);
      }
    }

    await exchange('current', [active, replacement], true);
    await exchange('replacement', [active, replacement], true);
    await exchange('current', [replacement, await pin('wronghost')], false);
    await exchange('expired', [active, await pin('expired')], false);
    await exchange('wronghost', [active, await pin('wronghost')], false);
    expect(accepted, 2);
    final client = createPinnedHttpClient(
      SecurityIntegrityPolicy(
        environment: AppEnvironment.staging,
        isDebugBuild: false,
        spkiPinsSha256: [active, replacement],
      ),
      trustedRootPem: trust,
    );
    final broken = await ServerSocket.bind(InternetAddress.loopbackIPv4, 0);
    broken.listen((s) => s.destroy());
    try {
      final url = Uri.parse('https://127.0.0.1:${broken.port}/');
      await expectLater(client.get(url), throwsA(isA<IOException>()));
      await expectLater(
        client.get(url.replace(scheme: 'http')),
        throwsA(isA<HandshakeException>()),
      );
      expect(
        () => AppConfig.parse(
          environment: 'production',
          api: 'http://127.0.0.1',
          debug: false,
        ),
        throwsFormatException,
      );
    } finally {
      client.close();
      await broken.close();
    }
  }, timeout: const Timeout(Duration(seconds: 90)));
}
