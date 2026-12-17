// TEST ONLY. Sign in and reserve through the patient UI before Windows intake.
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_screen.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/patient/booking_screen.dart';
import 'package:health/features/patient/booking_repository.dart';
import 'package:health/features/patient/patient_repository.dart';

import '../test/support.dart';
import 'lab002_fixture.dart';
import 'lab005_live.dart';

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('TEST ONLY authenticated patient reservation over pinned HTTPS', (
    t,
  ) async {
    final config = AppConfig.fromBuild();
    expect(config.apiBase.toString(), 'https://127.0.0.1:18443');
    final api = ApiClient(
      config,
      MeasureClient(),
      timeout: const Duration(seconds: 40),
    );
    final session = SessionController(AuthService(api), MemoryStore());
    addTearDown(() {
      session.dispose();
      api.close();
    });
    final data = (await t.runAsync(readLabFixture))!;
    String v(String name) => field<String>(data, name);
    Future<void> tap(Finder finder) async {
      await waitForView(t, finder);
      await t.ensureVisible(finder.first);
      await t.pumpAndSettle();
      await t.tap(finder.first);
      await t.pump();
    }

    await t.runAsync(session.restore);
    await t.pumpWidget(
      MaterialApp(
        home: AuthScreen(
          page: AuthPage.login,
          changePage: (_) {},
          changeLanguage: (_) {},
          session: session,
          config: config,
        ),
      ),
    );
    await t.enterText(find.byKey(const ValueKey('Email')), v('patient'));
    await t.enterText(find.byKey(const ValueKey('Password')), v('password'));
    await tap(find.byType(FilledButton));
    for (var i = 0; i < 180 && session.state != SessionState.ready; i++) {
      await t.pump(const Duration(milliseconds: 250));
    }
    expect(session.state, SessionState.ready, reason: session.problem?.name);
    debugPrint('TEST ONLY Android patient login UI on pinned HTTPS passed');
    await t.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: SafeArea(
            child: SingleChildScrollView(
              child: BookingScreen(
                BookingRepository(PatientRepository(session)),
              ),
            ),
          ),
        ),
      ),
    );
    await t.pump();
    await t.enterText(find.byType(TextField).first, v('tag'));
    await tap(find.text('Search'));
    await tap(find.textContaining('Site ${v("tag")}-1'));
    final target = DateTime.parse(v('day'));
    await tap(find.textContaining('Date '));
    await t.pumpAndSettle();
    if (target.month != DateTime.now().month) {
      await tap(find.byTooltip('Next month'));
      await t.pumpAndSettle();
    }
    await tap(find.text(target.day.toString()).last);
    await tap(find.text('OK'));
    await t.pumpAndSettle();
    await waitForView(t, find.text('Date ${v("day")}'));
    await tap(find.text('Assay CBC'));
    await tap(find.text('Check availability'));
    await tap(find.byType(ChoiceChip).first);
    await tap(find.text('Confirm booking'));
    await waitForView(t, find.textContaining('Booking reference '));
    debugPrint('TEST ONLY Android patient reservation confirmed by UI');
    await t.pumpWidget(const SizedBox());
    await t.runAsync(session.logout);
    scenarioComplete = true;
  }, skip: !const bool.fromEnvironment('BIFIX_RESERVE'));
}
