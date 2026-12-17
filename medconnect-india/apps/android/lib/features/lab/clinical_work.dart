part of 'lab_workspace.dart';

extension _ClinicalWork on _LabState {
  Widget policySummary(JsonMap rule) {
    final spec = object(rule['spec']);
    final levels = spec['levels'];
    final terms = <String>[
      [
        rule['stage'],
        rule['serial'],
        rule['code'],
      ].whereType<String>().join(' · '),
      if (levels is List)
        '${w("Control levels")} · ${levels.whereType<String>().join(", ")}',
      for (final entry in const {
        'effective': 'Effective date',
        'review': 'Review date',
        'frequency_minutes': 'Frequency in minutes',
        'validity_minutes': 'Validity in minutes',
        'acceptance': 'Acceptance',
        'warning': 'Warning disposition',
        'failure': 'Failure disposition',
      }.entries)
        if (spec[entry.key] != null) '${w(entry.value)} · ${spec[entry.key]}',
      if (spec['z_min'] != null && spec['z_max'] != null)
        '${w("Approved interval")} · ${spec["z_min"]} – ${spec["z_max"]}',
    ];
    return card(
      '${spec["sop"]} · ${spec["version"]}',
      terms.join('\n'),
      icon: Icons.policy_outlined,
    );
  }

  List<Widget> quality() => [
    heading('Quality control'),
    if (rules.isEmpty)
      Text(w('No visible policy. Release eligibility is unconfirmed.')),
    for (final rule in rules) policySummary(rule),
  ];

  List<Widget> visits(StaffSite s) => [
    heading('Assigned home visits'),
    if (tasks.isEmpty) Text(w('No records available.')),
    for (final visit in tasks) ...visitActions(visit, s),
  ];
  List<Widget> visitActions(JsonMap v, StaffSite s) {
    final id = resourceId(v, 'booking');
    final detail = '${v["reference"] ?? id} · ${v["phase"]}';
    final path = '/visits/$id';
    return [
      card(
        detail,
        '${v["starts"] ?? ""} ${v["timezone"] ?? ""}',
        icon: Icons.home_outlined,
      ),
      if (v['phase'] == 'ASSIGNED') ...[
        command('Show assigned address', () async {
          final current = api;
          await current.verify(s, offset);
          final result = object(
            await current.get(s, '/bookings/$id/collection-address'),
          );
          address = {'id': id, ...result};
          addressExpiry?.cancel();
          addressExpiry = Timer(const Duration(seconds: 30), () {
            if (mounted) update(() => address = null);
          });
        }),
        if (address?['id'] == id)
          card(
            field<String>(address!, 'address'),
            '${address!["pin"]}',
            icon: Icons.pin_drop_outlined,
            tap: () => update(() => address = null),
          ),
        action(
          'Confirm collection',
          () => begin('Confirm collection', detail, ['Patient Health ID'], (
            api,
            s,
            v,
            request,
          ) async {
            await api.change(s, '$path/collect', {
              'health_id': healthId(v['Patient Health ID']!),
            });
          }),
        ),
        action(
          'Record failed visit',
          () => begin('Record failed visit', detail, ['Reason'], (
            api,
            s,
            v,
            request,
          ) async {
            await api.change(s, '$path/fail', {'reason': v['Reason']});
          }),
        ),
      ],
      if (v['phase'] == 'COLLECTED')
        action(
          'Confirm handoff',
          () =>
              begin('Confirm handoff', detail, [], (api, s, v, request) async {
                await api.change(s, '$path/handoff', {});
              }),
        ),
    ];
  }

  void selectSample(String raw) {
    final code = sampleLabel(raw);
    if (!tasks.any((t) => t['barcode'] == code)) {
      throw const ApiFailure(ApiProblem.notFound);
    }
    update(() => scan = code);
  }

  List<Widget> bench(StaffSite s) => [
    heading('Assigned samples'),
    HealthCardScanner(session, onSample: selectSample),
    if (scan != null)
      action('Show all samples', () => update(() => scan = null)),
    if (tasks.isEmpty) Text(w('No records available.')),
    for (final task in tasks)
      if (scan == null || task['barcode'] == scan) ...benchActions(task),
    ...correctionActions(s),
    ...quality(),
    command('Load branch QC controls', () async {
      lots = await api.lots(s);
      if (lots.isEmpty) notice = 'No records available.';
    }),
    if (controlOutcome != null) Text('${w("QC outcome")} · $controlOutcome'),
    for (final lot in lots)
      action(
        '${lot["serial"]} · ${lot["lot_number"]} · ${lot["control_level"]}',
        () => begin(
          'Record QC run',
          '${lot["serial"]} · ${lot["parameter_code"]} · ${lot["unit"]}',
          ['QC observation'],
          (api, s, v, request) async {
            final observed = double.tryParse(v['QC observation']!);
            if (observed == null || !observed.isFinite) {
              throw const ApiFailure(ApiProblem.validation);
            }
            final result = await api.recordControl(
              s,
              resourceId(lot, 'id'),
              observed,
            );
            controlOutcome = field<String>(result, 'status');
          },
        ),
      ),
  ];
  List<Widget> benchActions(JsonMap task) {
    final barcode = field<String>(task, 'barcode');
    final path = '/bench/${sampleLabel(barcode)}';
    final detail =
        '$barcode · ${task["parameter_name"]} · ${task["unit"] ?? ""}';
    final received = task['sample_status'] == 'RECEIVED_LAB';
    final source = task['analyzer_serial'];
    final value = task['observed'];
    return [
      card(
        detail,
        '${task["order_id"]}\n${task["sample_status"]} · ${task["result_status"]}',
        icon: Icons.science_outlined,
      ),
      if (task['sample_status'] == 'COLLECTED')
        action(
          'Receive sample',
          () => begin('Receive sample', detail, [], (api, s, v, id) async {
            await api.change(s, '$path/receive', {});
          }),
        ),
      if (task['sample_status'] == 'COLLECTED' || received)
        action(
          'Reject sample',
          () =>
              begin('Reject sample', detail, ['Reason'], (api, s, v, id) async {
                await api.change(s, '$path/reject', {'reason': v['Reason']});
              }),
        ),
      if (value != null)
        Text('$value ${task["unit"] ?? ""} · ${source ?? w("Manual entry")}'),
      Text('${w("QC outcome")} · ${task["qc_outcome"] ?? w("Not evaluated")}'),
      if (received && task['result_status'] == 'RAW_MACHINE_UNVERIFIED') ...[
        for (final analyzer in [if (source == null) false, true])
          action(
            analyzer ? 'Analyzer result' : 'Manual entry',
            () => begin(
              analyzer ? 'Analyzer result' : 'Manual entry',
              detail,
              ['Observed value', if (analyzer) 'Analyzer serial'],
              (api, s, v, id) async {
                final raw = v['Observed value']!;
                final numeric = double.tryParse(raw);
                if (raw.length > 64 || (numeric != null && !numeric.isFinite)) {
                  throw const ApiFailure(ApiProblem.validation);
                }
                await api.change(s, '$path/result', {
                  'barcode': barcode,
                  'parameter_code': task['parameter_code'],
                  'parameter_name': task['parameter_name'],
                  'unit': task['unit'],
                  'raw_value': raw,
                  'numeric_value': ?numeric,
                  if (analyzer) 'analyzer_serial': v['Analyzer serial'],
                });
              },
            ),
          ),
        if (value != null && value.toString().isNotEmpty)
          action(
            'Submit technical review',
            () => begin(
              'Submit technical review',
              '$detail · $value · ${source ?? w("Manual entry")}',
              [],
              (api, s, v, id) async {
                await api.change(s, '$path/review', {
                  'result_ids': [resourceId(task, 'result_id')],
                });
              },
            ),
          ),
      ],
    ];
  }

  List<Widget> reviewTasks(StaffSite s) => [
    heading('Assigned reviews'),
    Text(
      w(
        'An authorized workstation is required for clinical review, signing and release.',
      ),
    ),
    if (tasks.isEmpty) Text(w('No records available.')),
    for (final t in tasks)
      card(
        [
          '${t["purpose"]} · ${t["status"]}',
          if (t['correction_stage'] != null)
            '${w("Report corrections")} · ${w(t["correction_stage"] as String)}',
        ].join('\n'),
        '${t["id"]}\n${t["expires_at"]}',
        icon: Icons.lock_outline,
      ),
    for (final c in cases) card('${c["order_number"]}', '${c["status"]}'),
    ...quality(),
  ];
}
