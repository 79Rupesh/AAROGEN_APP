import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:health/app/configuration.dart';
import 'package:health/core/api_client.dart';
import 'package:health/features/auth/auth_contracts.dart';
import 'package:health/features/auth/auth_service.dart';
import 'package:health/features/auth/session_controller.dart';
import 'package:health/features/lab/health_card_scanner.dart';
import 'package:health/features/patient/document_repository.dart';
import 'package:health/features/patient/documents_screen.dart';
import 'package:health/features/patient/patient_consent.dart';
import 'package:health/features/patient/patient_repository.dart';
import 'package:health/features/patient/patient_vault.dart';
import 'package:health/features/doctor/doctor_repository.dart';
import 'package:health/features/doctor/doctor_vault.dart';
import 'package:health/features/patient/private_pdf.dart';
import 'package:http/http.dart' as http;
import 'package:integration_test/integration_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../test/support.dart';

const _enabled = bool.fromEnvironment('AAROGEN_ANDROID003_FIX');
const _runPhr = bool.fromEnvironment(
  'AAROGEN_ANDROID003_FIX_PHR',
  defaultValue: true,
);
const _tag = String.fromEnvironment('FIX_TAG');
String get _ownerUuid => _value('FIX_OWNER_UUID');
String get _password => _value('FIX_PASSWORD');
String get _passphrase => _value('FIX_PASSPHRASE');
String get _patient => _value('FIX_PATIENT');
String get _staff => _value('FIX_STAFF');
String get _other => _value('FIX_OTHER');
String get _doctor => _value('FIX_DOCTOR');
String get _web => _value('FIX_WEB');
String get _approve => _value('FIX_APPROVE_ID');
String get _reject => _value('FIX_REJECT_ID');
const _title = 'TEST ONLY uploaded through Android';
const _picker = MethodChannel('aarogen/document_picker');

late JsonMap _fixture;
String _value(String key) => field<String>(_fixture, key);

Future<void> _loadFixture() async {
  final file = _mailbox('fixture');
  final deadline = DateTime.now().add(const Duration(seconds: 95));
  while (DateTime.now().isBefore(deadline)) {
    if (await file.exists()) {
      _fixture = object(jsonDecode(await file.readAsString()));
      if (_fixture['label'] != 'TEST ONLY ANDROID-003-FIX') {
        throw StateError('Unexpected test fixture');
      }
      await _mailbox('ready').writeAsString('ready');
      return;
    }
    await Future<void>.delayed(const Duration(milliseconds: 300));
  }
  fail('Synthetic fixture was not delivered');
}

File _mailbox(String suffix) =>
    File('/data/data/com.aarogen.health/cache/$_tag.$suffix');

Matcher _failure(ApiProblem problem) => throwsA(
  isA<ApiFailure>().having((error) => error.problem, 'problem', problem),
);

class _LoseEnrollmentReply extends http.BaseClient {
  final _client = http.Client();
  bool drop = true;
  int requests = 0;

  @override
  Future<http.StreamedResponse> send(http.BaseRequest request) async {
    final isEnrollment =
        request.method == 'PUT' &&
        request.url.path.endsWith('/patients/me/public-key');
    if (isEnrollment) {
      requests++;
      final body = object(jsonDecode((request as http.Request).body));
      expect(body.keys.toSet(), {'public_key', 'create_only'});
      expect(body['create_only'], true);
      expect(base64Decode(field<String>(body, 'public_key')).length, 32);
    }
    final response = await _client.send(request);
    if (isEnrollment && drop) {
      drop = false;
      expect(response.statusCode, 200);
      await response.stream.drain<void>();
      throw http.ClientException('TEST ONLY lost enrollment reply');
    }
    return response;
  }

  @override
  void close() => _client.close();
}

Widget _screen(Widget child) => MaterialApp(
  home: Scaffold(body: SingleChildScrollView(child: child)),
);

Future<void> _wait(
  WidgetTester tester,
  FutureOr<bool> Function() ready,
  String label,
) async {
  final end = DateTime.now().add(const Duration(seconds: 65));
  while (DateTime.now().isBefore(end)) {
    await tester.pump(const Duration(milliseconds: 150));
    if (await ready()) return;
    await Future<void>.delayed(const Duration(milliseconds: 150));
  }
  fail('Timed out waiting for $label');
}

Future<void> _tap(WidgetTester tester, Finder finder, String label) async {
  await _wait(tester, () => finder.evaluate().isNotEmpty, label);
  FocusManager.instance.primaryFocus?.unfocus();
  await tester.pump(const Duration(milliseconds: 250));
  await tester.ensureVisible(finder);
  await tester.tap(finder);
  await tester.pump();
}

Future<SessionController> _login(
  AuthService auth,
  SessionStore store,
  String email,
  Role role,
) async {
  final session = SessionController(auth, store);
  addTearDown(session.dispose);
  await session.restore();
  await session.login(email, _password);
  if (session.state == SessionState.selecting) {
    session.select(
      session.profile!.workspaces.singleWhere((item) => item.role == role),
    );
  }
  expect(session.state, SessionState.ready, reason: session.problem?.name);
  expect(session.workspace?.role, role);
  return session;
}

Future<String> _decode(
  MobileScannerController scanner,
  String name,
  String image,
) async {
  final file = _mailbox('$name.png');
  try {
    await file.writeAsBytes(base64Decode(image));
    final capture = await scanner.analyzeImage(
      file.path,
      formats: [BarcodeFormat.qrCode],
    );
    return capture!.barcodes.single.rawValue!;
  } finally {
    if (await file.exists()) await file.delete();
  }
}

void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  testWidgets('native closure uses main FastAPI, PHR and the system picker', (
    tester,
  ) async {
    await _loadFixture();
    final config = AppConfig.fromBuild();
    final transport = _LoseEnrollmentReply();
    addTearDown(transport.close);
    final service = AuthService(
      ApiClient(config, transport, timeout: const Duration(seconds: 35)),
    );
    final cancel = Completer<void>();
    addTearDown(cancel.complete);
    final ownerStore = SecureSessionStore('test-only-$_tag');
    final owner = await _login(service, ownerStore, _patient, Role.patient);
    final repository = PatientRepository(owner);
    final documents = DocumentRepository(repository);
    final isolated = await service.api.request('GET', '/health');
    expect(object(isolated)['environment'], 'testing');
    final other = await _login(service, MemoryStore(), _other, Role.patient);
    final doctor = await _login(service, MemoryStore(), _doctor, Role.doctor);
    await doctor.request(
      'POST',
      '/auth/mfa/verify',
      json: {'code': _value('FIX_RECOVERY')},
    );
    final staff = await _login(
      service,
      MemoryStore(),
      _staff,
      Role.receptionist,
    );
    final web = await _login(service, MemoryStore(), _web, Role.patient);

    final suffix = DateTime.now().microsecondsSinceEpoch;
    final registration = 'android003-fix-$suffix@example.com';
    await service.register(
      AccountRegistration(
        'TEST ONLY Android registration',
        registration,
        _password,
      ),
    );
    final fresh = await _login(
      service,
      MemoryStore(),
      registration,
      Role.patient,
    );
    await fresh.logout();
    expect(fresh.state, SessionState.signedOut);

    if (_runPhr) {
      final ownerId = await documents.owner(cancel.future);
      expect(ownerId == _ownerUuid, true);
      final uploadedRow = find.widgetWithText(ExpansionTile, _title);
      await tester.pumpWidget(_screen(DocumentsScreen(repository)));
      await _tap(tester, find.text('Select a file'), 'system document pick');
      await _wait(
        tester,
        () async =>
            WidgetsBinding.instance.lifecycleState ==
                AppLifecycleState.resumed &&
            await _picker.invokeMethod<bool>('hasSelection', {
                  'owner': documents.selectionOwner(ownerId),
                }) ==
                true,
        'Android selected the synthetic PDF',
      );
      await tester.enterText(find.byType(TextField).first, _title);
      final uploadButton = find.widgetWithText(
        FilledButton,
        'Upload selected file',
      );
      await _wait(
        tester,
        () => uploadButton.evaluate().any(
          (element) => (element.widget as FilledButton).onPressed != null,
        ),
        'document upload enabled',
      );
      await _tap(tester, uploadButton, 'document upload action');
      await _wait(
        tester,
        () => uploadedRow.evaluate().isNotEmpty,
        'new PHR document',
      );
      await _tap(tester, uploadedRow, 'uploaded document row');
      await _tap(
        tester,
        find.text('Open document'),
        'authorized download action',
      );
      await _wait(
        tester,
        () => find.byType(Image).evaluate().isNotEmpty,
        'native PHR PDF page',
      );
      expect(find.byType(PrivatePdf), findsOneWidget);
      await _tap(tester, find.text('Close document'), 'document viewer close');
      await _wait(
        tester,
        () => find.byType(PrivatePdf).evaluate().isEmpty,
        'PHR viewer cleanup',
      );

      final listed = await documents.list(cancel.future);
      final item = listed.singleWhere((row) => row['title'] == _title);
      final file = await documents.download(item, cancel.future);
      try {
        final prepared = await PreparedDocument.fromBytes(
          ownerId,
          _title,
          file.contentType,
          file.bytes,
        );
        expect(prepared.digest, _value('FIX_PDF_DIGEST'));
        final repeated = await documents.upload(prepared, cancel.future);
        expect(repeated['document_id'] == item['document_id'], true);
        expect(
          (await documents.list(cancel.future))
              .where((row) => row['title'] == _title)
              .length,
          1,
        );

        final path = '/phr/patients/$_ownerUuid/documents';
        final docPath = '$path/${resourceId(item, 'document_id')}';
        await expectLater(
          other.request('GET', path, phr: true),
          _failure(ApiProblem.forbidden),
        );
        await expectLater(
          other.request('POST', '$docPath/download-authorization', phr: true),
          throwsA(
            isA<ApiFailure>().having(
              (error) => error.problem,
              'ownership',
              isIn([ApiProblem.forbidden, ApiProblem.notFound]),
            ),
          ),
        );
        final grant = object(
          await owner.request(
            'POST',
            '$docPath/download-authorization',
            phr: true,
          ),
        );
        final token = field<String>(grant, 'token');
        await expectLater(
          other.request(
            'GET',
            '$docPath/download',
            phr: true,
            documentGrant: token,
          ),
          throwsA(
            isA<ApiFailure>().having(
              (error) => error.problem,
              'owner grant',
              isIn([ApiProblem.forbidden, ApiProblem.notFound]),
            ),
          ),
        );
        final once = await owner.request(
          'GET',
          '$docPath/download',
          phr: true,
          documentGrant: token,
        ) as PrivateDocument;
        once.bytes.fillRange(0, once.bytes.length, 0);
        await expectLater(
          owner.request(
            'GET',
            '$docPath/download',
            phr: true,
            documentGrant: token,
          ),
          _failure(ApiProblem.forbidden),
        );
      } finally {
        file.bytes.fillRange(0, file.bytes.length, 0);
      }
      debugPrint(
        'Android PHR selection, upload, download and ownership checks passed.',
      );
    }

    Future<JsonMap> grant(String id) async =>
        (await repository.consents(cancel.future))
            .singleWhere((row) => row['id'] == id);
    final pending = await grant(_approve);
    expect(pending['status'], 'PENDING');
    await expectLater(
      PatientRepository(other).consentAction(pending, 'approve', cancel.future),
      _failure(ApiProblem.forbidden),
    );
    expect(await doctor.get('/doctors/patients'), isEmpty);
    await tester.pumpWidget(_screen(PatientConsent(repository)));
    await _tap(
      tester,
      find.byKey(ValueKey<Object?>(_approve)),
      'pending consent row',
    );
    expect(find.text('TEST ONLY approve and revoke'), findsOneWidget);
    await _tap(tester, find.text('Approve'), 'approve action');
    await _tap(tester, find.text('Confirm'), 'approval confirmation');
    await _wait(
      tester,
      () => find.textContaining('ACTIVE').evaluate().isNotEmpty,
      'server-confirmed approval',
    );
    final active = await grant(_approve);
    expect(active['scope'], pending['scope']);
    expect(active['clinical_access'], false);
    expect(await doctor.get('/doctors/patients'), isNotEmpty);
    await _tap(
      tester,
      find.byKey(ValueKey<Object?>(_reject)),
      'second pending consent row',
    );
    await _tap(tester, find.text('Reject'), 'reject action');
    await _tap(tester, find.text('Confirm'), 'rejection confirmation');
    await _wait(
      tester,
      () => find.textContaining('REJECTED').evaluate().isNotEmpty,
      'server-confirmed rejection',
    );
    await _tap(
      tester,
      find.byKey(ValueKey<Object?>(_approve)),
      'active consent row',
    );
    await _tap(tester, find.text('Revoke'), 'revoke action');
    await _tap(tester, find.text('Confirm'), 'revocation confirmation');
    await _wait(
      tester,
      () => find.textContaining('REVOKED').evaluate().isNotEmpty,
      'server-confirmed revocation',
    );
    expect((await grant(_approve))['status'], 'REVOKED');
    expect((await grant(_reject))['status'], 'REJECTED');
    expect(await doctor.get('/doctors/patients'), isEmpty);
    final history = await repository.accessHistory(cancel.future);
    expect(
      history.map((event) => event['event_type']),
      containsAll([
        'CONSENT_GRANT_APPROVED',
        'CONSENT_GRANT_REJECTED',
        'CONSENT_GRANT_REVOKED',
      ]),
    );

    debugPrint(
      'Main FastAPI consent lifecycle and doctor access checks passed.',
    );
    await _mailbox('expire').writeAsString('expire');
    await _wait(
      tester,
      _mailbox('expired').exists,
      'disposable database expiry',
    );
    await other.revalidate();
    expect(other.state, SessionState.signedOut);
    expect(other.problem, ApiProblem.sessionExpired);
    await other.login(_other, _password);
    expect(other.state, SessionState.ready);

    debugPrint('Android expired session recovery passed.');
    final vault = PatientVault(repository);
    addTearDown(vault.dispose);
    await expectLater(
      vault.create(_passphrase, cancel.future),
      _failure(ApiProblem.network),
    );
    expect(transport.requests, 1);
    expect(vault.unlocked, false);
    await vault.create(_passphrase, cancel.future);
    expect(transport.requests, 1);
    expect(vault.unlocked, true);
    final backup = await vault.export(cancel.future);
    final otherKey = field<String>(
      object(jsonDecode(_value('FIX_WEB_ENVELOPE'))),
      'publicKey',
    );
    await expectLater(
      owner.request(
        'PUT',
        '/patients/me/public-key',
        json: {'public_key': otherKey, 'create_only': true},
      ),
      _failure(ApiProblem.conflict),
    );
    await _mailbox('backup').writeAsString(backup);
    vault.lock();
    await vault.unlock(_passphrase, cancel.future, backup: backup);
    expect(vault.unlocked, true);
    vault.lock();
    await expectLater(
      vault.unlock('TEST ONLY wrong', cancel.future, backup: backup),
      throwsA(anything),
    );
    expect(vault.unlocked, false);
    final envelope = object(jsonDecode(backup));
    final cipher = base64Decode(field<String>(envelope, 'ciphertext'));
    cipher[0] ^= 1;
    await expectLater(
      vault.unlock(
        _passphrase,
        cancel.future,
        backup: jsonEncode({...envelope, 'ciphertext': base64Encode(cipher)}),
      ),
      throwsA(anything),
    );
    await expectLater(
      vault.unlock(
        _passphrase,
        cancel.future,
        backup: jsonEncode({...envelope, 'version': '9.9'}),
      ),
      throwsA(anything),
    );
    expect(vault.unlocked, false);
    final webVault = PatientVault(PatientRepository(web));
    addTearDown(webVault.dispose);
    await webVault.unlock(
      _value('FIX_WEB_PASSPHRASE'),
      cancel.future,
      backup: _value('FIX_WEB_ENVELOPE'),
    );
    expect(webVault.unlocked, true);
    await expectLater(
      webVault.unlock(_passphrase, cancel.future, backup: backup),
      throwsA(anything),
    );

    expect(webVault.unlocked, true);
    debugPrint(
      'Native first enrollment, lost-response recovery and encrypted backup checks passed.',
    );
    final scanner = MobileScannerController(
      autoStart: false,
      formats: [BarcodeFormat.qrCode],
    );
    addTearDown(scanner.dispose);
    final valid = await _decode(scanner, 'valid', _value('FIX_QR_VALID'));
    final card = await repository.card(cancel.future);
    final resolved = await resolveHealthCard(staff, valid, cancel.future);
    expect(resolved['healthId'] == card.healthId, true);
    await expectLater(
      resolveHealthCard(owner, valid, cancel.future),
      _failure(ApiProblem.forbidden),
    );
    await expectLater(
      owner.request(
        'POST',
        '/patients/qr/resolve',
        json: {'pid': card.healthId},
      ),
      _failure(ApiProblem.forbidden),
    );
    for (final (name, encoded, expected) in [
      ('malformed', _value('FIX_QR_MALFORMED'), ApiProblem.validation),
      ('unsupported', _value('FIX_QR_UNSUPPORTED'), ApiProblem.validation),
      ('checksum', _value('FIX_QR_CHECKSUM'), ApiProblem.validation),
      ('blocked', _value('FIX_QR_BLOCKED'), ApiProblem.forbidden),
    ]) {
      final raw = await _decode(scanner, name, encoded);
      await expectLater(
        resolveHealthCard(staff, raw, cancel.future),
        _failure(expected),
      );
    }
    await tester.pumpWidget(_screen(HealthCardScanner(staff)));
    await _tap(
      tester,
      find.text('Scan Health ID'),
      'camera permission request',
    );
    await _wait(
      tester,
      () => find
          .textContaining('Camera access was denied.')
          .evaluate()
          .isNotEmpty,
      'Android camera permission denial',
    );
    await _tap(tester, find.text('Close scanner'), 'camera cleanup');

    // This verified TEST ONLY clinician has no prior key. Exercise the
    // Android-to-FastAPI proof with a separate account from the browser import.
    final clinician = DoctorRepository(doctor);
    final me = await clinician.profile();
    expect(me['encryption_key'], isNull);
    final doctorVault = DoctorVault(clinician, field<String>(me, 'user_id'));
    try {
      await doctorVault.unlock(_passphrase, enroll: true);
      final encrypted = await doctorVault.export();
      doctorVault.lock();
      await doctorVault.unlock(_passphrase, backup: encrypted);
      expect(doctorVault.unlocked, isTrue);
      await expectLater(
        doctorVault.unlock(_passphrase, enroll: true),
        throwsA(isA<ApiFailure>()),
      );
      expect(doctorVault.unlocked, isFalse);
      debugPrint(
        'TEST ONLY Android doctor key proof, backup and rotation refusal passed.',
      );
    } finally {
      doctorVault.lock();
      clinician.dispose();
    }
    for (final session in [other, doctor, staff, web]) {
      await session.logout();
    }
    await _mailbox('native-passed').writeAsString('passed');
    // The closure runner force-stops this login before the separate restart test.
  }, skip: !_enabled);

  testWidgets('restart restores the session and imports the encrypted backup', (
    tester,
  ) async {
    await _loadFixture();
    final config = AppConfig.fromBuild();
    final api = ApiClient(
      config,
      http.Client(),
      timeout: const Duration(seconds: 35),
    );
    final session = SessionController(
      AuthService(api),
      SecureSessionStore('test-only-$_tag'),
    );
    final vault = PatientVault(PatientRepository(session));
    final cancel = Completer<void>();
    addTearDown(cancel.complete);
    addTearDown(vault.dispose);
    addTearDown(session.dispose);
    addTearDown(api.close);
    await session.restore();
    expect(session.state, SessionState.ready, reason: session.problem?.name);
    expect(vault.unlocked, false);
    final backup = await _mailbox('backup').readAsString();
    await vault.unlock(_passphrase, cancel.future, backup: backup);
    expect(await vault.export(cancel.future), backup);
    vault.lock();
    await session.logout();
    expect(session.state, SessionState.signedOut);
    await _mailbox('restart-passed').writeAsString('passed');
  }, skip: !_enabled);
}
