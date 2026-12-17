part of 'doctor_workspace.dart';

extension _AccessPanels on _DoctorState {
  List<Widget> verifyPanel() {
    final enrolling = !enabled && setup == null;
    return [
      heading('Verify doctor session'),
      if (error != null)
        TextButton(onPressed: restart, child: Text(w('Refresh'))),
      if (!busy || inputs.isNotEmpty) ...[
        if (setup != null) ...[
          Text(
            w(
              'Enter this key in your authenticator and save the recovery codes privately.',
            ),
          ),
          Text(field<String>(setup!, 'secret')),
          Text((setup!['recovery_codes'] as List).join('\n')),
        ],
        fieldBox(
          enrolling
              ? 'Account password'
              : setup == null
              ? 'Authenticator or recovery code'
              : 'Authenticator code',
          secret: true,
          max: enrolling ? 512 : 80,
        ),
        action(enrolling ? 'Set up authenticator' : 'Verify', () async {
          final controller =
              inputs[enrolling
                  ? 'Account password'
                  : setup == null
                  ? 'Authenticator or recovery code'
                  : 'Authenticator code']!;
          final proof = controller.text;
          controller.clear();
          if (enrolling) {
            setup = await repo.post('/auth/mfa/enroll', {'password': proof});
          } else {
            await repo.post(
              '/auth/mfa/${setup == null ? "verify" : "activate"}',
              {'code': proof.trim()},
            );
            setup = null;
            await start();
          }
        }, icon: Icons.verified_user_outlined),
      ],
    ];
  }

  List<Widget> homePanel() {
    final counts = object(me!['counts']);
    return [
      heading(field<String>(me!, 'full_name')),
      Text(w('Verified doctor')),
      for (final (title, key, target, icon) in [
        (
          'Authorized patients',
          'authorized_patients',
          _Page.patients,
          Icons.people_outline,
        ),
        (
          'Pending requests',
          'pending_requests',
          _Page.patients,
          Icons.hourglass_empty,
        ),
        (
          'Released reports',
          'shared_reports',
          _Page.patients,
          Icons.description_outlined,
        ),
      ])
        tile(
          w(title),
          '${counts[key]}',
          tap: () => navigate(target),
          icon: icon,
        ),
      action('Request consent', () async {
        labs = await repo.list('/doctors/laboratories');
        go(_Page.request);
      }, icon: Icons.add),
      tile(
        w('Clinical work'),
        w('Choose a patient for an entry or test order'),
        tap: () => navigate(_Page.work),
        icon: Icons.assignment_outlined,
      ),
      heading('Notifications'),
      if (events.isEmpty) Text(w('No records available.')),
      for (final event in events.take(10))
        tile(w(event['event_type'].toString()), date(event['created_at'])),
      tile(w('Appointments'), w('Scheduling unavailable')),
    ];
  }

  List<Widget> profilePanel() => [
    heading('Verified doctor'),
    for (final key in [
      'full_name',
      'email',
      'nmc_number',
      'specialization',
      'clinic_name',
    ])
      if (me![key] != null) tile(w(key), me![key].toString()),
    if (widget.session.profile?.phone case final phone?)
      tile(w('Phone'), phone),
    tile(
      w('Report vault'),
      w(vault!.unlocked ? 'Unlocked' : 'Locked'),
      tap: () => navigate(_Page.vault),
      icon: Icons.lock_outline,
    ),
    tile(w('Device checks'), w(integrity)),
    tile(w('Multi-factor authentication'), w('Session verified')),
    Wrap(
      children: [
        for (final locale in ['en', 'hi'])
          TextButton(
            onPressed: () => widget.changeLanguage(Locale(locale)),
            child: Text(locale == 'en' ? 'English' : 'हिन्दी'),
          ),
      ],
    ),
    heading('Sessions'),
    for (final s in sessions)
      tile(
        w(s['current'] == true ? 'This device' : 'End other session'),
        date(s['created_at']),
        tap: s['current'] == true
            ? null
            : () => run(() async {
                await repo.call(
                  '/auth/sessions/${resourceId(s, "id")}',
                  method: 'DELETE',
                );
                sessions = await repo.list('/auth/sessions');
              }),
      ),
    TextButton(onPressed: widget.session.logout, child: Text(w('Sign out'))),
  ];
  List<Widget> patientsPanel() {
    final work = page == _Page.work;
    final matches = patients.where(
      (g) =>
          currentGrant(g) &&
          (!work || clinicalGrant(g)) &&
          '${g['full_name']} ${g['permanent_patient_id']} ${g['disclosing_lab_name']}'
              .toLowerCase()
              .contains(value('Search authorized patients').toLowerCase()),
    );
    return [
      heading(work ? 'Clinical work' : 'Authorized patients'),
      fieldBox('Search authorized patients', live: true, max: 128),
      if (matches.isEmpty) Text(w('No records available.')),
      for (final g in matches)
        tile(
          field<String>(g, 'full_name'),
          "${g['disclosing_lab_name']} · ${w(g['scope'].toString())}\n${w('Expires')} ${date(g['expires_at'])}",
          tap: () => run(() => select(g)),
          icon: Icons.person_outline,
        ),
      if (!work) ...[
        action('Request consent', () async {
          labs = await repo.list('/doctors/laboratories');
          go(_Page.request);
        }),
        heading('Consent requests'),
        for (final r in requests)
          tile(
            '${w(r["status"].toString())} · ${r["disclosing_lab_name"]}',
            '${w(r["scope"].toString())} · ${w("Expires")} ${date(r["expires_at"])}',
          ),
      ],
    ];
  }

  List<Widget> consentPanel() => [
    heading('Request consent'),
    Text(w('Use a 14-digit Health ID. Only the patient can approve access.')),
    fieldBox('Health ID', digits: true, max: 14),
    choices('Laboratory', lab, {
      for (final l in labs) resourceId(l, 'id'): field<String>(l, 'name'),
    }, (v) => update(() => lab = v)),
    choices('Scope', scope, {
      for (final key in ['SINGLE_ORDER', 'FULL_HISTORY']) key: w(key),
    }, (v) => update(() => scope = v)),
    if (scope == 'SINGLE_ORDER') fieldBox('Order ID', max: 36),
    fieldBox('Purpose', max: 255, lines: 2),
    fieldBox('Duration in hours (1–720)', id: 'duration', digits: true, max: 3),
    action('Send request', () async {
      if (lab == null) throw const ApiFailure(ApiProblem.validation);
      await repo.consent(
        value('Health ID'),
        lab!,
        scope,
        value('Purpose'),
        int.tryParse(value('duration')) ?? 0,
        order: value('Order ID'),
      );
      go(_Page.patients);
      message = 'Request sent';
      await dashboard();
    }),
  ];
  List<Widget> vaultPanel() {
    final enroll = me!['encryption_key'] == null;
    return [
      heading('Report vault'),
      if (enroll) Text(w('Use at least 12 characters.')),
      Text(
        w(
          'The passphrase cannot be recovered. Save your encrypted backup privately.',
        ),
      ),
      if (!vault!.unlocked) ...[
        if (!enroll)
          fieldBox('Encrypted backup (optional)', max: 8192, lines: 3),
        fieldBox('Vault passphrase', secret: true, max: 512),
        if (enroll) fieldBox('Confirm passphrase', secret: true, max: 512),
        action(enroll ? 'Register encryption key' : 'Unlock vault', () async {
          final phrase = inputs['Vault passphrase']!.text;
          final data = value('Encrypted backup (optional)');
          final confirmed = inputs['Confirm passphrase']?.text;
          for (final c in inputs.values) {
            c.clear();
          }
          if (enroll && (confirmed != phrase || phrase.length < 12)) {
            throw const ApiFailure(ApiProblem.validation);
          }
          final active = vault!;
          await active.unlock(
            phrase,
            enroll: enroll,
            backup: data.isEmpty ? null : data,
          );
          vaultTimer?.cancel();
          vaultTimer = Timer(const Duration(minutes: 3), () {
            if (mounted) {
              update(() {
                active.lock();
                backup = null;
                if (pdf != null) {
                  wipePdf();
                  page = _Page.history;
                }
              });
            }
          });
          me = await repo.profile();
        }),
      ] else ...[
        action('Export encrypted backup', () async {
          backup = await vault!.export();
        }),
        if (backup != null) SelectableText(backup!),
        action('Lock vault', () async {
          vault!.lock();
          backup = null;
        }, icon: Icons.lock),
      ],
    ];
  }
}
