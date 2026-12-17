part of 'lab_workspace.dart';

extension _Operations on _LabState {
  String uuid(String input) => resourceId({'id': input}, 'id');
  String money(String input) {
    if (!RegExp(r'^\d{1,10}(\.\d{1,2})?$').hasMatch(input) ||
        double.parse(input) <= 0) {
      throw const ApiFailure(ApiProblem.validation);
    }
    return input;
  }

  List<Widget> administration(StaffSite s) {
    final owner = s.role == Role.labAdmin;
    final data = operations;
    if (data == null) return [];
    final staff = rows(data['staff'] ?? [], (v) => v);
    final invoices = rows(data['invoices'], (v) => v);
    return [
      heading('Branch overview'),
      for (final item in rows(data['corrections'] ?? [], (v) => v))
        Text(
          '${w("Report corrections")} · ${w(item["stage"] as String)} · ${item["total"]}',
        ),
      Text(
        '${s.grant["code"]} · ${s.grant["status"]} · ${w(s.grant["site_verified"] == true ? "Site verified" : "Verification pending")}',
      ),
      if (schedule != null)
        Text(
          '${schedule!["opens"]} – ${schedule!["closes"]} · ${schedule!["timezone"]}',
        ),
      if (stats != null) ...[
        heading('Published bookings'),
        if (stats!['status'] == 'PUBLISHED') ...[
          Text('${stats!["at"]}'),
          for (final entry in object(stats!['metrics']).entries)
            Text('${w(entry.key)}  ${w(entry.value.toString())}'),
        ] else
          Text(w('No published data')),
      ],
      if (owner)
        action(
          'Apply for a branch',
          () => begin(
            'Apply for a branch',
            w('Independent verification required'),
            ['Code', 'Branch name', 'Evidence reference', 'Reason'],
            (api, s, v, id) async {
              await api.administer(s, '', {
                'code': v['Code'],
                'display_name': v['Branch name'],
                'site_evidence_ref': v['Evidence reference'],
                'site_verified': false,
                'reason': v['Reason'],
                'request_uuid': id,
              }, application: true);
            },
            privileged: true,
          ),
          icon: Icons.add_business_outlined,
        ),
      if (data.containsKey('staff')) ...[
        heading('Staff assignments'),
        if (staff.isEmpty) Text(w('No records available.')),
        for (final person in staff) ...[
          card(
            '${person["full_name"]} · ${person["approved_role"]}',
            '${person["status"]} · ${w(person["current"] == true ? "Current" : "Inactive")}\n${person["ends_at"] ?? ""}',
          ),
          if (owner && person['current'] == true)
            action(
              'Revoke assignment',
              () => begin(
                'Revoke assignment',
                '${person["full_name"]} · ${person["approved_role"]}',
                [],
                (api, s, v, id) async {
                  await api.administer(
                    s,
                    '/staff-assignments/${resourceId(person, "id")}/revoke',
                    {},
                  );
                },
                privileged: true,
              ),
            ),
        ],
        if (s.grant['status'] == 'ACTIVE')
          action(
            'Assign existing staff',
            () => begin(
              'Assign existing staff',
              '${owner ? 'BRANCH_ADMIN · ' : ''}RECEPTIONIST · PHLEBOTOMIST · TECHNICIAN',
              ['Staff ID', 'Role code', 'Reason'],
              (api, s, v, id) async {
                final role = v['Role code']!.toUpperCase();
                if (!{
                  'RECEPTIONIST',
                  'PHLEBOTOMIST',
                  'TECHNICIAN',
                  if (owner) 'BRANCH_ADMIN',
                }.contains(role)) {
                  throw const ApiFailure(ApiProblem.validation);
                }
                await api.administer(s, '/staff-assignments', {
                  'user_id': uuid(v['Staff ID']!),
                  'approved_role': role,
                  'reason': v['Reason'],
                  'request_uuid': id,
                });
              },
              privileged: true,
            ),
          ),
      ],
      if (s.grant['dispatch'] == true) ...[
        heading('Named handoffs'),
        for (final h in rows(data['handoffs'], (v) => v)) ...[
          card(
            '${h["purpose"]} · ${h["status"]}',
            '${h["id"]}\n${h["expires_at"]}',
          ),
          if (h['status'] == 'PROPOSED' && h['receiving_branch_id'] == s.id)
            action(
              'Accept handoff',
              () => begin('Accept handoff', '${h["id"]}', [], (
                api,
                s,
                v,
                id,
              ) async {
                await api.change(
                  s,
                  '/handoffs/${resourceId(h, "id")}/accept',
                  {},
                );
              }, privileged: true),
            ),
        ],
        for (final purpose in ['PROCESS', 'VERIFY'])
          action(
            purpose,
            () => begin(
              purpose,
              s.name,
              ['Order ID', 'Receiving branch ID', 'Staff ID', 'Expires UTC'],
              (api, s, v, id) async {
                final time = DateTime.tryParse(v['Expires UTC']!);
                if (time == null ||
                    !time.isUtc ||
                    !time.isAfter(DateTime.now())) {
                  throw const ApiFailure(ApiProblem.validation);
                }
                await api.change(s, '/handoffs', {
                  'order': uuid(v['Order ID']!),
                  'worker': uuid(v['Staff ID']!),
                  'receiving_site': uuid(v['Receiving branch ID']!),
                  'purpose': purpose,
                  'expires': time.toIso8601String(),
                });
              },
              privileged: true,
            ),
          ),
      ],
      heading('Branch invoices'),
      if (invoices.isEmpty) Text(w('No records available.')),
      for (final invoice in invoices) ...[
        card(
          '${invoice["id"]} · ${invoice["status"]}',
          '${w("Total")} ${invoice["total_amount"]} · ${w("Paid")} ${invoice["paid_amount"]}',
        ),
        if (!owner &&
            invoice['status'] == 'UNPAID' &&
            num.tryParse('${invoice["paid_amount"]}') == 0)
          action(
            'Void unpaid invoice',
            () => begin('Void unpaid invoice', '${invoice["id"]}', ['Reason'], (
              api,
              s,
              v,
              id,
            ) async {
              await api.administer(
                s,
                '/invoices/${resourceId(invoice, "id")}/void',
                {
                  'reason': v['Reason'],
                  'request_uuid': id,
                  'expected_revision': invoice['revision'],
                },
              );
            }, privileged: true),
          ),
      ],
      if (owner) ...[
        heading('Published catalog'),
        if (catalog.isEmpty) Text(w('No records available.')),
        for (final item in catalog) ...[
          card(
            '${item["name"]} · ${item["code"]}',
            '${item["price"]} · ${w(item["home"] == true ? "Home collection" : "Branch visit")}',
          ),
          for (final active in [true, false])
            action(
              active ? 'Update published price' : 'Suspend offer',
              () => begin(
                active ? 'Update published price' : 'Suspend offer',
                '${item["name"]} · ${item["price"]}',
                [if (active) 'Published price', 'Effective date'],
                (api, s, v, id) async {
                  await api.change(s, '/offers', {
                    'code': item['code'],
                    'price': active
                        ? money(v['Published price']!)
                        : item['price'],
                    'effective': v['Effective date'],
                    'home': item['home'],
                    'active': active,
                    'per_slot': item['per_slot'],
                    'turnaround_hours': item['turnaround_hours'],
                  }, put: true);
                },
                privileged: true,
              ),
            ),
        ],
        ...quality(),
        command('Load laboratory inventory', () async {
          inventory = await api.inventory();
          if (inventory.isEmpty) notice = 'No records available.';
        }),
        for (final i in inventory) ...[
          card(
            '${i["name"]} · ${i["current_stock"]} ${i["unit"]}',
            i['is_low_stock'] == true ? w('Low stock') : '${i["department"]}',
          ),
          for (final lot in rows(i['lots'], (v) => v))
            Text(
              '${lot["lot_number"]} · ${lot["quantity_remaining"]} · ${lot["expiry_date"]}',
            ),
        ],
      ],
    ];
  }

  List<Widget> reception(StaffSite s) {
    final b = booking;
    if (b == null) {
      return [
        heading('Booking desk'),
        HealthCardScanner(session, resolver: (id) => api.resolve(s, id)),
        input('Patient Health ID', max: 14),
        command('Resolve Health ID', () async {
          identity = null;
          identity = await api.resolve(s, healthId(value('Patient Health ID')));
          fields['Patient Health ID']?.clear();
        }),
        if (identity != null) ...[
          card('${identity!["name"]}', '${identity!["healthId"]}'),
          Text(w('Patient consent is required to access records.')),
        ],
        input('Booking reference', max: 50),
        command('Search bookings', () async {
          page = 0;
          filter = value('Booking reference');
          await reload();
        }, icon: Icons.search),
        if (queue.isEmpty) Text(w('No records available.')),
        for (final row in queue)
          card(
            '${row["reference"]} · ${row["status"]}',
            '${row["method"]} · ${row["starts"]}',
            tap: () => run(() => details(row)),
          ),
        if (page > 0)
          command('Previous', () async {
            page -= 50;
            await reload();
          }),
        if (queue.length == 50)
          command('Next', () async {
            page += 50;
            await reload();
          }),
      ];
    }
    final flow = workflow!;
    final base = '/bookings/${resourceId(b, "id")}';
    final detail = '${b["reference"]} · ${b["method"]} · ${b["status"]}';
    return [
      heading('Booking details'),
      Text(detail),
      Text('${b["starts"]} · ${b["timezone"]}'),
      for (final item in rows(b['items'], (i) => i))
        Text('${item["name"] ?? item["code"]} · ${item["price"]}'),
      Text('${w("Total")} ${b["total"]} · ${flow["payment_status"]}'),
      if (b['status'] == 'CONFIRMED') ...[
        if (b['method'] == 'BRANCH')
          action(
            'Check in and create order',
            () => begin(
              'Check in and create order',
              detail,
              ['Patient Health ID'],
              (api, s, v, id) async {
                await api.change(s, '$base/check-in', {
                  'health_id': healthId(v['Patient Health ID']!),
                });
              },
            ),
          ),
        if (b['method'] == 'HOME')
          action(
            'Assign collector',
            () => begin('Assign collector', detail, ['Staff ID'], (
              api,
              s,
              v,
              id,
            ) async {
              await api.change(
                s,
                '$base/collector/${uuid(v["Staff ID"]!)}',
                {},
                put: true,
              );
            }),
          ),
        action(
          'Mark no-show',
          () => begin('Mark no-show', detail, [], (api, s, v, id) async {
            await api.change(s, '$base/no-show', {});
          }),
        ),
      ],
      if (flow['order_id'] != null) ...[
        Text('${w("Order ID")}  ${flow["order_id"]}'),
        for (final sample in rows(flow['samples'], (i) => i)) ...[
          card('${sample["barcode"]}', '${sample["status"]}'),
          if (sample['status'] == 'ORDERED' && b['method'] == 'BRANCH')
            action(
              'Confirm desk collection',
              () => begin(
                'Confirm desk collection',
                '${sample["barcode"]} · $detail',
                [],
                (api, s, v, id) async {
                  await api.change(
                    s,
                    '$base/collect/${sampleLabel(field<String>(sample, "barcode"))}',
                    {},
                  );
                },
              ),
            ),
        ],
        if (flow['invoice_id'] == null)
          action(
            'Issue invoice',
            () => begin('Issue invoice', detail, [], (api, s, v, id) async {
              await api.change(s, '$base/invoice', {});
            }),
          )
        else ...[
          Text('${w("Invoice")}  ${flow["invoice_id"]}'),
          Text('${w("Outstanding")}  ${flow["due"]}'),
          if ((num.tryParse('${flow["due"]}') ?? 0) > 0)
            action(
              'Record cash payment',
              () => begin(
                'Record cash payment',
                '${flow["invoice_id"]} · ${flow["due"]}',
                ['Amount received'],
                (api, s, v, id) async {
                  await api.change(s, '$base/payment', {
                    'request_id': id,
                    'amount': money(v['Amount received']!),
                    'mode': 'CASH',
                  });
                },
              ),
            ),
        ],
        for (final report in rows(flow['reports'], (r) => r))
          Text('${report["status"]} · v${report["version"]}'),
      ],
    ];
  }
}
