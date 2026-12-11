import 'dart:async';
import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/app.dart';
import 'package:health/features/auth/auth_contracts.dart';
import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';

import 'support.dart';

Future<void> press(WidgetTester tester, Finder button) async {
  FocusManager.instance.primaryFocus?.unfocus();
  await tester.pumpAndSettle();
  await tester.ensureVisible(button);
  await tester.pumpAndSettle();
  await tester.tap(button);
  await tester.pumpAndSettle();
}

Future<void> enter(WidgetTester tester, String field, String text) async {
  final input = find.byKey(ValueKey(field));
  await tester.ensureVisible(input);
  await tester.enterText(input, text);
}

void main() {
  testWidgets('registration waits for OTP receipt and server confirmation', (
    tester,
  ) async {
    final waiting = Completer<http.Response>();
    var requested = 0;
    var confirmed = 0;
    final session = sessionFor((request) async {
      if (request.url.path.endsWith('/otp/request')) {
        requested++;
        final requestData = jsonDecode(request.body) as Map<String, dynamic>;
        expect(requestData['purpose'], 'REGISTRATION');
        return waiting.future;
      }
      if (request.url.path.endsWith('/patients/register')) {
        confirmed++;
        if (confirmed == 1) {
          return http.Response(
            '{}',
            400,
            headers: {'x-aarogen-error-code': 'OTP_EXPIRED'},
          );
        }
        return response({'permanent_patient_id': '00123456789012'}, 201);
      }
      return response({}, 404);
    });
    addTearDown(session.dispose);
    await tester.pumpWidget(AarogenApp(config: sampleConfig, session: session));
    await tester.pumpAndSettle();
    await press(tester, find.widgetWithText(OutlinedButton, 'Create account'));
    await enter(tester, 'Phone number', '9870200020');
    final send = find.widgetWithText(FilledButton, 'Send verification code');
    await tester.ensureVisible(send);
    await tester.tap(send);
    await tester.pump();
    expect(tester.widget<FilledButton>(send).onPressed, isNull);
    expect(find.byType(LinearProgressIndicator), findsOneWidget);
    expect(requested, 1);
    waiting.complete(response({'success': true, 'resend_after_seconds': 60}));
    await tester.pumpAndSettle();
    expect(find.text('Verify your mobile number'), findsOneWidget);
    expect(
      tester
          .widget<TextButton>(find.widgetWithText(TextButton, 'Resend code'))
          .onPressed,
      isNull,
    );
    await enter(tester, 'Verification code', '654321');
    await enter(tester, 'Full name', 'TEST ONLY registration');
    await enter(tester, 'Email', 'synthetic@example.com');
    await enter(tester, 'Password', 'Synthetic-only password');
    const success =
        'Mobile number verified and account created. Sign in to continue.';
    final verify = find.widgetWithText(
      FilledButton,
      'Verify and create account',
    );
    await press(tester, verify);
    expect(
      find.text('The verification code expired. Request a new one.'),
      findsOneWidget,
    );
    expect(find.text(success), findsNothing);
    await enter(tester, 'Verification code', '654322');
    await press(tester, verify);
    expect(confirmed, 2);
    expect(find.text(success), findsOneWidget);
    expect(find.byKey(const ValueKey('Password')), findsNothing);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets(
    'reset acknowledges delivery conditionally and clears successful reset form',
    (tester) async {
      var confirms = 0;
      final session = sessionFor((request) async {
        if (request.url.path.endsWith('/request')) {
          return response({'message': 'acknowledged'});
        }
        confirms++;
        return confirms == 1
            ? response({}, 400)
            : response({'message': 'updated'});
      });
      addTearDown(session.dispose);
      await tester.pumpWidget(
        AarogenApp(config: sampleConfig, session: session),
      );
      await tester.pumpAndSettle();
      await press(tester, find.widgetWithText(FilledButton, 'Sign in'));
      await press(tester, find.widgetWithText(TextButton, 'Forgot password?'));
      await enter(tester, 'Email', 'synthetic@example.com');
      await press(tester, find.widgetWithText(FilledButton, 'Send reset code'));
      expect(
        find.text(
          'If the account is eligible, check your email for a reset code.',
        ),
        findsOneWidget,
      );
      await enter(tester, 'Reset code', 'synthetic-opaque-code');
      await enter(tester, 'New password', 'Synthetic-only password');
      final confirm = find.widgetWithText(FilledButton, 'Confirm reset');
      await press(tester, confirm);
      expect(
        find.text('The reset code is invalid or expired. Request a new one.'),
        findsOneWidget,
      );
      await enter(tester, 'Reset code', 'synthetic-fresh-code');
      await press(tester, confirm);
      expect(
        find.text('Password reset confirmed. Sign in with your new password.'),
        findsOneWidget,
      );
      expect(find.byKey(const ValueKey('Reset code')), findsNothing);
    },
  );

  testWidgets('workspace selection lists active server grants only', (
    tester,
  ) async {
    final session = sessionFor((request) async {
      if (request.url.path.endsWith('/login')) return response(tokens);
      return response({
        ...patientProfile,
        'account_type': 'DOCTOR',
        'global_patient_id': 'test-linked-identity',
        'is_doctor': false,
        'memberships': [
          {
            'laboratory_id': 'one',
            'laboratory_name': 'TEST Lab',
            'role': 'LAB_ADMIN',
            'is_active': true,
          },
          {
            'laboratory_id': 'two',
            'laboratory_name': 'TEST Lab',
            'role': 'BRANCH_ADMIN',
            'is_active': true,
          },
          {
            'laboratory_id': 'three',
            'laboratory_name': 'TEST Lab',
            'role': 'PATHOLOGIST',
            'is_active': false,
          },
        ],
      });
    });
    addTearDown(session.dispose);
    await tester.pumpWidget(AarogenApp(config: sampleConfig, session: session));
    await tester.pumpAndSettle();
    await session.login('synthetic@example.com', 'Synthetic-only password');
    await tester.pumpAndSettle();
    expect(find.text('Select a workspace'), findsOneWidget);
    expect(find.text('Patient'), findsOneWidget);
    expect(find.textContaining('Lab Owner / Admin'), findsOneWidget);
    expect(find.textContaining('Branch Admin'), findsNothing);
    expect(find.textContaining('Pathologist'), findsNothing);
    expect(find.text('Doctor'), findsNothing);
    expect(
      session.select((
        role: Role.branchAdmin,
        labId: 'two',
        labName: 'TEST Lab',
      )),
      false,
    );
  });
}
