import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';
import '../../core/api_client.dart';
import 'medical_records.dart';
import 'patient_repository.dart';
import 'patient_widgets.dart';

class PatientConsent extends StatefulWidget {
  const PatientConsent(this.repository, {super.key});
  final PatientRepository repository;

  @override
  State<PatientConsent> createState() => _PatientConsentState();
}

class _PatientConsentState extends State<PatientConsent> {
  final _cancel = Completer<void>();
  JsonMap? _selected;
  String? _action;
  bool _clinical = false, _busy = false;
  int _revision = 0;
  ApiProblem? _error;

  @override
  void dispose() {
    _cancel.complete();
    super.dispose();
  }

  void _select(JsonMap row, String action) => setState(() {
    _selected = row;
    _action = action;
    _clinical = false;
    _error = null;
  });

  void _refresh() => setState(() {
    _selected = null;
    _action = null;
    _clinical = false;
    _error = null;
    _revision++;
  });

  Future<void> _apply() async {
    if (_busy || _selected == null || _action == null) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await widget.repository.consentAction(
        _selected!,
        _action!,
        _cancel.future,
        clinical: _clinical,
      );
      if (mounted) _refresh();
    } on ApiFailure catch (error) {
      if (mounted) setState(() => _error = error.problem);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    final selected = _selected;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 12,
      children: [
        if (_busy) const LinearProgressIndicator(),
        if (_error case final error?) Text(words.problem(error)),
        if (selected != null) ...[
          Text(words('$_action confirmation')),
          Text(
            '${selected['requesting_doctor_name'] ?? selected['requesting_lab_name'] ?? ''} · ${words((selected['scope'] ?? '').toString())}',
          ),
          if (selected['purpose'] case final String purpose) Text(purpose),
          if (_action == 'revoke')
            Text(
              words(
                'Revocation stops future access through AAROGEN. Copies already obtained remain outside AAROGEN’s control.',
              ),
            ),
          if (_action == 'approve' &&
              selected['requesting_doctor_verified'] == true &&
              selected['scope'] == 'FULL_HISTORY')
            CheckboxListTile(
              value: _clinical,
              onChanged: _busy
                  ? null
                  : (value) => setState(() => _clinical = value == true),
              title: Text(words('Also authorize clinical care')),
            ),
          if (_action == 'approve')
            Text(
              words(
                'Encrypted report sharing requires a separate key-sharing action.',
              ),
            ),
          Wrap(
            spacing: 12,
            children: [
              FilledButton(
                onPressed: _busy ? null : _apply,
                child: Text(words('Confirm')),
              ),
              TextButton(
                onPressed: _busy ? null : _refresh,
                child: Text(words('Back')),
              ),
            ],
          ),
        ] else ...[
          OutlinedButton(onPressed: _refresh, child: Text(words('Refresh'))),
          LoadPanel<List<JsonMap>>(
            key: ValueKey(('grants', _revision)),
            title: 'Consent requests and grants',
            fetch: widget.repository.consents,
            show: (context, data) => Column(
              children: [
                if (data.isEmpty) Text(words('No records available.')),
                for (final row in data) _grant(context, row),
              ],
            ),
          ),
          LoadPanel<List<JsonMap>>(
            key: ValueKey(('audit', _revision)),
            title: 'Access history',
            fetch: widget.repository.accessHistory,
            show: (context, data) => Column(
              children: [
                if (data.isEmpty) Text(words('No records available.')),
                for (final event in data)
                  ListTile(
                    title: Text(words(field<String>(event, 'event_type'))),
                    subtitle: Text(
                      [
                        displayTime(context, event['created_at']),
                        if (event['actor_name'] case final String name) name,
                        if (event['purpose'] case final String purpose) purpose,
                      ].join(' · '),
                    ),
                  ),
              ],
            ),
          ),
        ],
      ],
    );
  }

  Widget _grant(BuildContext context, JsonMap row) {
    final words = Words.of(context);
    final expiry = DateTime.tryParse((row['expires_at'] ?? '').toString());
    final state = field<String>(row, 'status');
    final status =
        {'PENDING', 'ACTIVE'}.contains(state) &&
            (expiry == null || !expiry.isAfter(DateTime.now()))
        ? 'EXPIRED'
        : state;
    return ExpansionTile(
      key: ValueKey(row['id']),
      title: Text(
        (row['requesting_doctor_name'] ??
                row['requesting_lab_name'] ??
                words('Consent request'))
            .toString(),
      ),
      subtitle: Text(
        '${words(status)} · ${words(field<String>(row, 'scope'))}',
      ),
      expandedCrossAxisAlignment: CrossAxisAlignment.start,
      childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
      children: [
        if (row['disclosing_lab_name'] case final String lab) Text(lab),
        if (row['purpose'] case final String purpose) Text(purpose),
        Text('${words('Created')} ${displayTime(context, row['created_at'])}'),
        Text('${words('Expires')} ${displayTime(context, row['expires_at'])}'),
        if (status == 'PENDING')
          Wrap(
            spacing: 10,
            children: [
              FilledButton(
                onPressed: () => _select(row, 'approve'),
                child: Text(words('Approve')),
              ),
              OutlinedButton(
                onPressed: () => _select(row, 'reject'),
                child: Text(words('Reject')),
              ),
            ],
          ),
        if (status == 'ACTIVE')
          OutlinedButton(
            onPressed: () => _select(row, 'revoke'),
            child: Text(words('Revoke')),
          ),
      ],
    );
  }
}
