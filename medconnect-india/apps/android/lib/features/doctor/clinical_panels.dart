part of 'doctor_workspace.dart';

const _fields = {
  'Consultation': ['complaint', 'findings'],
  'Clinical note': ['assessment', 'advice'],
  'Diagnosis': ['diagnosis', 'code', 'notes'],
  'Prescription': [
    'name',
    'strength',
    'dosage',
    'frequency',
    'duration',
    'instructions',
  ],
};
const _optional = {'advice', 'code', 'notes', 'instructions', 'strength'};

extension _ClinicalPanels on _DoctorState {
  Widget summary() => tile(
    field<String>(grant!, 'full_name'),
    "${grant!['permanent_patient_id']} · ${grant!['disclosing_lab_name']}\n${w(grant!['scope'].toString())} · ${date(grant!['expires_at'])}",
  );
  String describe(JsonMap data) => [
    for (final e in data.entries)
      if (e.key == 'medicines')
        ...rows(e.value, describe)
      else if (e.key != 'kind' && e.value != '')
        '${w(e.key)}  ${e.value}',
  ].join('\n');
  List<Widget> historyPanel() {
    final merged = <String, JsonMap>{
      for (final r in reports) 'report-${r['report_id']}': r,
      for (final e in entries) 'entry-${e['id']}': e,
    };
    String type(JsonMap e) => e.containsKey('report_id')
        ? 'Reports'
        : field<String>(object(e['details']), 'kind');
    DateTime when(JsonMap e) =>
        DateTime.parse((e['signed_at'] ?? e['created_at']).toString())
            .toLocal();
    final filtered =
        merged.values
            .where(
              (e) =>
                  (category == 'All' || type(e) == category) &&
                  apiDay(when(e)).startsWith(value('Date (YYYY-MM-DD)')),
            )
            .toList()
          ..sort((a, b) => when(b).compareTo(when(a)));
    return [
      summary(),
      if (clinicalGrant(grant!)) ...[
        action('New clinical entry', () async {
          await repo.confirm(grant!);
          go(_Page.entry);
        }, icon: Icons.edit_note),
        action('Consultations', () async {
          await repo.confirm(grant!);
          consultations = await repo.consultations(
            consentId: resourceId(grant!, 'consent_id'),
          );
          activeDraftId = null;
          go(_Page.consultations);
        }, icon: Icons.medical_services_outlined),
        action('Digital prescriptions', () async {
          await repo.confirm(grant!);
          prescriptions = await repo.prescriptions(
            consentId: resourceId(grant!, 'consent_id'),
          );
          activeDraftId = null;
          go(_Page.prescriptions);
        }, icon: Icons.receipt_long_outlined),
        action('Appointments', () async {
          slots = await repo.availability();
          appointments = await repo.appointments();
          go(_Page.appointments);
        }, icon: Icons.calendar_today_outlined),
        action('Laboratory orders', () async {
          await repo.confirm(grant!);
          if (repo.branches) {
            sites = await repo.sites(grant!);
            site = null;
            orders = [];
            catalog = [];
          } else {
            await loadOrders(null);
          }
          go(_Page.order);
        }, icon: Icons.science_outlined),
      ] else
        Text(w('Report access only')),
      heading('Medical timeline'),
      choices(
        'Category',
        category,
        {
          for (final k in ['All', 'Reports', ..._fields.keys]) k: w(k),
        },
        (k) => update(() {
          category = k;
          visible = 20;
        }),
      ),
      fieldBox('Date (YYYY-MM-DD)', max: 10, live: true),
      if (filtered.isEmpty) Text(w('No records available.')),
      for (final e in filtered.take(visible))
        if (type(e) == 'Reports')
          tile(
            "${e['report_number']} · ${e['laboratory_name']}",
            [
              date(e['signed_at']),
              versionNotice(e, w),
              if (mayOpenReport(e))
                w(
                  vault!.unlocked
                      ? 'Open and verify PDF'
                      : 'Unlock vault in profile',
                ),
            ].join('\n'),
            icon: Icons.picture_as_pdf_outlined,
            tap: !mayOpenReport(e)
                ? null
                : () => run(() async {
                    if (!vault!.unlocked) {
                      go(_Page.vault);
                      return;
                    }
                    final bytes = await vault!.open(grant!, e);
                    go(_Page.pdf);
                    pdf = bytes;
                  }),
          )
        else
          Card(
            child: ExpansionTile(
              title: Text(w(type(e))),
              subtitle: Text(
                "${e['doctor']} · ${date(e['created_at'])}\n${w('Unsigned clinical entry')}",
              ),
              children: [
                Padding(
                  padding: const EdgeInsets.all(16),
                  child: Text(describe(object(e['details']))),
                ),
              ],
            ),
          ),
      if (hasMore || filtered.length > visible)
        action('Load more', () async {
          if (hasMore) {
            final result = await repo.entries(grant!, offset);
            entries.addAll(result);
            offset += result.length;
            hasMore = result.length == 20;
          }
          visible += 20;
        }),
      action('Refresh', () => select(grant!), icon: Icons.refresh),
    ];
  }

  JsonMap details() {
    JsonMap record(int index) {
      final result = <String, String>{};
      for (final key in _fields[kind]!) {
        final content = value('$index-$key');
        if (content.isEmpty && !_optional.contains(key)) {
          throw const ApiFailure(ApiProblem.validation);
        }
        result[key] = content;
      }
      return result;
    }

    return {
      'kind': kind,
      if (kind == 'Prescription') ...{
        'medicines': [for (int n = 0; n < medicineCount; n++) record(n)],
        'advice': value('advice'),
      } else
        ...record(0),
    };
  }

  List<Widget> entryPanel() => [
    summary(),
    heading('New clinical entry'),
    Text("${me!['full_name']} · ${w('Unsigned clinical entry')}"),
    choices(
      'Category',
      kind,
      {for (final k in _fields.keys) k: w(k)},
      (k) => update(() {
        clearForm();
        kind = k;
      }),
    ),
    if (kind == 'Prescription')
      Text(
        w('For documentation only. This does not issue a signed prescription.'),
      ),
    if (!review) ...[
      for (int index = 0; index < medicineCount; index++) ...[
        if (kind == 'Prescription') heading('${w("Medicine")} ${index + 1}'),
        for (final key in _fields[kind]!)
          fieldBox(
            key,
            id: '$index-$key',
            lines: kind == 'Prescription' ? 1 : 3,
          ),
      ],
      if (kind == 'Prescription') ...[
        if (medicineCount < 32)
          TextButton(
            onPressed: () => update(() => medicineCount++),
            child: Text(w('Add medicine')),
          ),
        if (medicineCount > 1)
          TextButton(
            onPressed: () => update(() => medicineCount--),
            child: Text(w('Remove last medicine')),
          ),
        fieldBox('advice', lines: 2),
      ],
      action('Review', () async {
        details();
        review = true;
      }),
    ] else ...[
      Text(describe(details())),
      Text(
        w('Confirm the patient and content. Saved entries cannot be edited.'),
      ),
      action('Confirm and save', () async {
        final g = grant!;
        await repo.submit(g, requestId, details());
        go(_Page.history);
        message = 'Entry saved';
        await select(g);
        message = 'Entry saved';
      }),
    ],
  ];
  Future<void> loadOrders(JsonMap? branch) async {
    final current = repo;
    final available = await current.catalog(grant!, branch);
    final recent = await current.orders(grant!, branch);
    site = branch;
    catalog = available;
    orders = recent;
    selected = {};
    requestId = bookingRequestId();
  }

  List<Widget> orderPanel() {
    String code(JsonMap test) => (test['test_code'] ?? test['code']).toString();
    return [
      summary(),
      heading('Laboratory orders'),
      if (repo.branches) ...[
        if (sites.isEmpty) Text(w('No eligible branches')),
        choices(
          'Branch',
          site?['site'] as String?,
          {
            for (final b in sites)
              resourceId(b, 'site'): field<String>(b, 'branch'),
          },
          (id) =>
              run(() => loadOrders(sites.singleWhere((b) => b['site'] == id))),
        ),
      ],
      if (!repo.branches || site != null) ...[
        if (catalog.isEmpty) Text(w('No records available.')),
        if (!review) fieldBox('Search available tests', live: true, max: 128),
        for (final test in catalog)
          if (review
              ? selected.contains(code(test))
              : '${test["name"]} ${code(test)}'.toLowerCase().contains(
                  value('Search available tests').toLowerCase(),
                ))
            CheckboxListTile(
              title: Text('${test["name"]} · ${code(test)}'),
              value: selected.contains(code(test)),
              onChanged: busy || review
                  ? null
                  : (checked) => update(() {
                      if (checked == true) {
                        selected.add(code(test));
                      } else {
                        selected.remove(code(test));
                      }
                    }),
            ),
        fieldBox('Clinical indication', max: 128, lines: 2),
        if (!review)
          action('Review order', () async {
            if (selected.isEmpty ||
                selected.length > 100 ||
                value('Clinical indication').isEmpty) {
              throw const ApiFailure(ApiProblem.validation);
            }
            review = true;
          })
        else
          action('Confirm order', () async {
            final ordered = await repo.order(
              grant!,
              site,
              requestId,
              selected.toList(),
              value('Clinical indication'),
            );
            clearForm();
            message = 'Order placed';
            orders = [
              ordered,
              ...orders.where((o) => o['id'] != ordered['id']),
            ];
            orders = await repo.orders(grant!, site);
          }),
        heading('Order history'),
        for (final o in orders)
          tile(field<String>(o, 'order_number'), w(o['status'].toString())),
        if (!review)
          action('Refresh', () async {
            orders = await repo.orders(grant!, site);
          }, icon: Icons.refresh),
      ],
    ];
  }

  List<Widget> consultationsPanel() {
    return [
      summary(),
      heading('Consultations & drafts'),
      fieldBox('Chief complaint', max: 2000, lines: 2),
      fieldBox('Clinical findings', max: 2000, lines: 2),
      fieldBox('Diagnosis (optional)', max: 2000),
      fieldBox('Follow-up instructions (optional)', max: 2000),
      if (activeDraftId == null)
        action('Save consultation draft', () async {
          if (value('Chief complaint').isEmpty ||
              value('Clinical findings').isEmpty) {
            throw const ApiFailure(ApiProblem.validation);
          }
          final created = await repo.createConsultationDraft(
            grant!,
            requestId,
            {
              'chief_complaint': value('Chief complaint'),
              'clinical_findings': value('Clinical findings'),
              'diagnosis_text': value('Diagnosis (optional)'),
              'follow_up_instructions': value(
                'Follow-up instructions (optional)',
              ),
            },
          );
          clearForm();
          message = 'Consultation draft saved (v${created['version']})';
          consultations = await repo.consultations(
            consentId: resourceId(grant!, 'consent_id'),
          );
        }, icon: Icons.save_outlined)
      else ...[
        action('Update draft (v$activeDraftVersion)', () async {
          await repo.updateConsultationDraft(
            activeDraftId!,
            activeDraftVersion,
            {
              'chief_complaint': value('Chief complaint'),
              'clinical_findings': value('Clinical findings'),
              'diagnosis_text': value('Diagnosis (optional)'),
              'follow_up_instructions': value(
                'Follow-up instructions (optional)',
              ),
            },
          );
          activeDraftId = null;
          clearForm();
          message = 'Consultation draft updated';
          consultations = await repo.consultations(
            consentId: resourceId(grant!, 'consent_id'),
          );
        }, icon: Icons.save_as_outlined),
        action(
          review ? 'Confirm finalization' : 'Finalize consultation',
          () async {
            final saved = object(
              consultations.singleWhere(
                (row) => row['id'] == activeDraftId,
              )['payload'],
            );
            if (value('Chief complaint') != saved['chief_complaint'] ||
                value('Clinical findings') != saved['clinical_findings'] ||
                value('Diagnosis (optional)') != saved['diagnosis_text'] ||
                value('Follow-up instructions (optional)') !=
                    saved['follow_up_instructions']) {
              throw const ApiFailure(ApiProblem.conflict);
            }
            if (!review) {
              review = true;
              return;
            }
            await repo.finalizeConsultation(activeDraftId!, activeDraftVersion);
            activeDraftId = null;
            clearForm();
            message = 'Consultation finalized (immutable)';
            consultations = await repo.consultations(
              consentId: resourceId(grant!, 'consent_id'),
            );
          },
          icon: Icons.verified_outlined,
        ),
      ],
      heading('Consultation history'),
      if (consultations.isEmpty) Text(w('No records available.')),
      for (final c in consultations)
        tile(
          "v${c['version']} · ${c['status']} · ${date(c['consultation_date'])}",
          "${object(c['payload'])['chief_complaint'] ?? ''}\n${object(c['payload'])['diagnosis_text'] ?? ''}",
          tap: c['status'] == 'DRAFT'
              ? () => update(() {
                  activeDraftId = c['id'].toString();
                  activeDraftVersion = (c['version'] as num).toInt();
                  final p = object(c['payload']);
                  inputs
                          .putIfAbsent(
                            'Chief complaint',
                            TextEditingController.new,
                          )
                          .text =
                      p['chief_complaint']?.toString() ?? '';
                  inputs
                          .putIfAbsent(
                            'Clinical findings',
                            TextEditingController.new,
                          )
                          .text =
                      p['clinical_findings']?.toString() ?? '';
                  inputs
                          .putIfAbsent(
                            'Diagnosis (optional)',
                            TextEditingController.new,
                          )
                          .text =
                      p['diagnosis_text']?.toString() ?? '';
                  inputs
                          .putIfAbsent(
                            'Follow-up instructions (optional)',
                            TextEditingController.new,
                          )
                          .text =
                      p['follow_up_instructions']?.toString() ?? '';
                })
              : null,
        ),
    ];
  }

  List<Widget> prescriptionsPanel() {
    return [
      summary(),
      heading('Digital prescription draft'),
      fieldBox('Medicine name', max: 255),
      fieldBox('Dosage', max: 255),
      fieldBox('Frequency', max: 255),
      fieldBox('Duration', max: 255),
      fieldBox('Route', max: 255),
      fieldBox('Instructions (optional)', max: 2000),
      action(
        review ? 'Create & sign prescription' : 'Review prescription',
        () async {
          if (value('Medicine name').isEmpty ||
              value('Dosage').isEmpty ||
              value('Frequency').isEmpty ||
              value('Route').isEmpty ||
              value('Duration').isEmpty) {
            throw const ApiFailure(ApiProblem.validation);
          }
          if (!review) {
            review = true;
            return;
          }
          await repo.confirm(grant!);
          final rx = await repo.createPrescriptionDraft(grant!, requestId, {
            'medicines': [
              {
                'name': value('Medicine name'),
                'dosage': value('Dosage'),
                'route': value('Route'),
                'frequency': value('Frequency'),
                'duration': value('Duration'),
                'instructions': value('Instructions (optional)'),
              },
            ],
            'follow_up_instructions': value('Instructions (optional)'),
          });
          final prep = await repo.preparePrescriptionIssue(rx['id'].toString());
          if (prep['prescription_id'] != rx['id'] ||
              rx['global_patient_id'] != grant!['global_patient_id'] ||
              rx['doctor_user_id'] != vault!.owner ||
              prep['canonical_signing_payload'] !=
                  prescriptionPayload(rx, field<String>(prep, 'pdf_sha256'))) {
            throw const ApiFailure(ApiProblem.invalidResponse);
          }
          final sig = await vault!.signPrescriptionPayload(
            prep['canonical_signing_payload'].toString(),
          );
          await repo.issuePrescription(
            rx['id'].toString(),
            signingKeyId: sig.signingKeyId,
            signatureEd25519: sig.signatureB64,
          );
          clearForm();
          message = 'Prescription issued and Ed25519 signed';
          prescriptions = await repo.prescriptions(
            consentId: resourceId(grant!, 'consent_id'),
          );
        },
        icon: Icons.draw_outlined,
      ),
      heading('Prescription history'),
      if (prescriptions.isEmpty) Text(w('No records available.')),
      for (final rx in prescriptions)
        tile(
          "${rx['prescription_number']} · v${rx['version']} · ${rx['status']}",
          "PDF SHA-256: ${(rx['pdf_sha256'] ?? 'Draft').toString()}",
          icon: Icons.picture_as_pdf_outlined,
          tap: () => run(() async {
            final doc = await repo.prescriptionPdf(rx['id'].toString());
            final bytes = await verifiedPrescription(rx, doc);
            if (!mounted ||
                !repo.allowed ||
                grant?['consent_id'] != rx['consent_id']) {
              bytes.fillRange(0, bytes.length, 0);
              return;
            }
            pdf = bytes;
            message = "Signature status: ${doc['signature_status']}";
            go(_Page.pdf);
          }),
        ),
    ];
  }

  List<Widget> appointmentsPanel() {
    return [
      heading('Publish availability slot'),
      fieldBox('Slot start (ISO UTC, e.g. 2026-12-15T10:00:00Z)', max: 40),
      fieldBox('Duration minutes (e.g. 30)', max: 4),
      action('Publish slot', () async {
        final start = DateTime.tryParse(
          value('Slot start (ISO UTC, e.g. 2026-12-15T10:00:00Z)'),
        );
        final mins = int.tryParse(value('Duration minutes (e.g. 30)')) ?? 30;
        if (start == null || mins < 5 || mins > 240) {
          throw const ApiFailure(ApiProblem.validation);
        }
        await repo.createAvailability(
          start,
          start.add(Duration(minutes: mins)),
        );
        clearForm();
        message = 'Availability slot published';
        slots = await repo.availability();
      }, icon: Icons.add_alarm_outlined),
      heading('Published slots'),
      if (slots.isEmpty) Text(w('No records available.')),
      for (final s in slots)
        tile(
          "${date(s['slot_start'])} · ${s['status']}",
          "${s['organization_name']} (${s['timezone_name']})",
        ),
      heading('Doctor appointments'),
      if (appointments.isEmpty) Text(w('No records available.')),
      for (final a in appointments)
        tile(
          "${a['patient_name']} · ${a['status']}",
          "${date(a['slot_start'])} · ${a['reason'] ?? ''}",
        ),
    ];
  }
}
