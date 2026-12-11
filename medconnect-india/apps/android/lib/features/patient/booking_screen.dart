import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';
import '../../core/api_client.dart';
import 'booking_repository.dart';
import 'medical_records.dart';
import 'patient_widgets.dart';

class BookingScreen extends StatefulWidget {
  const BookingScreen(
    this.repository, {
    this.initialMode = 0,
    this.openOrderReports,
    super.key,
  });
  final BookingRepository repository;
  final int initialMode;
  final ValueChanged<String>? openOrderReports;

  @override
  State<BookingScreen> createState() => _BookingScreenState();
}

class _BookingScreenState extends State<BookingScreen> {
  final _cancel = Completer<void>();
  final _search = TextEditingController();
  final _pin = TextEditingController();
  final _address = TextEditingController();
  final _reason = TextEditingController();
  final _codes = <String>{};
  BookingRepository get api => widget.repository;
  JsonMap? site, moving, quote, reservation;
  String? slot;
  String? notice;
  String search = '';
  String testSearch = '';
  DateTime day = DateTime.now();
  late int mode = widget.initialMode;
  int revision = 0, offset = 0;
  bool home = false, busy = false;
  ApiProblem? problem;

  @override
  void dispose() {
    _cancel.complete();
    for (final controller in [_search, _pin, _address, _reason]) {
      controller.dispose();
    }
    super.dispose();
  }

  void _clearQuote() {
    quote = null;
    slot = null;
    problem = null;
  }

  void _changeMode(int next) => setState(() {
    mode = next;
    site = null;
    moving = null;
    reservation = null;
    notice = null;
    _codes.clear();
    testSearch = '';
    _pin.clear();
    _address.clear();
    _reason.clear();
    day = DateTime.now();
    home = false;
    offset = 0;
    _clearQuote();
  });

  Future<void> _run(Future<void> Function() action) async {
    if (busy) return;
    setState(() {
      busy = true;
      problem = null;
    });
    try {
      await action();
    } on ApiFailure catch (error) {
      if (mounted) setState(() => problem = error.problem);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> _pickDay() async {
    final today = DateUtils.dateOnly(DateTime.now());
    final value = await showDatePicker(
      context: context,
      initialDate: day.isBefore(today) ? today : day,
      firstDate: today,
      lastDate: today.add(const Duration(days: 365)),
    );
    if (value != null && mounted) {
      setState(() {
        day = value;
        if (moving == null) _codes.clear();
        _clearQuote();
      });
    }
  }

  Future<void> _fetchQuote() => _run(() async {
    final pin = home ? _pin.text.trim() : null;
    if (_codes.isEmpty ||
        (pin != null && !RegExp(r'^[1-9][0-9]{5}$').hasMatch(pin))) {
      throw const ApiFailure(ApiProblem.validation);
    }
    final current = await api.quote(
      site!,
      api.selection(_codes.toList()..sort(), pin),
      apiDay(day),
      _cancel.future,
    );
    if (mounted) {
      setState(() {
        quote = current;
        slot = null;
      });
    }
  });

  Future<void> _confirm() => _run(() async {
    if (moving case final existing?) {
      final reason = _reason.text.trim();
      if (reason.length < 3) throw const ApiFailure(ApiProblem.validation);
      final result = await api.change(
        existing,
        reason,
        _cancel.future,
        slot: slot,
      );
      if (!mounted) return;
      _changeMode(1);
      setState(() {
        notice = field<String>(result, 'reference');
        revision++;
      });
      return;
    }
    final address = _address.text.trim();
    if (home && address.length < 5) {
      throw const ApiFailure(ApiProblem.validation);
    }
    // Keep the original request ID and exact body until the server replies.
    // The patient can retry an uncertain response without making a second booking.
    final body = reservation ??= {
      ...api.selection(_codes.toList()..sort(), home ? _pin.text.trim() : null),
      'starts': slot,
      'expected_total': field<String>(quote!, 'total'),
      'address': home ? address : null,
      'request_id': bookingRequestId(),
    };
    JsonMap result;
    try {
      result = await api.reserve(site!, body, _cancel.future);
    } on ApiFailure catch (error) {
      if ({
            ApiProblem.conflict,
            ApiProblem.validation,
            ApiProblem.forbidden,
            ApiProblem.notFound,
          }.contains(error.problem) &&
          mounted) {
        setState(() {
          reservation = null;
          _clearQuote();
        });
      }
      rethrow;
    }
    if (!mounted) return;
    _changeMode(1);
    setState(() {
      notice = field<String>(result, 'reference');
      revision++;
    });
  });

  Widget _pager(Words words, bool full, int pageSize) => Row(
    mainAxisAlignment: MainAxisAlignment.spaceBetween,
    children: [
      TextButton(
        onPressed: offset == 0 || busy || reservation != null
            ? null
            : () => setState(() => offset -= pageSize),
        child: Text(words('Previous')),
      ),
      TextButton(
        onPressed: !full || busy || reservation != null
            ? null
            : () => setState(() => offset += pageSize),
        child: Text(words('Next')),
      ),
    ],
  );

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    if (!api.patient.hasBooking) {
      return Text(words('Laboratory booking is unavailable.'));
    }
    if (site != null) return _form(context, words);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 12,
      children: [
        Text(words('Laboratory booking sandbox')),
        Wrap(
          spacing: 8,
          children: [
            for (final (i, title) in [
              (0, 'Find laboratories'),
              (1, 'My bookings'),
              (2, 'Notifications'),
            ])
              ChoiceChip(
                label: Text(words(title)),
                selected: i == mode,
                onSelected: busy ? null : (_) => _changeMode(i),
              ),
          ],
        ),
        if (notice != null) Text('${words('Booking reference')} $notice'),
        if (busy) const LinearProgressIndicator(),
        if (problem case final issue?) Text(words.problem(issue)),
        if (mode == 0) ...[
          TextField(
            controller: _search,
            maxLength: 100,
            textInputAction: TextInputAction.search,
            decoration: InputDecoration(
              labelText: words('Name, city, PIN or test'),
            ),
            onSubmitted: (_) => setState(() {
              search = _search.text;
              offset = 0;
              revision++;
            }),
          ),
          OutlinedButton(
            onPressed: () => setState(() {
              search = _search.text;
              offset = 0;
              revision++;
            }),
            child: Text(words('Search')),
          ),
          LoadPanel<List<JsonMap>>(
            key: ValueKey((mode, search, offset, revision)),
            title: 'Find laboratories',
            fetch: (cancel) => api.directory(search, cancel, offset: offset),
            show: (context, rows) => Column(
              children: [
                if (rows.isEmpty) Text(words('No records available.')),
                for (final row in rows)
                  if (row['verified'] == true)
                    ListTile(
                      leading: const Icon(Icons.verified_outlined),
                      title: Text(field<String>(row, 'laboratory')),
                      subtitle: Text(
                        '${field<String>(row, 'branch')} · ${object(row['profile'])['city'] ?? ''}',
                      ),
                      onTap: () => setState(() {
                        site = row;
                        day = DateTime.now();
                      }),
                    ),
                _pager(words, rows.length == 25, 25),
              ],
            ),
          ),
        ] else if (mode == 1)
          LoadPanel<List<JsonMap>>(
            key: ValueKey((mode, offset, revision)),
            title: 'My bookings',
            fetch: (cancel) => api.bookings(cancel, offset: offset),
            show: (context, rows) => Column(
              children: [
                if (rows.isEmpty) Text(words('No records available.')),
                for (final row in rows) _bookingRow(row, words),
                _pager(words, rows.length == 50, 50),
              ],
            ),
          )
        else
          LoadPanel<List<JsonMap>>(
            key: ValueKey((mode, offset, revision)),
            title: 'Notifications',
            fetch: (cancel) => api.notifications(cancel, offset: offset),
            show: (context, rows) => Column(
              children: [
                if (rows.isEmpty) Text(words('No records available.')),
                for (final row in rows)
                  ListTile(
                    title: Text(words(field<String>(row, 'kind'))),
                    subtitle: Text(
                      '${row['reference']} · ${row['created_at']}',
                    ),
                  ),
                _pager(words, rows.length == 50, 50),
              ],
            ),
          ),
      ],
    );
  }

  Widget _bookingRow(JsonMap row, Words words) => ExpansionTile(
    key: ValueKey(row['id']),
    title: Text(field<String>(row, 'reference')),
    subtitle: Text(
      '${words(field<String>(row, 'status'))} · ${displayTime(context, row['starts'])}',
    ),
    children: [
      Text(
        '${words(field<String>(row, 'method'))} · ₹${row['total']} · ${row['timezone']}',
      ),
      for (final item in rows(row['items'], (item) => item))
        ListTile(title: Text(field<String>(item, 'name'))),
      if (row['order_id'] case final String order
          when widget.openOrderReports != null)
        OutlinedButton(
          onPressed: busy ? null : () => widget.openOrderReports!(order),
          child: Text(words('Reports for this order')),
        ),
      if (row['status'] == 'CONFIRMED') ...[
        OutlinedButton(
          onPressed: busy
              ? null
              : () => setState(() {
                  site = row;
                  moving = row;
                  home = row['method'] == 'HOME';
                  _codes.addAll(
                    rows(row['items'], (item) => field<String>(item, 'code')),
                  );
                }),
          child: Text(words('Reschedule')),
        ),
        OutlinedButton(
          onPressed: busy
              ? null
              : () => setState(() {
                  site = row;
                  moving = row;
                  slot = '';
                }),
          child: Text(words('Cancel booking')),
        ),
      ],
    ],
  );

  Widget _form(BuildContext context, Words words) {
    final current = site!;
    final pending = reservation != null;
    final locked = pending || busy;
    final cancelling = moving != null && slot == '';
    final profile = current['profile'] == null
        ? <String, Object?>{}
        : object(current['profile']);
    final title = cancelling
        ? 'Cancel booking'
        : moving != null
        ? 'Reschedule'
        : 'Book tests';
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 12,
      children: [
        Align(
          alignment: Alignment.centerLeft,
          child: TextButton.icon(
            onPressed: busy ? null : () => _changeMode(pending ? 1 : mode),
            icon: const Icon(Icons.arrow_back),
            label: Text(words(pending ? 'Go to bookings' : 'Back')),
          ),
        ),
        Text(words(title), style: Theme.of(context).textTheme.headlineSmall),
        if (current['laboratory'] case final String name)
          Text('$name · ${current['branch']}'),
        if (current['verified'] == true) Text(words('Verified branch')),
        if (profile['address'] case final String address) Text(address),
        if (profile['contact'] case final String contact) Text(contact),
        if (profile['email'] case final String email) Text(email),
        if (profile['opens'] != null && profile['closes'] != null)
          Text(
            '${words('Published hours')} ${profile['opens']}–${profile['closes']} · ${profile['timezone']}',
          ),
        if (busy) const LinearProgressIndicator(),
        if (problem case final issue?) Text(words.problem(issue)),
        if (pending && !busy)
          Text(
            words(
              'Booking status is uncertain. Retry the same request or check My bookings.',
            ),
          ),
        if (!cancelling) ...[
          OutlinedButton(
            onPressed: locked ? null : _pickDay,
            child: Text('${words('Date')} ${apiDay(day)}'),
          ),
          if (moving == null) ...[
            TextField(
              enabled: !locked,
              decoration: InputDecoration(
                labelText: words('Search available tests'),
              ),
              onChanged: (value) =>
                  setState(() => testSearch = value.trim().toLowerCase()),
            ),
            if (profile['service_pins'] case final List<Object?> pins
                when pins.isNotEmpty)
              SwitchListTile(
                title: Text(words('Home sample collection')),
                value: home,
                onChanged: locked
                    ? null
                    : (value) => setState(() {
                        home = value;
                        _clearQuote();
                      }),
              ),
            LoadPanel<List<JsonMap>>(
              key: ValueKey(apiDay(day)),
              title: 'Available tests',
              fetch: (cancel) => api.catalog(current, apiDay(day), cancel),
              show: (context, rows) => Column(
                children: [
                  if (rows.isEmpty) Text(words('No records available.')),
                  for (final row in rows.where(
                    (test) => '${test['name']} ${test['code']}'
                        .toLowerCase()
                        .contains(testSearch),
                  ))
                    CheckboxListTile(
                      title: Text(field<String>(row, 'name')),
                      subtitle: Text(
                        '₹${row['price']}'
                        '${row['turnaround_hours'] == null ? '' : ' · ${row['turnaround_hours']} ${words('hours')}'}'
                        '${switch (row['component_codes']) {
                          List<Object?> codes when codes.isNotEmpty => ' · ${words('Package')}',
                          _ => '',
                        }}',
                      ),
                      value: _codes.contains(field<String>(row, 'code')),
                      onChanged: locked
                          ? null
                          : (value) => setState(() {
                              final code = field<String>(row, 'code');
                              value == true
                                  ? _codes.add(code)
                                  : _codes.remove(code);
                              _clearQuote();
                            }),
                    ),
                ],
              ),
            ),
          ],
          if (home)
            TextField(
              controller: _pin,
              enabled: !locked,
              maxLength: 6,
              keyboardType: TextInputType.number,
              decoration: InputDecoration(labelText: words('Service PIN')),
              onChanged: (_) => setState(_clearQuote),
            ),
          if (home && moving == null)
            TextField(
              controller: _address,
              enabled: !locked,
              maxLength: 240,
              minLines: 2,
              maxLines: 3,
              decoration: InputDecoration(
                labelText: words('Collection address'),
              ),
            ),
          OutlinedButton(
            onPressed: locked ? null : _fetchQuote,
            child: Text(words('Check availability')),
          ),
          if (quote case final data?) ...[
            Text(
              '${words('Quoted total')} ₹${data['total']} · ${data['timezone']}',
            ),
            if (moving == null)
              Text('${words('Collection fee')} ₹${data['fee']}'),
            if (rows(data['slots'], (row) => row).isEmpty)
              Text(words('No available times.')),
            Wrap(
              spacing: 8,
              children: [
                for (final time in rows(
                  data['slots'],
                  (row) => field<String>(row, 'starts'),
                ))
                  ChoiceChip(
                    label: Text(displayTime(context, time)),
                    selected: time == slot,
                    onSelected: locked
                        ? null
                        : (selected) =>
                              setState(() => slot = selected ? time : null),
                  ),
              ],
            ),
          ],
        ],
        if (moving != null)
          TextField(
            controller: _reason,
            enabled: !busy,
            maxLength: 180,
            decoration: InputDecoration(labelText: words('Reason')),
          ),
        if (cancelling)
          FilledButton(
            onPressed: busy
                ? null
                : () => _run(() async {
                    final reason = _reason.text.trim();
                    if (reason.length < 3) {
                      throw const ApiFailure(ApiProblem.validation);
                    }
                    final result = await api.change(
                      moving!,
                      reason,
                      _cancel.future,
                    );
                    if (!mounted) return;
                    _changeMode(1);
                    setState(() => notice = field<String>(result, 'reference'));
                  }),
            child: Text(words('Confirm cancellation')),
          )
        else
          FilledButton(
            onPressed: busy || slot == null ? null : _confirm,
            child: Text(
              words(
                pending
                    ? 'Retry same booking'
                    : moving == null
                    ? 'Confirm booking'
                    : 'Confirm new time',
              ),
            ),
          ),
      ],
    );
  }
}
