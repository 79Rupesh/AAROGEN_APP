import 'dart:async';
import 'dart:math';
import 'dart:typed_data';

import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';
import '../../core/api_client.dart';
import 'patient_repository.dart';
import 'patient_vault.dart';
import 'report_version.dart';
import 'patient_widgets.dart';
import 'private_pdf.dart';

String displayTime(BuildContext context, Object? raw) {
  final date = raw is String ? DateTime.tryParse(raw) : null;
  if (date == null) return '';
  final local = date.toLocal();
  final formats = MaterialLocalizations.of(context);
  return '${formats.formatMediumDate(local)} · ${formats.formatTimeOfDay(TimeOfDay.fromDateTime(local))}';
}

typedef _Record = ({
  String id,
  String title,
  String category,
  String date,
  String source,
  JsonMap row,
  bool report,
});

class MedicalRecords extends StatefulWidget {
  const MedicalRecords(this.repository, this.vault, {this.orderId, super.key});
  final PatientRepository repository;
  final PatientVault vault;
  final String? orderId;

  @override
  State<MedicalRecords> createState() => _MedicalRecordsState();
}

class _MedicalRecordsState extends State<MedicalRecords> {
  final _cancel = Completer<void>();
  Uint8List? _pdf;
  String? _name, _search;
  String _category = 'All';
  DateTimeRange? _range;
  ApiProblem? _error;
  int _page = 0;
  bool _opening = false;

  @override
  void initState() {
    super.initState();
    widget.vault.addListener(_handleLock);
  }

  void _handleLock() {
    if (!widget.vault.unlocked && _pdf != null) _closePdf();
  }

  void _closePdf() {
    if (_pdf case final pdf?) pdf.fillRange(0, pdf.length, 0);
    setState(() {
      _pdf = null;
      _name = null;
    });
  }

  @override
  void dispose() {
    _cancel.complete();
    widget.vault.removeListener(_handleLock);
    if (_pdf case final pdf?) pdf.fillRange(0, pdf.length, 0);
    super.dispose();
  }

  Future<List<_Record>> _fetch(Future<void> cancel) async {
    final result = await Future.wait([
      widget.repository.reportHistory(cancel),
      if (widget.orderId == null) widget.repository.history(cancel),
    ]);
    final records = <String, _Record>{};
    for (final row in result[0]) {
      if (widget.orderId != null && row['order_id'] != widget.orderId) continue;
      final id = field<String>(row, 'report_id');
      records['report:$id'] = (
        id: id,
        title: field<String>(row, 'test_title'),
        category: 'Laboratory report',
        date: field<String>(row, 'reported_at'),
        source: field<String>(row, 'laboratory_name'),
        row: row,
        report: true,
      );
    }
    for (final row in result.length > 1 ? result[1] : const <JsonMap>[]) {
      final id = field<String>(row, 'id');
      final category = field<String>(object(row['details']), 'kind');
      records['clinical:$id'] = (
        id: id,
        title: category,
        category: category,
        date: field<String>(row, 'created_at'),
        source: field<String>(row, 'doctor'),
        row: row,
        report: false,
      );
    }
    return records.values.toList()..sort(
      (a, b) => DateTime.parse(b.date).compareTo(DateTime.parse(a.date)),
    );
  }

  Future<void> _open(_Record record) async {
    setState(() {
      _opening = true;
      _error = null;
    });
    try {
      final bytes = await widget.vault.openReport(record.row, _cancel.future);
      if (!mounted || !widget.vault.unlocked) {
        bytes.fillRange(0, bytes.length, 0);
        return;
      }
      setState(() {
        _name = record.title;
        _pdf = bytes;
      });
    } on ApiFailure catch (error) {
      if (mounted) setState(() => _error = error.problem);
    } catch (_) {
      if (mounted) setState(() => _error = ApiProblem.invalidResponse);
    } finally {
      if (mounted) setState(() => _opening = false);
    }
  }

  Future<void> _dates() async {
    final value = await showDateRangePicker(
      context: context,
      initialDateRange: _range,
      firstDate: DateTime(1900),
      lastDate: DateTime.now(),
    );
    if (value != null && mounted) {
      setState(() {
        _range = value;
        _page = 0;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    if (_pdf case final pdf?) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: 12,
        children: [
          OutlinedButton(
            onPressed: _closePdf,
            child: Text(words('Close report')),
          ),
          Text(_name!, style: Theme.of(context).textTheme.titleLarge),
          Text(words('Signature and document integrity verified')),
          PrivatePdf(pdf),
        ],
      );
    }
    return ListenableBuilder(
      listenable: widget.vault,
      builder: (context, _) => Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: 12,
        children: [
          PatientVaultPanel(widget.vault),
          if (_opening) const LinearProgressIndicator(),
          if (_error case final error?) Text(words.problem(error)),
          TextField(
            decoration: InputDecoration(labelText: words('Search records')),
            onChanged: (text) => setState(() {
              _search = text.trim().toLowerCase();
              _page = 0;
            }),
          ),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final category in [
                'All',
                'Laboratory report',
                'Prescription',
                'Consultation',
                'Clinical note',
                'Diagnosis',
              ])
                ChoiceChip(
                  label: Text(words(category)),
                  selected: _category == category,
                  onSelected: (_) => setState(() {
                    _category = category;
                    _page = 0;
                  }),
                ),
              OutlinedButton(
                onPressed: _dates,
                child: Text(words('Filter by date')),
              ),
              if (_range != null)
                TextButton(
                  onPressed: () => setState(() {
                    _range = null;
                    _page = 0;
                  }),
                  child: Text(words('Clear date filter')),
                ),
            ],
          ),
          LoadPanel<List<_Record>>(
            title: 'Medical timeline',
            fetch: _fetch,
            show: (context, data) {
              final filtered = data.where((record) {
                final date = DateUtils.dateOnly(
                  DateTime.parse(record.date).toLocal(),
                );
                final range = _range;
                return (_category == 'All' || record.category == _category) &&
                    ('${record.title} ${record.source}'.toLowerCase().contains(
                      _search ?? '',
                    )) &&
                    (range == null ||
                        (!date.isBefore(range.start) &&
                            !date.isAfter(range.end)));
              }).toList();
              final start = min(_page * 20, filtered.length);
              return Column(
                children: [
                  if (filtered.isEmpty) Text(words('No records available.')),
                  for (final record in filtered.skip(start).take(20))
                    _entry(context, record),
                  if (filtered.length > 20)
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        TextButton(
                          onPressed: _page == 0
                              ? null
                              : () => setState(() => _page--),
                          child: Text(words('Previous')),
                        ),
                        TextButton(
                          onPressed: start + 20 >= filtered.length
                              ? null
                              : () => setState(() => _page++),
                          child: Text(words('Next')),
                        ),
                      ],
                    ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _entry(BuildContext context, _Record record) {
    final words = Words.of(context);
    final data = record.row;
    final details = record.report
        ? <String, Object?>{}
        : object(data['details']);
    return ExpansionTile(
      key: ValueKey((record.report, record.id)),
      title: Text(words(record.title)),
      subtitle: Text(
        [
          if (record.report) versionNotice(data, words.call),
          '${record.source} · ${displayTime(context, record.date)}',
        ].join('\n'),
      ),
      expandedCrossAxisAlignment: CrossAxisAlignment.start,
      childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
      children: [
        if (record.report) ...[
          Text(
            '${data['report_number']} · ${words((data['status'] ?? '').toString())}',
          ),
          if (data['branch_name'] case final String branch) Text(branch),
          if (data['pathologist_name'] case final String pathologist)
            Text(pathologist),
          if (mayOpenReport(data) && data['has_patient_capsule'] == true)
            OutlinedButton(
              onPressed: _opening || !widget.vault.unlocked
                  ? null
                  : () => _open(record),
              child: Text(
                words(
                  widget.vault.unlocked
                      ? 'Open secure report'
                      : 'Unlock the report key to open',
                ),
              ),
            )
          else
            Text(words('Encrypted PDF unavailable.')),
        ] else ...[
          Text(words('Doctor-recorded entry')),
          for (final key in [
            'complaint',
            'findings',
            'assessment',
            'diagnosis',
            'code',
            'notes',
            'advice',
          ])
            if (details[key] case final String value when value.isNotEmpty)
              Text('${words(key)} · $value'),
          if (record.category == 'Prescription')
            for (final medicine in rows(details['medicines'], (row) => row))
              ListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(field<String>(medicine, 'name')),
                subtitle: Text(
                  [
                    for (final key in [
                      'strength',
                      'dosage',
                      'frequency',
                      'duration',
                      'instructions',
                    ])
                      if (medicine[key] case final String value
                          when value.isNotEmpty)
                        '${words(key)} · $value',
                  ].join('\n'),
                ),
              ),
        ],
      ],
    );
  }
}
