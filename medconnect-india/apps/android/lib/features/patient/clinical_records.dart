import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';

import 'package:cryptography/cryptography.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';
import '../../core/api_client.dart';
import 'booking_repository.dart';
import 'patient_repository.dart';
import 'private_pdf.dart';

String prescriptionPayload(JsonMap rx, String hash) =>
    'RX|${rx["prescription_number"]}|v${rx["version"]}|$hash|${rx["doctor_user_id"]}|${rx["global_patient_id"]}';

/// The authenticated API supplies the signer public key. The document is
/// decrypted by FastAPI, then checked again before native rendering.
Future<Uint8List> verifiedPrescription(JsonMap rx, JsonMap doc) async {
  const invalid = ApiFailure(ApiProblem.invalidResponse);
  if (doc['prescription_id'] != resourceId(rx, 'id') ||
      doc['version'] != rx['version'] ||
      doc['prescription_number'] != rx['prescription_number'] ||
      doc['status'] != rx['status'] ||
      rx['status'] != 'SIGNED' ||
      doc['signature_status'] != 'VERIFIED_SIGNATURE') {
    throw invalid;
  }
  final encoded = field<String>(doc, 'pdf_b64');
  if (encoded.length > 16000000) throw invalid;
  final bytes = base64Decode(encoded);
  try {
    final digest = (await Sha256().hash(bytes)).bytes
        .map((b) => b.toRadixString(16).padLeft(2, '0'))
        .join();
    final key = field<String>(doc, 'signer_public_key_hex');
    if (bytes.length < 5 ||
        ascii.decode(bytes.sublist(0, 5)) != '%PDF-' ||
        digest != rx['pdf_sha256'] ||
        digest != doc['pdf_sha256'] ||
        !RegExp(r'^[a-fA-F0-9]{64}$').hasMatch(key)) {
      throw invalid;
    }
    final pub = SimplePublicKey([
      for (int i = 0; i < 64; i += 2)
        int.parse(key.substring(i, i + 2), radix: 16),
    ], type: KeyPairType.ed25519);
    if (!await Ed25519().verify(
      utf8.encode(prescriptionPayload(rx, digest)),
      signature: Signature(
        base64Decode(field<String>(rx, 'signature_ed25519')),
        publicKey: pub,
      ),
    )) {
      throw invalid;
    }
    return bytes;
  } catch (_) {
    bytes.fillRange(0, bytes.length, 0);
    throw invalid;
  }
}

class ClinicalRecords extends StatefulWidget {
  const ClinicalRecords(this.repository, {super.key});
  final PatientRepository repository;
  @override
  State<ClinicalRecords> createState() => _ClinicalRecordsState();
}

class _ClinicalRecordsState extends State<ClinicalRecords>
    with WidgetsBindingObserver {
  PatientRepository get repo => widget.repository;
  final stop = Completer<void>();
  List<JsonMap> notes = [], rx = [], visits = [], slots = [];
  JsonMap? choice;
  Uint8List? pdf;
  ApiProblem? error;
  bool busy = false;
  int generation = 0;
  String? operation;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    unawaited(run(refresh));
  }

  void wipe() {
    final data = pdf;
    data?.fillRange(0, data.length, 0);
    pdf = null;
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused ||
        state == AppLifecycleState.hidden) {
      generation++;
      setState(wipe);
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    stop.complete();
    wipe();
    super.dispose();
  }

  Future<void> run(Future<void> Function() work) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await work();
    } catch (e) {
      error = e is ApiFailure ? e.problem : ApiProblem.invalidResponse;
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> refresh() async {
    notes = await repo.consultations(stop.future);
    rx = await repo.prescriptions(stop.future);
    visits = await repo.doctorAppointments(stop.future);
    choice = null;
    slots = [];
  }

  Future<void> open(JsonMap row) async {
    final current = generation;
    final doc = await repo.prescriptionPdf(resourceId(row, 'id'), stop.future);
    final bytes = await verifiedPrescription(row, doc);
    if (!mounted || generation != current) {
      bytes.fillRange(0, bytes.length, 0);
      return;
    }
    pdf = bytes;
  }

  @override
  Widget build(BuildContext context) {
    final w = Words.of(context);
    if (pdf != null) {
      return Column(
        children: [
          Text(w('Signature and document integrity verified')),
          OutlinedButton(
            onPressed: () => setState(wipe),
            child: Text(w('Close report')),
          ),
          PrivatePdf(pdf!),
        ],
      );
    }
    final doctors = {
      for (final n in [...notes, ...rx])
        if (n['doctor_user_id'] != null) n['doctor_user_id']: n,
    };
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 12,
      children: [
        if (busy) const LinearProgressIndicator(),
        if (error != null) Text(w.problem(error!)),
        Text(
          w('Digital prescriptions'),
          style: Theme.of(context).textTheme.titleLarge,
        ),
        for (final r in rx)
          ListTile(
            title: Text('${r["prescription_number"]} · ${r["status"]}'),
            subtitle: Text('${r["doctor_name"]} · v${r["version"]}'),
            enabled: !busy && r['status'] == 'SIGNED',
            onTap: () => run(() => open(r)),
          ),
        if (rx.isEmpty && !busy) Text(w('No records available.')),
        Text(w('Consultations'), style: Theme.of(context).textTheme.titleLarge),
        for (final n in notes)
          ExpansionTile(
            title: Text('${n["doctor_name"]} · ${n["status"]}'),
            subtitle: Text('${n["consultation_date"]}'),
            children: [
              for (final entry in object(n['payload']).entries)
                if (entry.value != null && entry.value != '')
                  ListTile(
                    title: Text(w(entry.key)),
                    subtitle: Text('${entry.value}'),
                  ),
            ],
          ),
        Text(
          w('Doctor appointments'),
          style: Theme.of(context).textTheme.titleLarge,
        ),
        for (final v in visits)
          Text('${v["doctor_name"]} · ${v["slot_start"]} · ${v["status"]}'),
        for (final n in doctors.values)
          OutlinedButton(
            onPressed: busy
                ? null
                : () => run(() async {
                    slots = [];
                    choice = null;
                    slots = await repo.doctorAvailability(
                      resourceId(n, 'doctor_user_id'),
                      stop.future,
                    );
                  }),
            child: Text('${w("Available slots")} · ${n["doctor_name"]}'),
          ),
        for (final s in slots)
          ListTile(
            title: Text('${s["doctor_name"]} · ${s["slot_start"]}'),
            subtitle: Text('${s["slot_end"]}'),
            selected: choice == s,
            onTap: busy
                ? null
                : () => setState(() {
                    choice = s;
                    operation = bookingRequestId();
                  }),
          ),
        if (choice != null)
          FilledButton(
            onPressed: busy
                ? null
                : () => run(() async {
                    await repo.bookDoctorAppointment(
                      resourceId(choice!, 'id'),
                      '',
                      operation!,
                      stop.future,
                    );
                    await refresh();
                  }),
            child: Text(w('Confirm appointment')),
          ),
        OutlinedButton(
          onPressed: busy ? null : () => run(refresh),
          child: Text(w('Refresh')),
        ),
      ],
    );
  }
}
