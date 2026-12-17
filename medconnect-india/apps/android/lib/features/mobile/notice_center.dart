import 'dart:async';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/app_guard.dart';
import '../../app/strings.dart';
import '../../core/api_client.dart';
import '../auth/auth_contracts.dart';
import '../auth/session_controller.dart';
import 'mobile_repository.dart';

part 'mobile_settings.dart';

const labels = {
  'BOOKING_CONFIRMED': 'Booking confirmed',
  'BOOKING_RESCHEDULED': 'Booking rescheduled',
  'BOOKING_CANCELLED': 'Booking cancelled',
  'HOME_SCHEDULED': 'Home collection scheduled',
  'SAMPLE_COLLECTED': 'Sample collection updated',
  'BOOKING_CHECKED_IN': 'Check-in recorded',
  'REPORT_RELEASED': 'New report available',
  'REPORT_CORRECTED': 'Report corrected. View the current version.',
  'REPORT_WITHDRAWN': 'Report withdrawn. Contact the laboratory.',
  'REPORT_ON_HOLD': 'Report on hold. Contact the laboratory.',
  'CONSENT_PENDING': 'New consent request',
  'CONSENT_ACTIVE': 'Consent approved',
  'CONSENT_REVOKED': 'Consent revoked',
  'CONSENT_REJECTED': 'Consent declined',
  'PRESCRIPTION_ISSUED': 'Prescription available',
  'PRESCRIPTION_AMENDED': 'Prescription updated',
  'APPOINTMENT_CONFIRMED': 'Appointment confirmed',
  'APPOINTMENT_CANCELLED': 'Appointment cancelled',
  'APPOINTMENT_RESCHEDULED': 'Appointment rescheduled',
  'APPOINTMENT_REMINDER': 'Appointment reminder',
  'BOOKING_REMINDER': 'Booking reminder',
  'CHECK_IN_PENDING': 'Check-in pending',
  'BILLING_TASK': 'Billing task',
  'VISIT_ASSIGNED': 'Collection assigned',
  'VISIT_HANDED_OVER': 'Handoff recorded',
  'VISIT_SCHEDULE': 'Collection schedule changed',
  'STOCK_ALERT': 'Inventory alert',
  'SAMPLE_ASSIGNED': 'Sample assigned',
  'SAMPLE_RECEIVED': 'Sample received',
  'TECHNICAL_REVIEW': 'Technical review pending',
  'VERIFY_REQUIRED': 'Review required at an authorized workstation',
  'REVIEW_ASSIGNED': 'Assigned review',
  'QC_TASK': 'Check QC requirements',
  'STAFF_CHANGED': 'Staff assignment updated',
  'BRANCH_EXCEPTION': 'Branch task requires attention',
  'BRANCH_STATUS': 'Branch status changed',
  'HOME_COLLECTION_FAILED': 'Collection needs follow-up',
  'BOOKING_NO_SHOW': 'Missed booking',
};
const categories = {
  'booking': 'Bookings',
  'appointments': 'Appointments',
  'consent': 'Consent',
  'documents': 'Documents',
  'reminders': 'Reminders',
  'operations': 'Operations',
};

class InboxButton extends StatefulWidget {
  const InboxButton(
    this.session,
    this.role,
    this.navigate, {
    this.site,
    super.key,
  });
  final String? site;
  final SessionController session;
  final Role role;
  final ValueChanged<Destination> navigate;
  @override
  State<InboxButton> createState() => _InboxButtonState();
}

class _InboxButtonState extends State<InboxButton> with WidgetsBindingObserver {
  int? count;
  bool showing = false;
  late MobileRepository api;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    mobileChannel.setMethodCallHandler((call) async {
      if (call.method == 'pending') await pending();
    });
    reset();
  }

  void reset() {
    api = MobileRepository(widget.session, widget.role, site: widget.site);
    count = null;
    unawaited(refresh());
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) unawaited(pending());
    });
  }

  @override
  void didUpdateWidget(InboxButton old) {
    super.didUpdateWidget(old);
    if (old.site != widget.site ||
        old.role != widget.role ||
        old.session != widget.session ||
        !api.valid) {
      api.dispose();
      reset();
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed && mounted && api.valid) {
      unawaited(pending());
    }
  }

  Future<void> pending() async {
    if (showing || !api.valid) return;
    try {
      final id = notificationRef(
        await mobileChannel.invokeMethod<String>('pending'),
      );
      if (id != null && mounted && api.valid) await open(id);
    } on PlatformException {
      return;
    } on MissingPluginException {
      return;
    }
  }

  Future<void> refresh() async {
    final current = api;
    try {
      final page = await current.unread();
      if (mounted && current.valid && !showing) {
        setState(() => count = field<int>(page, 'unread'));
      }
    } on ApiFailure {
      if (mounted && current.valid) setState(() => count = null);
    }
  }

  Future<void> open([String? ref]) async {
    if (showing || !api.valid) return;
    showing = true;
    final current = api;
    try {
      final result = await Navigator.of(context).push<Destination>(
        MaterialPageRoute(builder: (_) => NoticeCenter(current, initial: ref)),
      );
      if (!mounted || !current.valid) return;
      if (result != null) widget.navigate(result);
      unawaited(refresh());
    } finally {
      showing = false;
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    mobileChannel.setMethodCallHandler(null);
    api.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final w = Words.of(context);
    return IconButton(
      onPressed: open,
      tooltip: w('Notifications'),
      icon: Badge(
        isLabelVisible: (count ?? 0) > 0,
        label: Text((count ?? 0) > 99 ? '99+' : '${count ?? 0}'),
        child: const Icon(Icons.notifications_outlined),
      ),
    );
  }
}

class NoticeCenter extends StatefulWidget {
  const NoticeCenter(this.api, {super.key, this.initial});
  final MobileRepository api;
  final String? initial;
  @override
  State<NoticeCenter> createState() => _CenterState();
}

class _CenterState extends State<NoticeCenter> with WidgetsBindingObserver {
  MobileRepository get api => widget.api;
  bool busy = false;
  int offset = 0, total = 0, unread = 0;
  String? category;
  ApiProblem? error;
  List<JsonMap> items = [];
  @override
  void initState() {
    super.initState();
    api.session.addListener(_session);
    WidgetsBinding.instance.addObserver(this);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) unawaited(run(ref: widget.initial));
    });
  }

  void _session() {
    if (!api.valid && mounted) {
      setState(() {
        items = [];
        total = unread = 0;
        error = ApiProblem.sessionExpired;
      });
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
      });
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused ||
        state == AppLifecycleState.hidden) {
      if (mounted) {
        setState(() {
          items = [];
          total = unread = 0;
        });
      }
    } else if (state == AppLifecycleState.resumed && api.valid) {
      unawaited(run());
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    api.session.removeListener(_session);
    super.dispose();
  }

  Future<void> run({String? ref, List<String>? mark, bool read = true}) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      if (ref != null) {
        final result = await api.open(ref);
        if (mounted && api.valid && ModalRoute.of(context)?.isCurrent == true) {
          Navigator.pop(context, result);
        }
        return;
      }
      if (mark != null) await api.mark(mark, read);
      final page = await api.page(offset: offset, category: category);
      if (!mounted || !api.valid) return;
      items = rows(page['items'], (r) {
        field<String>(r, 'kind');
        field<bool>(r, 'read');
        field<String>(r, 'id');
        if (DateTime.tryParse(field<String>(r, 'due')) == null) {
          throw const ApiFailure(ApiProblem.invalidResponse);
        }
        return r;
      });
      unread = field<int>(page, 'unread');
      total = field<int>(page, 'total');
    } on ApiFailure catch (e) {
      items = [];
      unread = total = 0;
      error = e.problem;
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  String date(String input) {
    final value = DateTime.parse(input).toLocal(),
        format = MaterialLocalizations.of(context);
    return '${format.formatMediumDate(value)} · ${format.formatTimeOfDay(TimeOfDay.fromDateTime(value), alwaysUse24HourFormat: MediaQuery.alwaysUse24HourFormatOf(context))}';
  }

  @override
  Widget build(BuildContext context) {
    final w = Words.of(context);
    final unreadIds = [
      for (final i in items)
        if (i['read'] == false) i['id'] as String,
    ];
    return Scaffold(
      appBar: AppBar(
        title: Text(w('Notifications')),
        actions: [
          IconButton(
            tooltip: w('Refresh'),
            onPressed: busy ? null : () => run(),
            icon: const Icon(Icons.refresh),
          ),
          IconButton(
            tooltip: w('Preferences and help'),
            icon: const Icon(Icons.settings_outlined),
            onPressed: busy
                ? null
                : () async {
                    await Navigator.push<void>(
                      context,
                      MaterialPageRoute(builder: (_) => MobileSettings(api)),
                    );
                    if (mounted && api.valid) await run();
                  },
          ),
        ],
      ),
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: () => run(),
          child: ListView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.all(16),
            children: [
              if (busy) const LinearProgressIndicator(),
              if (error == null && !busy)
                Text(
                  '${w("Unread")} · $unread',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
              Wrap(
                spacing: 8,
                children: [
                  for (final key in <String?>[null, ...categories.keys])
                    ChoiceChip(
                      label: Text(w(categories[key] ?? 'All')),
                      selected: category == key,
                      onSelected: busy
                          ? null
                          : (_) {
                              category = key;
                              offset = 0;
                              items = [];
                              unawaited(run());
                            },
                    ),
                ],
              ),
              if (error != null) ...[
                Text(w.problem(error!)),
                OutlinedButton(
                  onPressed: busy ? null : () => run(),
                  child: Text(w('Retry')),
                ),
              ] else if (items.isEmpty && !busy)
                Text(w('No updates here.')),
              if (unreadIds.isNotEmpty)
                TextButton(
                  onPressed: busy ? null : () => run(mark: unreadIds),
                  child: Text(w('Mark this page as read')),
                ),
              for (final i in items)
                Card(
                  child: ListTile(
                    key: ValueKey(i['id']),
                    title: Text(
                      w(
                        labels[i['kind']] ??
                            ((i['kind'] as String).startsWith('CORRECTION_')
                                ? 'Report correction updated'
                                : 'Assigned task updated'),
                      ),
                      style: TextStyle(
                        fontWeight: i['read'] == true
                            ? FontWeight.normal
                            : FontWeight.bold,
                      ),
                    ),
                    subtitle: Text(date(i['due'] as String)),
                    trailing: IconButton(
                      tooltip: w(
                        i['read'] == true ? 'Mark unread' : 'Mark read',
                      ),
                      icon: Icon(
                        i['read'] == true
                            ? Icons.mark_email_read_outlined
                            : Icons.mark_email_unread_outlined,
                      ),
                      onPressed: busy
                          ? null
                          : () => run(
                              mark: [i['id'] as String],
                              read: i['read'] != true,
                            ),
                    ),
                    onTap: busy ? null : () => run(ref: i['id'] as String),
                  ),
                ),
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                children: [
                  if (offset > 0)
                    TextButton(
                      onPressed: busy
                          ? null
                          : () {
                              offset -= 25;
                              unawaited(run());
                            },
                      child: Text(w('Previous')),
                    ),
                  if (offset + items.length < total)
                    TextButton(
                      onPressed: busy
                          ? null
                          : () {
                              offset += 25;
                              unawaited(run());
                            },
                      child: Text(w('Next')),
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}
