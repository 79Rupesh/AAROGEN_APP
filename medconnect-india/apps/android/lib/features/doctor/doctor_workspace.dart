import 'dart:async';

import '../patient/clinical_records.dart';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';
import '../../core/api_client.dart';
import '../auth/session_controller.dart';
import '../auth/auth_contracts.dart';
import '../mobile/notice_center.dart';
import '../patient/booking_repository.dart';
import '../patient/patient_repository.dart';
import '../patient/private_pdf.dart';
import '../patient/report_version.dart';
import 'doctor_repository.dart';
import 'doctor_vault.dart';

part 'clinical_panels.dart';
part 'access_panels.dart';

class DoctorWorkspace extends StatefulWidget {
  const DoctorWorkspace(
    this.session, {
    super.key,
    required this.changeLanguage,
  });
  final SessionController session;
  final ValueChanged<Locale> changeLanguage;
  @override
  State<DoctorWorkspace> createState() => _DoctorState();
}

enum _Page {
  verify,
  home,
  patients,
  work,
  profile,
  request,
  history,
  entry,
  order,
  vault,
  pdf,
  consultations,
  prescriptions,
  appointments,
}

class _DoctorState extends State<DoctorWorkspace> with WidgetsBindingObserver {
  late DoctorRepository repo;
  DoctorVault? vault;
  Timer? timeout, lease, vaultTimer, grantExpiry;
  bool busy = false, checking = false;
  int generation = 0;
  ApiProblem? error;
  String? message;
  _Page page = _Page.verify;
  JsonMap? me, setup, grant, site;
  bool enabled = false;
  String integrity = 'Unavailable';
  Uint8List? pdf;
  List<JsonMap> patients = [],
      requests = [],
      events = [],
      sessions = [],
      labs = [],
      entries = [],
      reports = [],
      catalog = [],
      orders = [],
      sites = [],
      consultations = [],
      prescriptions = [],
      slots = [],
      appointments = [];
  String? activeDraftId;
  int activeDraftVersion = 1;
  final Map<String, TextEditingController> inputs = {};
  String? lab, backup;
  String scope = 'SINGLE_ORDER',
      kind = 'Consultation',
      category = 'All',
      requestId = '';
  Set<String> selected = {};
  bool review = false, hasMore = false;
  int offset = 0, visible = 20, medicineCount = 1;
  String w(String key) {
    key = switch (key) {
      'CONSENT_GRANT_APPROVED' => 'Patient approved access',
      'CONSENT_GRANT_REJECTED' => 'Patient declined access',
      'CONSENT_GRANT_REVOKED' => 'Access was revoked',
      'DOCTOR_CONSENT_REQUESTED' => 'Consent request sent',
      _ => key,
    };
    final text = Words.of(context)(key);
    if (key != text || !RegExp(r'^[a-z_]+$').hasMatch(key)) return text;
    return switch (key) {
      'nmc_number' => 'Registration number',
      'complaint' => 'Patient-reported symptoms',
      'findings' => 'Doctor findings',
      'advice' => 'Instructions and follow-up',
      _ => key[0].toUpperCase() + key.substring(1).replaceAll('_', ' '),
    };
  }

  String value(String name) => inputs[name]?.text.trim() ?? '';
  void update(VoidCallback fn) {
    if (mounted) setState(fn);
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    repo = DoctorRepository(widget.session);
    if (repo.allowed) unawaited(run(start));
  }

  void clearForm() {
    for (final c in inputs.values) {
      c.dispose();
    }
    inputs.clear();
    review = false;
    backup = null;
    setup = null;
    medicineCount = 1;
    selected = {};
    requestId = bookingRequestId();
  }

  void wipePdf() {
    final bytes = pdf;
    pdf = null;
    if (bytes != null) bytes.fillRange(0, bytes.length, 0);
  }

  void forgetPatient() {
    lease?.cancel();
    grantExpiry?.cancel();
    grant = null;
    site = null;
    reports = [];
    entries = [];
    consultations = [];
    prescriptions = [];
    activeDraftId = null;
    orders = [];
    catalog = [];
    sites = [];
    wipePdf();
  }

  void lock() {
    generation++;
    timeout?.cancel();
    vaultTimer?.cancel();
    vault?.lock();
    vault = null;
    repo.dispose();
    clearForm();
    forgetPatient();
    me = null;
    patients = [];
    events = [];
    sessions = [];
    requests = [];
    labs = [];
    busy = false;
    checking = false;
    page = _Page.verify;
    message = null;
    error = null;
  }

  void restart() {
    if (!mounted) return;
    update(() {
      lock();
      repo = DoctorRepository(widget.session);
    });
    if (repo.allowed) unawaited(run(start));
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.hidden ||
        state == AppLifecycleState.paused) {
      update(lock);
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    lock();
    super.dispose();
  }

  Future<void> run(Future<void> Function() action) async {
    if (busy) return;
    final before = generation;
    update(() {
      busy = true;
      error = null;
      message = null;
    });
    try {
      await action();
    } catch (e) {
      if (!mounted || before != generation) return;
      final problem = e is ApiFailure ? e.problem : ApiProblem.validation;
      if (problem == ApiProblem.forbidden && me != null) {
        lock();
        repo = DoctorRepository(widget.session);
        error = problem;
        message = 'Refresh to check your account and access again.';
      } else {
        error = problem;
      }
    } finally {
      if (before == generation) {
        update(() {
          busy = false;
        });
      } else if (mounted) {
        update(() {});
      }
    }
  }

  Future<void> start() async {
    final current = repo;
    try {
      final signals = await const MethodChannel('aarogen/integrity')
          .invokeMapMethod<String, dynamic>('signals')
          .timeout(const Duration(seconds: 3), onTimeout: () => null);
      integrity = signals == null
          ? 'Unavailable'
          : signals['isDebuggable'] == true ||
                signals['suBinaryPresent'] == true ||
                signals['hasTestKeys'] == true
          ? 'Development or modified device'
          : 'No local warning';
    } on PlatformException {
      integrity = 'Unavailable';
    } on MissingPluginException {
      integrity = 'Unavailable';
    }
    current.guard();
    final status = object(await current.call('/auth/mfa/status'));
    enabled = status['enabled'] == true;
    if (status['verified'] != true) return;
    final left = DateTime.parse(field<String>(status, 'expires_at'))
        .difference(DateTime.now());
    if (left <= Duration.zero) throw const ApiFailure(ApiProblem.forbidden);
    timeout = Timer(left, restart);
    final data = await current.profile();
    vault = DoctorVault(current, resourceId(data, 'user_id'));
    await dashboard();
    me = data;
    go(_Page.home);
  }

  Future<void> dashboard() async {
    final current = repo;
    // Wait for all read-only operations and publish one authorized snapshot.
    final results = await Future.wait<List<JsonMap>>([
      current.patients(),
      current.list('/doctors/consent-requests'),
      current.list('/doctors/notifications'),
    ]);
    final granted = results[0],
        history = results[1],
        notifications = results[2];
    current.guard();
    patients = granted;
    requests = history;
    events = notifications;
  }

  void go(_Page next) {
    clearForm();
    message = null;
    error = null;
    if (!{
      _Page.history,
      _Page.entry,
      _Page.order,
      _Page.pdf,
      _Page.consultations,
      _Page.prescriptions,
      _Page.appointments,
    }.contains(next)) {
      forgetPatient();
    }
    if (next != _Page.pdf) wipePdf();
    if (next == _Page.request) {
      lab = null;
      scope = 'SINGLE_ORDER';
    }
    page = next;
  }

  void navigate(_Page next) => unawaited(
    run(() async {
      final current = repo;
      if (next == _Page.request) {
        labs = await current.list('/doctors/laboratories');
      }
      if (next == _Page.profile) {
        sessions = await current.list('/auth/sessions');
      }
      if (next == _Page.patients || next == _Page.work) {
        final data = await Future.wait<List<JsonMap>>([
          current.patients(),
          if (next == _Page.patients) current.list('/doctors/consent-requests'),
        ]);
        current.guard();
        patients = data.first;
        requests = next == _Page.patients ? data.last : [];
        events = [];
      } else if (next == _Page.home) {
        await dashboard();
      }
      me = await current.profile();
      go(next);
    }),
  );
  Future<void> select(JsonMap patient) async {
    final current = repo;
    final verified = await current.confirm(patient);
    final history = await current.entries(verified, 0);
    final released = await current.reports(verified);
    current.guard();
    forgetPatient();
    grant = verified;
    entries = history;
    reports = released;
    category = 'All';
    offset = history.length;
    visible = 20;
    hasMore = history.length == 20;
    final remaining = DateTime.parse(field<String>(verified, 'expires_at'))
        .difference(DateTime.now());
    if (remaining <= Duration.zero) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    grantExpiry = Timer(remaining, restart);
    go(_Page.history);
    lease = Timer.periodic(
      const Duration(seconds: 15),
      (_) => unawaited(recheck()),
    );
  }

  Future<void> recheck() async {
    if (checking || grant == null) return;
    final selected = grant!;
    checking = true;
    try {
      final current = repo;
      await current.confirm(selected);
      final profile = await current.profile();
      if ((profile['encryption_key'] as JsonMap?)?['id'] !=
          (me?['encryption_key'] as JsonMap?)?['id']) {
        throw const ApiFailure(ApiProblem.forbidden);
      }
    } catch (_) {
      if (identical(selected, grant) && mounted) restart();
    } finally {
      checking = false;
    }
  }

  void back() {
    if (page == _Page.pdf) {
      update(() {
        wipePdf();
        page = _Page.history;
      });
      return;
    }
    if (review) {
      update(() {
        review = false;
      });
      return;
    }
    if (grant != null && page != _Page.history) {
      update(() => go(_Page.history));
      return;
    }
    if (page == _Page.history) {
      update(() => go(_Page.patients));
      return;
    }
    if (page == _Page.vault) {
      update(() => go(_Page.profile));
      return;
    }
    update(() => go(_Page.home));
  }

  Widget fieldBox(
    String label, {
    String? id,
    bool secret = false,
    bool digits = false,
    int max = 2000,
    int lines = 1,
    String? initial,
    bool live = false,
  }) {
    final name = id ?? label;
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: TextField(
        key: ValueKey(name),
        controller: inputs.putIfAbsent(
          name,
          () => TextEditingController(text: initial),
        ),
        enabled: !busy && !review,
        decoration: InputDecoration(labelText: w(label), counterText: ''),
        obscureText: secret,
        maxLength: max,
        maxLines: lines,
        autocorrect: false,
        enableSuggestions: false,
        enableIMEPersonalizedLearning: false,
        keyboardType: digits ? TextInputType.number : null,
        inputFormatters: digits
            ? [FilteringTextInputFormatter.digitsOnly]
            : null,
        onChanged: live
            ? (_) => update(() {
                visible = 20;
              })
            : null,
      ),
    );
  }

  Widget action(String name, Future<void> Function() onTap, {IconData? icon}) =>
      Padding(
        padding: const EdgeInsets.symmetric(vertical: 5),
        child: FilledButton.icon(
          onPressed: busy ? null : () => run(onTap),
          icon: Icon(icon ?? Icons.arrow_forward),
          label: Text(w(name)),
        ),
      );
  Widget heading(String name) => Padding(
    padding: const EdgeInsets.only(top: 12, bottom: 8),
    child: Text(w(name), style: Theme.of(context).textTheme.titleLarge),
  );
  Widget tile(
    String title,
    String caption, {
    VoidCallback? tap,
    IconData? icon,
  }) => Card(
    child: ListTile(
      leading: icon == null ? null : Icon(icon),
      title: Text(title),
      subtitle: caption.isEmpty ? null : Text(caption),
      onTap: busy ? null : tap,
      trailing: tap == null ? null : const Icon(Icons.chevron_right),
    ),
  );
  String date(Object? raw) =>
      DateTime.tryParse(raw.toString())
          ?.toLocal()
          .toString()
          .split('.')
          .first ??
      '';
  Widget choices(
    String name,
    String? choice,
    Map<String, String> options,
    ValueChanged<String> change,
  ) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 6),
    child: DropdownButtonFormField<String>(
      key: ValueKey((name, choice)),
      initialValue: choice,
      isExpanded: true,
      decoration: InputDecoration(labelText: w(name)),
      items: [
        for (final e in options.entries)
          DropdownMenuItem(
            value: e.key,
            child: Text(e.value, overflow: TextOverflow.ellipsis),
          ),
      ],
      onChanged: busy || review
          ? null
          : (v) {
              if (v != null) change(v);
            },
    ),
  );
  @override
  Widget build(BuildContext context) {
    final verified = widget.session.profile?.verifiedDoctor == true;
    final nav = [_Page.home, _Page.patients, _Page.work, _Page.profile];
    final tab = nav.indexOf(page);
    return PopScope(
      canPop: page == _Page.home || page == _Page.verify,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop && !busy) back();
      },
      child: Scaffold(
        appBar: AppBar(
          title: Text(w('Doctor')),
          leading: tab < 0 && page != _Page.verify
              ? IconButton(
                  tooltip: w('Back'),
                  onPressed: busy ? null : back,
                  icon: const Icon(Icons.arrow_back),
                )
              : null,
          actions: [
            if (page != _Page.verify &&
                page != _Page.pdf &&
                widget.session.service.api.config.bookingBase != null)
              InboxButton(
                widget.session,
                Role.doctor,
                (d) => navigate(
                  d.route == 'appointments' ? _Page.work : _Page.patients,
                ),
              ),
            if (vault?.unlocked == true)
              IconButton(
                onPressed: () => update(() {
                  vault?.lock();
                  backup = null;
                  if (pdf != null) back();
                }),
                tooltip: w('Lock vault'),
                icon: const Icon(Icons.lock_open),
              ),
            if ((widget.session.profile?.workspaces.length ?? 0) > 1)
              IconButton(
                tooltip: w('Switch workspace'),
                onPressed: widget.session.chooseWorkspace,
                icon: const Icon(Icons.switch_account),
              ),
            IconButton(
              tooltip: w('Sign out'),
              onPressed: widget.session.logout,
              icon: const Icon(Icons.logout),
            ),
          ],
        ),
        bottomNavigationBar: tab < 0
            ? null
            : NavigationBar(
                selectedIndex: tab,
                onDestinationSelected: busy ? null : (i) => navigate(nav[i]),
                destinations: [
                  for (final (name, icon) in [
                    ('Home', Icons.home_outlined),
                    ('Patients', Icons.people_outline),
                    ('Clinical work', Icons.assignment_outlined),
                    ('Profile', Icons.person_outline),
                  ])
                    NavigationDestination(icon: Icon(icon), label: w(name)),
                ],
              ),
        body: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 760),
              child: page == _Page.pdf && pdf != null
                  ? PrivatePdf(pdf!)
                  : ListView(
                      key: ValueKey((page, review)),
                      padding: const EdgeInsets.fromLTRB(18, 10, 18, 36),
                      children: [
                        if (busy) const LinearProgressIndicator(),
                        if (error != null)
                          Semantics(
                            liveRegion: true,
                            child: Text(
                              Words.of(context).problem(error!),
                              style: TextStyle(
                                color: Theme.of(context).colorScheme.error,
                              ),
                            ),
                          ),
                        if (message != null)
                          Semantics(liveRegion: true, child: Text(w(message!))),
                        if (!verified) ...[
                          heading('Professional verification pending'),
                          Text(
                            w(
                              'Clinical access requires a verified doctor account.',
                            ),
                          ),
                          TextButton(
                            onPressed: widget.session.revalidate,
                            child: Text(w('Refresh')),
                          ),
                        ] else if (page == _Page.verify)
                          ...verifyPanel()
                        else if (me != null)
                          ...switch (page) {
                            _Page.home => homePanel(),
                            _Page.profile => profilePanel(),
                            _Page.vault => vaultPanel(),
                            _Page.patients || _Page.work => patientsPanel(),
                            _Page.request => consentPanel(),
                            _Page.history => historyPanel(),
                            _Page.entry => entryPanel(),
                            _Page.order => orderPanel(),
                            _Page.consultations => consultationsPanel(),
                            _Page.prescriptions => prescriptionsPanel(),
                            _Page.appointments => appointmentsPanel(),
                            _ => <Widget>[],
                          },
                      ],
                    ),
            ),
          ),
        ),
      ),
    );
  }
}
