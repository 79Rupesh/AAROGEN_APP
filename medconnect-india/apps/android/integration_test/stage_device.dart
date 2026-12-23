// TEST ONLY. One debug build for two independently launched, nonce-bound tests.
import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:integration_test/integration_test.dart';

import 'doctor004_test.dart' as review;
import 'integration_booking_test.dart' as booking;
import 'lab002_fixture.dart';

void main() {
  if (!kDebugMode ||
      !const bool.fromEnvironment('BIFIX_PREBUILT') ||
      !const bool.fromEnvironment('BIFIX_RESERVE') ||
      !const bool.fromEnvironment('AAROGEN_ANDROID004_LIVE') ||
      !const bool.fromEnvironment('AAROGEN_ANDROID005_LIVE') ||
      !const bool.fromEnvironment('AAROGEN_CLINICAL005_LIVE') ||
      !const bool.fromEnvironment('AAROGEN_ANDROID006_LIVE') ||
      !const bool.fromEnvironment('AAROGEN_ANDROID007_LIVE') ||
      const String.fromEnvironment('AAROGEN_ENV') != 'sandbox' ||
      const String.fromEnvironment('AAROGEN_API_BASE_URL') !=
          'https://127.0.0.1:18443') {
    throw StateError('TEST ONLY build required');
  }
  const base = '/data/data/com.aarogen.health/cache';
  final input = File('$base/aarogen-lab002-18443.json');
  final data = jsonDecode(input.readAsStringSync()) as Map<String, dynamic>;
  final nonce = data['nonce'] as String;
  final phase = data['phase'] as String;
  if (!RegExp(r'^[a-f0-9]{32}$').hasMatch(nonce) ||
      !const {'reserve', 'review', 'pending', 'recover', 'receipt'}.contains(phase)) {
    throw StateError('TEST ONLY invalid stage');
  }
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  binding.allTestsPassed.future.then((ok) {
    final status = ok && scenarioComplete ? 'PASS' : 'FAIL';
    final result = File('$base/result-$nonce.tmp');
    result.writeAsStringSync('$nonce $status', flush: true);
    result.renameSync('$base/result-$nonce');
  });
  if (phase != 'review') {
    booking.main();
  } else {
    review.main();
  }
}
