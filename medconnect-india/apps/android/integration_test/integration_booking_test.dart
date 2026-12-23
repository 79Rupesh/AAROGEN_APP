// TEST ONLY. Sign in and reserve through the patient UI before Windows intake.
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_screen.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/patient/booking_screen.dart';
import 'package:health/features/patient/finance_screen.dart';
import 'package:health/features/patient/booking_repository.dart';
import 'package:health/features/patient/patient_repository.dart';

import '../test/support.dart';
import 'lab002_fixture.dart';
import 'lab005_live.dart';

// TEST ONLY. Keep the authenticated pinned transport and real server commit.
// Lose exactly one successful verification reply before the app receives it.
class CheckoutProbe extends MeasureClient {
  bool loseNextReply = false;
  int lostReplies = 0;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final response = await super.send(request);
    if (loseNextReply &&
        request.method == 'POST' &&
        request.url.origin == 'https://127.0.0.1:18443' &&
        request.url.path.contains('/finance/payment-orders/') &&
        request.url.path.endsWith('/verify') &&
        response.statusCode == 200) {
      loseNextReply = false;
      await response.stream.drain<void>();
      lostReplies++;
      throw http.ClientException('TEST ONLY lost verification response');
    }
    return response;
  }
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('TEST ONLY authenticated patient reservation over pinned HTTPS', (
    t,
  ) async {
    final config = AppConfig.fromBuild();
    expect(config.apiBase.toString(), 'https://127.0.0.1:18443');
    final transport = CheckoutProbe();
    final api = ApiClient(
      config,
      transport,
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

    Future<void> tapRefundAction(String label) async {
      FocusManager.instance.primaryFocus?.unfocus();
      await t.pumpAndSettle();
      final control = find.text(label);
      await waitForView(t, control);
      await Scrollable.ensureVisible(t.element(control), alignment: 0.5);
      await t.pumpAndSettle();
      await t.tap(control.hitTestable());
      await t.pump();
    }

    final elapsed = Stopwatch()..start();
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
    debugPrint('TEST ONLY Android patient login UI ms=${elapsed.elapsedMilliseconds}');
    final phase = data['phase'];
    if (phase == 'pending' || phase == 'recover' || phase == 'receipt') {
      elapsed.reset();
      await t.pumpWidget(MaterialApp(home: Scaffold(
        body: SafeArea(child: PatientFinanceView(repository:
          FinanceRepository(api, '', session: session))),
      )));
      // The staff exercise can create a newer cash invoice for this patient.
      // Never use the first receipt on the page or a payment-history row.
      final number = v('number');
      final invoiceTitle = find.byWidgetPredicate(
        (widget) => widget is Text &&
            (widget.data?.endsWith(' \u00b7 $number') ?? false),
        description: 'the booked invoice title',
      );
      await waitForView(t, invoiceTitle);
      expect(invoiceTitle, findsOneWidget);
      final invoiceTile = find.ancestor(
        of: invoiceTitle,
        matching: find.byType(ListTile),
      );
      Finder invoiceAction(String label) =>
          find.descendant(of: invoiceTile, matching: find.text(label));
      debugPrint('TEST ONLY finance load ms=${elapsed.elapsedMilliseconds}');
      final faults = data['checkoutFaults'] == true;
      if (phase == 'pending') {
        if (faults) {
          await tap(find.text('CAPTURED'));
          await t.pumpAndSettle();
          await tap(find.text('FAILED').last);
          await t.pumpAndSettle();
          await tap(invoiceAction('TEST ONLY Pay'));
          await waitForView(t, find.text('TEST ONLY: FAILED'));
          await waitForView(t, invoiceAction('TEST ONLY Pay'));
          expect(find.text('Confirm'), findsNothing);
          expect(find.text('Request Refund'), findsNothing);
        }
        await tap(find.text(faults ? 'FAILED' : 'CAPTURED'));
        await t.pumpAndSettle();
        await tap(find.text('PENDING').last);
        await t.pumpAndSettle();
        final pay = invoiceAction('TEST ONLY Pay');
        await t.ensureVisible(pay);
        await t.pumpAndSettle();
        await t.tap(pay);
        await t.tap(pay);
        await t.pump();
        await waitForView(t, find.text('TEST ONLY: PENDING'));
        await waitForView(t, find.text('Confirm'));
      } else if (phase == 'recover') {
        transport.loseNextReply = faults;
        await tap(find.text('Confirm'));
        if (faults) {
          await waitForView(t, find.text('Retry'));
          expect(transport.lostReplies, 1);
          await tap(find.text('Retry'));
          await waitForView(t, find.text('Request Refund'));
          expect(find.text('Confirm'), findsNothing);
          expect(invoiceAction('TEST ONLY Pay'), findsNothing);
        } else {
          await waitForView(t, find.text('TEST ONLY: CAPTURED'));
        }
        await tap(invoiceAction('Receipt'));
        await waitForView(t, find.textContaining('Net ₹100.50'));
        if (faults) {
          await tap(find.text('Request Refund'));
          await waitForView(t, find.byType(TextField));
          await t.enterText(find.byType(TextField).last, 'TEST ONLY dismissed');
          await tapRefundAction('Cancel');
          await t.pumpAndSettle();
          expect(find.text('Submit Refund'), findsNothing);
        }
        await tap(find.text('Request Refund'));
        await waitForView(t, find.byType(TextField));
        await t.enterText(find.byType(TextField).first, '10.00');
        await t.enterText(find.byType(TextField).last, 'TEST ONLY adjustment');
        await tapRefundAction('Submit Refund');
        await waitForView(t, find.text('Refund REQUESTED'));
      } else {
        await tap(invoiceAction('Receipt'));
        await waitForView(t, find.textContaining('Net ₹90.50'));
        final completed = find.byWidgetPredicate(
          (widget) => widget is Text &&
              (widget.data?.startsWith('$number ') ?? false) &&
              (widget.data?.endsWith(' COMPLETED') ?? false),
          description: 'the same order in completed refund history',
        );
        await t.scrollUntilVisible(completed, 180, maxScrolls: 12);
        expect(completed, findsOneWidget);
        debugPrint('TEST ONLY original invoice net and completed refund verified');
      }
      await t.pumpWidget(const SizedBox());
      if (phase != 'pending') await t.runAsync(session.logout);
      scenarioComplete = true;
      return;
    }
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
    // Wait on the unindexed finder. A first-element finder throws before a slow response.
    await tap(find.byType(ChoiceChip));
    await tap(find.text('Confirm booking'));
    await waitForView(t, find.textContaining('Booking reference '));
    debugPrint('TEST ONLY Android patient reservation confirmed by UI');
    await t.pumpWidget(const SizedBox());
    await t.runAsync(session.logout);
    scenarioComplete = true;
  }, skip: !const bool.fromEnvironment('BIFIX_RESERVE'));
}
