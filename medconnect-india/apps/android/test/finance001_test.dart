import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:material_ui/material_ui.dart';

import 'package:health/core/api_client.dart';
import 'package:health/features/patient/finance_screen.dart';

import 'support.dart';

void main() {
  testWidgets('delayed receipt cannot follow an account switch', (tester) async {
    final pending = Completer<http.Response>();
    http.Response reply(Object body) => http.Response(
      jsonEncode(body), 200, headers: {'content-type': 'application/json'});
    FinanceRepository account(String name) {
      final client = ApiClient(sampleConfig, MockClient((req) async {
        if (req.url.path.endsWith('/receipt')) return pending.future;
        if (req.url.path.endsWith('/bills')) {
          return reply([{'id': name, 'tenant_id': 'test-lab', 'paid': '20',
            'order_number': name, 'laboratory_name': 'TEST ONLY'}]);
        }
        return reply([]);
      }));
      addTearDown(client.close);
      return FinanceRepository(client, name);
    }
    Future<void> show(String name) async {
      await tester.pumpWidget(MaterialApp(home: Scaffold(
        body: PatientFinanceView(repository: account(name)))));
      await tester.pumpAndSettle();
    }
    await show('first-account');
    await tester.tap(find.text('Receipt'));
    await tester.pump();
    await show('second-account');
    pending.complete(reply({'receipt_ref': 'private-first', 'status': 'PAID',
      'currency': 'INR', 'confirmed_paid': '20'}));
    await tester.pumpAndSettle();
    expect(find.textContaining('second-account'), findsOneWidget);
    expect(find.textContaining('private-first'), findsNothing);
  });
  testWidgets('PatientFinanceView renders server due, executes TEST ONLY checkout, and shows verified receipt', (
    tester,
  ) async {
    var paid = false;
    final mockHttp = MockClient((req) async {
      if (req.url.path == '/api/v1/patients/me/bills') {
        return http.Response(
          jsonEncode([
            {
              'id': 'inv-1',
              'tenant_id': 'lab-1',
              'order_number': 'ORD-501',
              'laboratory_name': 'AAROGEN Synthetic Lab',
              'total': '400.00',
              'paid': paid ? '400.00' : '0.00',
              'due': paid ? '0.00' : '400.00',
            }
          ]),
          200,
          headers: {'content-type': 'application/json'},
        );
      }
      if (req.url.path == '/api/v1/finance/patients/me/payment-orders') {
        return http.Response(
          jsonEncode(const []),
          200,
          headers: {'content-type': 'application/json'},
        );
      }
      if (req.url.path == '/api/v1/finance/patients/me/refunds') {
        return http.Response(
          jsonEncode(const []),
          200,
          headers: {'content-type': 'application/json'},
        );
      }
      if (req.url.path == '/api/v1/finance/invoices/inv-1/payment-orders') {
        return http.Response(
          jsonEncode({'id': 'po-1', 'status': 'PENDING'}),
          200,
          headers: {'content-type': 'application/json'},
        );
      }
      if (req.url.path == '/api/v1/finance/payment-orders/po-1/verify') {
        paid = true;
        return http.Response(
          jsonEncode({'payment_order_id': 'po-1', 'status': 'CAPTURED'}),
          200,
          headers: {'content-type': 'application/json'},
        );
      }
      if (req.url.path == '/api/v1/finance/invoices/inv-1/receipt') {
        return http.Response(
          jsonEncode({
            'receipt_ref': 'RCPT-ORD-501',
            'laboratory_name': 'AAROGEN Synthetic Lab',
            'currency': 'INR',
            'total': '400.00',
            'confirmed_paid': '400.00',
            'status': 'PAID',
          }),
          200,
          headers: {'content-type': 'application/json'},
        );
      }
      return http.Response('not found', 404);
    });

    final api = ApiClient(sampleConfig, mockHttp);

    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: PatientFinanceView(
            repository: FinanceRepository(api, 'test-token'),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.textContaining('ORD-501'), findsOneWidget);
    expect(find.text('TEST ONLY Pay'), findsOneWidget);

    await tester.tap(find.text('TEST ONLY Pay'));
    await tester.pumpAndSettle();

    expect(find.text('TEST ONLY: CAPTURED'), findsOneWidget);
    expect(find.text('Receipt'), findsOneWidget);

    await tester.tap(find.text('Receipt'));
    await tester.pumpAndSettle();
    expect(find.textContaining('RCPT-ORD-501 · PAID · INR 400.00'), findsOneWidget);
  });
}
