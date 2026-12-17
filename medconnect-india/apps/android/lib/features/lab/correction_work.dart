part of 'lab_workspace.dart';

extension _CorrectionWork on _LabState {
  List<Widget> correctionActions(StaffSite s) {
    final item = correction;
    Future<void> fetch(int offset) async {
      correction = null;
      correctionTasks = [];
      final items = await api.list(
        s,
        '/corrections',
        query: {'offset': '$offset'},
      );
      correctionOffset = offset;
      correctionTasks = items;
      if (items.isEmpty) notice = 'No records available.';
    }

    return [
      heading('Report corrections'),
      command('Load correction work', () => fetch(0)),
      for (final t in correctionTasks)
        command(
          "${t['order_number']} · V${t['version']} · ${w((t['stage'] ?? 'ISSUED') as String)}",
          () async {
            correction = null;
            final record = object(
              await api.get(s, "/corrections/${t['family']}"),
            );
            if (record['role'] != 'AUTHOR' || record['family'] != t['family']) {
              throw const ApiFailure(ApiProblem.forbidden);
            }
            correction = record;
          },
        ),
      if (correctionOffset > 0)
        command('Previous', () => fetch(correctionOffset - 50)),
      if (correctionTasks.length == 50)
        command('Next', () => fetch(correctionOffset + 50)),
      if (item != null) ...correctionDetails(item),
    ];
  }

  List<Widget> correctionDetails(JsonMap item) {
    final stage = field<String>(item, 'stage');
    final category = item['category'];
    final path = "/corrections/${item['family']}";
    final detail =
        "V${item['source_version']} · ${item['source']} · ${w(stage)}";
    Widget edit(
      String title,
      String op,
      List<String> labels, {
      String? kind,
      JsonMap? result,
    }) => action(
      title,
      () => begin(
        title,
        [
          detail,
          if (kind != null) w(kind),
          if (result != null) result['parameter_code'],
        ].join('\n'),
        labels,
        (api, s, v, id) async {
          final payload = <String, Object?>{
            'action': op,
            if (op == 'REQUEST') ...{
              'request_id': id,
              'source': item['source'],
              'source_version': item['source_version'],
              'digest': item['digest'],
              'category': kind,
            } else ...{
              'request_id': item['request_id'],
              'revision': item['revision'],
            },
            if (v.containsKey('Reason')) 'reason': v['Reason'],
          };
          if (op == 'SAVE') {
            final changes = {...object(item['changes'])};
            if (result != null) {
              final flag = v['Reviewed flag'];
              if (!const {
                'UNASSESSED',
                'NORMAL',
                'LOW',
                'HIGH',
                'CRITICAL_PANIC',
              }.contains(flag)) {
                throw const ApiFailure(ApiProblem.validation);
              }
              changes[field<String>(result, 'id')] = {
                'value': v['Proposed result'],
                'flag': flag,
              };
            }
            payload['notice'] = v['Amendment notice'];
            payload['changes'] = [
              for (final e in changes.entries)
                {'result_id': e.key, ...object(e.value)},
            ];
          }
          await api.change(s, path, payload);
        },
      ),
    );
    final editable =
        (stage == 'ACCEPTED' || stage == 'DRAFT') &&
        const {'CLINICAL', 'ADMINISTRATIVE'}.contains(category);
    return [
      card(detail, category == null ? '' : w(category as String)),
      for (final h in rows(item['history'], (e) => e))
        Text("${w(h['stage'] as String)} · ${h['at']} ${h['reason'] ?? ''}"),
      if (item['notice'] case final String proposed) Text(proposed),
      if (const {'ISSUED', 'REJECTED', 'RELEASED'}.contains(stage))
        for (final kind in [
          'CLINICAL',
          'ADMINISTRATIVE',
          'WITHDRAWAL',
          'IDENTITY_INCIDENT',
        ])
          edit(kind, 'REQUEST', ['Reason'], kind: kind),
      if (stage == 'CLARIFY')
        edit('Provide clarification', 'ANSWER', ['Reason']),
      if (editable) ...[
        for (final r in rows(item['results'], (e) => e)) ...[
          card(
            "${r['parameter_code']} · ${r['clinical_value']} ${r['unit']} · ${r['flag']}",
            "${r['barcode']} · ${r['serial']}",
          ),
          if (object(item['changes'])[r['id']] case final Map proposed)
            Text(
              "${w('Proposed result')} · ${proposed['value']} · ${proposed['flag']}",
            ),
          if (category == 'CLINICAL') ...[
            const Text('UNASSESSED / NORMAL / LOW / HIGH / CRITICAL_PANIC'),
            edit('Change result', 'SAVE', [
              'Amendment notice',
              'Proposed result',
              'Reviewed flag',
            ], result: r),
          ],
        ],
        edit('Save notice', 'SAVE', ['Amendment notice']),
        if (stage == 'DRAFT') edit('Submit amendment for review', 'SUBMIT', []),
      ],
    ];
  }
}
