import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';
import '../../core/api_client.dart';
import 'patient_repository.dart';
import 'report_crypto.dart';

final class PatientVault extends ChangeNotifier {
  PatientVault(this.repository, {this.storage = const FlutterSecureStorage()});
  final PatientRepository repository;
  final FlutterSecureStorage storage;
  Uint8List? _seed;
  String? _registeredKey;
  int _scope = 0;
  bool _closed = false;
  bool _enrolling = false;
  bool get unlocked => _seed != null;
  bool get canCreate =>
      repository.session.service.api.config.environment.isDevelopment;

  void _check(int scope) {
    if (_closed || scope != _scope) {
      throw const ApiFailure(ApiProblem.cancelled);
    }
  }

  Future<({String owner, String? publicKey})> _owner(
    Future<void> cancel,
  ) async {
    final user = object(await repository.request('GET', '/auth/me', cancel));
    final config = repository.session.service.api.config;
    return (
      owner:
          'aarogen.patient.key.${config.environment.name}.${config.apiBase.origin}.${resourceId(user, 'id')}',
      publicKey: optionalField<String>(user, 'patient_public_key'),
    );
  }

  Future<void> unlock(
    String passphrase,
    Future<void> cancel, {
    String? backup,
  }) async {
    final scope = _scope;
    final account = await _owner(cancel);
    final registered = account.publicKey;
    if (registered == null) throw const ApiFailure(ApiProblem.notFound);
    final raw = backup ?? await storage.read(key: account.owner);
    if (raw == null) throw const ApiFailure(ApiProblem.notFound);
    final envelope = PatientKeyEnvelope.parse(raw);
    final seed = await envelope.unlock(passphrase, registered);
    try {
      _check(scope);
      final latest = await _owner(cancel);
      if (latest != account) throw const ApiFailure(ApiProblem.conflict);
      _check(scope);
      if (backup != null) {
        await storage.write(key: account.owner, value: envelope.serialize());
      }
      _check(scope);
      _seed?.fillRange(0, _seed!.length, 0);
      _seed = Uint8List.fromList(seed);
      _registeredKey = registered;
      notifyListeners();
    } finally {
      seed.fillRange(0, seed.length, 0);
    }
  }

  Future<void> create(String passphrase, Future<void> cancel) async {
    if (!canCreate) throw const ApiFailure(ApiProblem.forbidden);
    if (_enrolling) throw const ApiFailure(ApiProblem.conflict);
    _enrolling = true;
    final scope = _scope;
    try {
      final account = await _owner(cancel);
      final current = await storage.read(key: account.owner);
      _check(scope);
      if (account.publicKey case final registered?) {
        if (current == null ||
            PatientKeyEnvelope.parse(current).publicKey !=
                base64Encode(b64Bytes(registered, length: 32))) {
          throw const ApiFailure(ApiProblem.conflict);
        }
        // The earlier request may have committed before its reply was lost.
        await unlock(passphrase, cancel);
        return;
      }
      final envelope = current == null
          ? await PatientKeyEnvelope.create(passphrase)
          : PatientKeyEnvelope.parse(current);
      if (current != null) {
        final seed = await envelope.unlock(passphrase, envelope.publicKey);
        seed.fillRange(0, seed.length, 0);
      }
      _check(scope);
      // Keep the protected retry draft before the public key is sent.
      if (current == null) {
        await storage.write(key: account.owner, value: envelope.serialize());
      }
      _check(scope);
      await repository.request(
        'PUT',
        '/patients/me/public-key',
        cancel,
        json: {'public_key': envelope.publicKey, 'create_only': true},
      );
      _check(scope);
      await unlock(passphrase, cancel);
    } finally {
      _enrolling = false;
    }
  }

  Future<String> export(Future<void> cancel) async {
    final scope = _scope;
    final account = await _owner(cancel);
    final raw = await storage.read(key: account.owner);
    _check(scope);
    if (!unlocked ||
        account.publicKey == null ||
        account.publicKey != _registeredKey ||
        raw == null) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    final envelope = PatientKeyEnvelope.parse(raw);
    if (envelope.publicKey !=
        base64Encode(b64Bytes(account.publicKey!, length: 32))) {
      throw const ApiFailure(ApiProblem.conflict);
    }
    return envelope.serialize();
  }

  Future<Uint8List> openReport(JsonMap report, Future<void> cancel) async {
    final scope = _scope;
    final account = await _owner(cancel);
    final active = _seed;
    _check(scope);
    if (active == null || account.publicKey != _registeredKey) {
      lock();
      throw const ApiFailure(ApiProblem.forbidden);
    }
    final bytes = Uint8List.fromList(active);
    try {
      final bundle = await repository.encryptedReport(
        resourceId(report, 'report_id'),
        cancel,
      );
      _check(scope);
      final pdf = await openVerifiedReport(report, bundle, bytes);
      if (_closed || scope != _scope) {
        pdf.fillRange(0, pdf.length, 0);
        throw const ApiFailure(ApiProblem.cancelled);
      }
      return pdf;
    } finally {
      bytes.fillRange(0, bytes.length, 0);
    }
  }

  void lock() {
    _scope++;
    if (_seed case final bytes?) bytes.fillRange(0, bytes.length, 0);
    _seed = null;
    _registeredKey = null;
    if (!_closed) notifyListeners();
  }

  @override
  void dispose() {
    _closed = true;
    lock();
    super.dispose();
  }
}

class PatientVaultPanel extends StatefulWidget {
  const PatientVaultPanel(this.vault, {super.key});
  final PatientVault vault;

  @override
  State<PatientVaultPanel> createState() => _PatientVaultPanelState();
}

class _PatientVaultPanelState extends State<PatientVaultPanel> {
  final _cancel = Completer<void>();
  final _password = TextEditingController();
  final _backup = TextEditingController();
  bool _busy = false;
  String? _export;
  String? _message;

  @override
  void initState() {
    super.initState();
    widget.vault.addListener(_clearWhenLocked);
  }

  void _clearWhenLocked() {
    if (widget.vault.unlocked) return;
    setState(() {
      _export = null;
      _password.clear();
      _backup.clear();
    });
  }

  @override
  void dispose() {
    widget.vault.removeListener(_clearWhenLocked);
    _cancel.complete();
    _password.dispose();
    _backup.dispose();
    super.dispose();
  }

  Future<void> _action(Future<void> Function() action) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await action();
    } on ApiFailure catch (error) {
      if (mounted) {
        setState(() => _message = Words.of(context).problem(error.problem));
      }
    } catch (_) {
      if (mounted) {
        setState(
          () => _message = Words.of(context)(
            'Unlock failed. Check the passphrase and encrypted backup.',
          ),
        );
      }
    } finally {
      if (mounted) {
        setState(() {
          _busy = false;
          _password.clear();
          _backup.clear();
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    return ListenableBuilder(
      listenable: widget.vault,
      builder: (context, _) => ExpansionTile(
        title: Text(words('Report encryption key')),
        subtitle: Text(words(widget.vault.unlocked ? 'Unlocked' : 'Locked')),
        children: [
          Text(
            words(
              'Health ID recovery does not restore encryption keys. Keep the original passphrase and encrypted backup to read historical reports.',
            ),
          ),
          if (_message != null) Text(_message!),
          if (_busy) const LinearProgressIndicator(),
          if (widget.vault.unlocked) ...[
            OutlinedButton(
              onPressed: _busy
                  ? null
                  : () => _action(() async {
                      final backup = await widget.vault.export(_cancel.future);
                      if (mounted) setState(() => _export = backup);
                    }),
              child: Text(words('Show encrypted backup')),
            ),
            if (_export case final backup?) ...[
              SelectableText(backup),
              OutlinedButton(
                onPressed: () => setState(() => _export = null),
                child: Text(words('Close encrypted backup')),
              ),
            ],
            OutlinedButton(
              onPressed: _busy
                  ? null
                  : () {
                      setState(() => _export = null);
                      widget.vault.lock();
                    },
              child: Text(words('Lock key')),
            ),
          ] else ...[
            TextField(
              controller: _password,
              enabled: !_busy,
              obscureText: true,
              autocorrect: false,
              enableSuggestions: false,
              maxLength: 512,
              decoration: InputDecoration(labelText: words('Vault passphrase')),
            ),
            TextField(
              controller: _backup,
              enabled: !_busy,
              maxLength: 8192,
              autocorrect: false,
              enableSuggestions: false,
              minLines: 1,
              maxLines: 3,
              decoration: InputDecoration(
                labelText: words('Encrypted backup JSON'),
              ),
            ),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                OutlinedButton(
                  onPressed: _busy
                      ? null
                      : () => _action(
                          () => widget.vault.unlock(
                            _password.text,
                            _cancel.future,
                          ),
                        ),
                  child: Text(words('Unlock saved key')),
                ),
                OutlinedButton(
                  onPressed: _busy
                      ? null
                      : () => _action(
                          () => widget.vault.unlock(
                            _password.text,
                            _cancel.future,
                            backup: _backup.text.trim(),
                          ),
                        ),
                  child: Text(words('Import encrypted backup')),
                ),
                if (widget.vault.canCreate)
                  OutlinedButton(
                    onPressed: _busy
                        ? null
                        : () => _action(
                            () => widget.vault.create(
                              _password.text,
                              _cancel.future,
                            ),
                          ),
                    child: Text(words('Create first key')),
                  ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}
