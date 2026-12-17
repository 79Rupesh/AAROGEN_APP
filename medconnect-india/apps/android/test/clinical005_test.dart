import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/strings.dart';
import 'package:health/features/patient/report_version.dart';
import 'package:material_ui/material_ui.dart';

import 'lab005_test.dart' as lab;

void main() {
  test('TEST ONLY current, historical, blocked and draft states in English and Hindi', () {
    const hindi = Words(Locale('hi'));
    final history = [
      {'lifecycle': 'SUPERSEDED', 'version': 1},
      {'lifecycle': 'CURRENT', 'version': 2},
    ];
    final current = history.singleWhere((r) => r['lifecycle'] == 'CURRENT');
    expect(versionLabel(current), 'Corrected report · Current');
    expect(versionNotice(current, hindi.call), contains('संशोधित'));
    expect(versionLabel(history.first), contains('Superseded'));
    expect(mayOpenReport(history.first), isTrue);
    for (final state in ['WITHDRAWN', 'ON_HOLD', 'DRAFT', 'UNKNOWN']) {
      expect(mayOpenReport({'lifecycle': state}), isFalse);
    }
    expect(mayOpenReport({'status': 'DRAFT'}), isFalse);
    expect(versionLabel({'lifecycle': 'WITHDRAWN'}), contains('Withdrawn'));
  });
  testWidgets(
    'TEST ONLY technician confirms a version-bound request without release authority',
    (t) async {
      final f = lab.StaffFixture('TECHNICIAN');
      await f.show(t);
      await lab.tap(t, 'TEST ONLY branch');
      await lab.tap(t, 'Load correction work');
      await lab.tap(t, 'TEST ONLY order · V1 · ISSUED');
      expect(find.text('Sign and publish amendment'), findsNothing);
      await lab.tap(t, 'CLINICAL');
      await t.enterText(
        find.byKey(const ValueKey('Reason')),
        'TEST ONLY amendment',
      );
      await lab.tap(t, 'Review');
      expect(f.mutations, 0);
      await lab.tap(t, 'Confirm and submit');
      expect(f.body?['action'], 'REQUEST');
      expect(f.body?['source_version'], 1);
      expect(f.body?['source'], lab.lab);
      expect(f.body?['digest'], 'a' * 64);
      await t.pumpWidget(const SizedBox());
    },
  );
}
