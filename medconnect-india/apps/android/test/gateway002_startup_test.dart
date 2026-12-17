// TEST ONLY. Exercise first-frame session and fail-closed entry views.
import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/app.dart';
import 'package:health/features/doctor/doctor_workspace.dart';
import 'package:health/features/lab/lab_workspace.dart';
import 'package:health/features/patient/patient_dashboard.dart';
import 'package:material_ui/material_ui.dart';

import 'support.dart';

class _PendingStorage extends MemoryStore {
  final pending = Completer<String?>();

  @override
  Future<String?> read() => pending.future;
}

void main() {
  void noWorkspace() {
    expect(find.byType(PatientDashboard), findsNothing);
    expect(find.byType(DoctorWorkspace), findsNothing);
    expect(find.byType(LabWorkspace), findsNothing);
  }

  testWidgets('No workspace during recovery or after secure storage failure', (
    tester,
  ) async {
    final store = _PendingStorage();
    final session = sessionFor((_) async => throw StateError('No network'), store);
    await tester.pumpWidget(AarogenApp(config: sampleConfig, session: session));
    await tester.pump();
    noWorkspace();
    expect(find.textContaining('Checking your session'), findsOneWidget);
    store.pending.completeError(StateError('TEST ONLY storage failure'));
    await tester.pumpAndSettle();
    noWorkspace();
    await tester.pumpWidget(const SizedBox());
    session.dispose();
  });

  testWidgets('Denied startup cannot show any role', (tester) async {
    await tester.pumpWidget(const AarogenApp(config: null, session: null));
    await tester.pumpAndSettle();
    expect(find.textContaining('configuration is unavailable'), findsOneWidget);
    noWorkspace();
  });
}
