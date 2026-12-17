import 'dart:async';
import 'dart:convert';

import 'package:material_ui/material_ui.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

import '../../app/strings.dart';
import '../../core/api_client.dart';
import '../auth/session_controller.dart';

const _issuer = 'MedConnect India National Network';
const _types = {'MEDCONNECT_PATIENT_CARD', 'AAROGEN_PATIENT_CARD'};

String scannedHealthId(String raw) {
  if (raw.length > 512) throw const ApiFailure(ApiProblem.validation);
  try {
    final decoded = jsonDecode(raw);
    if (decoded is Map<String, Object?> &&
        decoded.length == 4 &&
        decoded['v'] == 1 &&
        _types.contains(decoded['type']) &&
        decoded['issuer'] == _issuer &&
        decoded['pid'] is String) {
      final id = (decoded['pid'] as String).trim().toUpperCase();
      if (RegExp(r'^[0-9]{14}$').hasMatch(id) ||
          RegExp(
            r'^MC-P-(?:[2-9A-HJ-NP-Z]{5}-){4}[2-9A-HJ-NP-Z]{6}-[2-9A-HJ-NP-Z]$',
          ).hasMatch(id)) {
        return id;
      }
    }
  } on FormatException {
    // Surface a generic validation error without retaining the scan content.
  }
  throw const ApiFailure(ApiProblem.validation);
}

Future<JsonMap> resolveHealthCard(
  SessionController session,
  String raw,
  Future<void> cancel,
) async {
  if (session.workspace?.labId == null) {
    throw const ApiFailure(ApiProblem.forbidden);
  }
  final id = scannedHealthId(raw);
  final checked = object(
    await session.request(
      'POST',
      '/patients/qr/resolve',
      cancel: cancel,
      json: {'pid': id},
    ),
  );
  final healthId = field<String>(checked, 'permanent_patient_id');
  if (checked['valid'] != true ||
      checked['consent_required'] != true ||
      !RegExp(r'^[0-9]{14}$').hasMatch(healthId) ||
      (!id.startsWith('MC-') && healthId != id)) {
    throw const ApiFailure(ApiProblem.invalidResponse);
  }
  if (checked['card_status'] != 'ACTIVE') {
    throw const ApiFailure(ApiProblem.forbidden);
  }
  return {'healthId': healthId, 'name': field<String>(checked, 'patient_name')};
}

class HealthCardScanner extends StatefulWidget {
  const HealthCardScanner(
    this.session, {
    super.key,
    this.resolver,
    this.onSample,
  });
  final Future<JsonMap> Function(String)? resolver;
  final void Function(String)? onSample;

  final SessionController session;

  @override
  State<HealthCardScanner> createState() => _HealthCardScannerState();
}

class _HealthCardScannerState extends State<HealthCardScanner>
    with WidgetsBindingObserver {
  MobileScannerController? _camera;
  Completer<void> _cancel = Completer<void>();
  JsonMap? _identity;
  ApiProblem? _error;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  void _close() {
    _cancel.complete();
    _cancel = Completer<void>();
    final camera = _camera;
    _camera = null;
    if (camera != null) unawaited(camera.dispose());
    _identity = null;
    _error = null;
    _busy = false;
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused ||
        state == AppLifecycleState.hidden ||
        state == AppLifecycleState.detached) {
      setState(_close);
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _close();
    super.dispose();
  }

  Future<void> _scan(BarcodeCapture capture) async {
    if (_camera == null || _busy || !mounted) return;
    final candidates = capture.barcodes
        .where(
          (code) =>
              (widget.onSample != null ||
                  code.format == BarcodeFormat.qrCode) &&
              code.rawValue != null,
        )
        .map((code) => code.rawValue!)
        .toSet();
    if (candidates.isEmpty) return;
    setState(() {
      _close();
      _busy = true;
    });
    final action = _cancel;
    try {
      if (candidates.length != 1) throw const ApiFailure(ApiProblem.validation);
      if (widget.onSample case final onSample?) {
        onSample(candidates.single);
        return;
      }
      final identity = widget.resolver != null
          ? await widget.resolver!(scannedHealthId(candidates.single))
          : await resolveHealthCard(
              widget.session,
              candidates.single,
              action.future,
            );
      if (mounted && identical(action, _cancel)) {
        setState(() => _identity = identity);
      }
    } on ApiFailure catch (error) {
      if (mounted && identical(action, _cancel)) {
        setState(() => _error = error.problem);
      }
    } finally {
      if (mounted && identical(action, _cancel)) {
        setState(() => _busy = false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 8,
      children: [
        if (_camera case final camera?) ...[
          SizedBox(
            height: 280,
            child: MobileScanner(
              controller: camera,
              onDetect: _scan,
              errorBuilder: (context, error) => Center(
                child: Text(
                  words(
                    error.errorCode == MobileScannerErrorCode.permissionDenied
                        ? 'Camera access was denied. Enable it in Android settings to scan.'
                        : 'The camera is unavailable.',
                  ),
                ),
              ),
            ),
          ),
          OutlinedButton(
            onPressed: () => setState(_close),
            child: Text(words('Close scanner')),
          ),
        ] else
          FilledButton.icon(
            icon: const Icon(Icons.qr_code_scanner),
            label: Text(
              words(widget.onSample == null ? 'Scan Health ID' : 'Scan sample'),
            ),
            onPressed: _busy
                ? null
                : () => setState(() {
                    _close();
                    _camera = MobileScannerController(
                      formats: widget.onSample == null
                          ? const [BarcodeFormat.qrCode]
                          : const [
                              BarcodeFormat.qrCode,
                              BarcodeFormat.code128,
                              BarcodeFormat.code39,
                              BarcodeFormat.dataMatrix,
                            ],
                    );
                  }),
          ),
        if (_busy) const LinearProgressIndicator(),
        if (_error case final issue?)
          Text(
            words(
              issue == ApiProblem.validation
                  ? 'This Health ID QR code is invalid or unsupported.'
                  : words.problem(issue),
            ),
          ),
        if (_identity case final identity?)
          ListTile(
            title: Text(field<String>(identity, 'name')),
            subtitle: Text(field<String>(identity, 'healthId')),
            trailing: IconButton(
              tooltip: words('Clear result'),
              onPressed: () => setState(_close),
              icon: const Icon(Icons.close),
            ),
          ),
        if (_identity != null)
          Text(words('Patient consent is required to access records.')),
      ],
    );
  }
}
