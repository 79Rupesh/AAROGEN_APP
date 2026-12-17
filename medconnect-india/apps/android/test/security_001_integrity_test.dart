import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/app/integrity_policy.dart';

void main() {
  test('SecurityIntegrityPolicy rejects debug production and missing pins', () {
    const prodDebug = SecurityIntegrityPolicy(
      environment: AppEnvironment.production,
      isDebugBuild: true,
    );
    expect(() => prodDebug.validatePosture(), throwsStateError);

    const prodNoPins = SecurityIntegrityPolicy(
      environment: AppEnvironment.production,
      isDebugBuild: false,
      spkiPinsSha256: ['AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA='],
    );
    expect(() => prodNoPins.validatePosture(enforcePins: true), throwsStateError);

    const validProd = SecurityIntegrityPolicy(
      environment: AppEnvironment.production,
      isDebugBuild: false,
      spkiPinsSha256: [
        'AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=',
        'BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBA=',
      ],
    );
    validProd.validatePosture(enforcePins: true);
  });

  test('SecurityIntegrityPolicy allows emulator debug development', () {
    const emulator = SecurityIntegrityPolicy(
      environment: AppEnvironment.emulator,
      isDebugBuild: true,
    );
    emulator.validatePosture();
    expect(emulator.requiresStrictTls, isFalse);
  });
}
