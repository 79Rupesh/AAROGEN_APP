import 'dart:convert';
import 'dart:io';

import 'package:health/core/api_client.dart';

Future<JsonMap> readLabFixture() async {
  const port = String.fromEnvironment('AAROGEN_ANDROID003_FIXTURE_PORT');
  if (int.tryParse(port) == null) {
    throw StateError('A disposable LAB-002 device fixture is required');
  }
  final file = File(
    '/data/data/com.aarogen.health/cache/aarogen-lab002-$port.json',
  );
  final deadline = DateTime.now().add(const Duration(seconds: 90));
  while (DateTime.now().isBefore(deadline)) {
    if (await file.exists()) {
      return object(jsonDecode(await file.readAsString()));
    }
    await Future<void>.delayed(const Duration(milliseconds: 250));
  }
  throw StateError('LAB-002 device fixture was not delivered');
}

// Only a test reaching its final assertion can signal success to the staged driver.
bool scenarioComplete = false;
