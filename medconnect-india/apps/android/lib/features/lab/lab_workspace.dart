import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';
import '../../core/api_client.dart';
import '../auth/auth_contracts.dart';
import '../auth/session_controller.dart';
import '../mobile/notice_center.dart';
import '../patient/booking_repository.dart';
import '../patient/patient_repository.dart';
import 'health_card_scanner.dart';
import 'lab_repository.dart';

part 'operations.dart';
part 'clinical_work.dart';
part 'correction_work.dart';

class LabWorkspace extends StatefulWidget {
  const LabWorkspace(this.session, {required this.changeLanguage, super.key});
  final SessionController session;
  final ValueChanged<Locale> changeLanguage;
  @override
  State<LabWorkspace> createState() => _LabState();
}

typedef Commit = Future<void> Function(
  LabRepository api,
  StaffSite site,
  Map<String, String> values,
  String request,
);
typedef _Form = ({
  String title,
  String detail,
  List<String> labels,
  Commit commit,
  String id,
  bool privileged,
});

class _LabState extends State<LabWorkspace> with WidgetsBindingObserver {
  late LabRepository api;
  SessionController get session => widget.session;
  String w(String key) => Words.of(context)(key);
  List<StaffSite> sites = [];
  StaffSite? selected;
  JsonMap? factor,
      setup,
      operations,
      workflow,
      booking,
      address,
      identity,
      schedule,
      stats;
  List<JsonMap> correctionTasks = [];
  JsonMap? correction;
  int correctionOffset = 0;
  List<JsonMap> queue = [],
      tasks = [],
      rules = [],
      catalog = [],
      inventory = [],
      cases = [],
      lots = [];
  String? controlOutcome;
  String? filter, notice, scan;
  int offset = 0, page = 0;
  bool busy = false, checking = false, review = false;
  ApiProblem? error;
  Timer? timer, expiry, addressExpiry;
  _Form? form;
  final fields = <String, TextEditingController>{};

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    api = LabRepository(session);
    unawaited(run(start));
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    clear();
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused ||
        state == AppLifecycleState.detached) {
      clear();
      if (mounted) setState(() {});
    } else if (state == AppLifecycleState.resumed && !api.allowed && mounted) {
      restart();
    }
  }

  void update(VoidCallback fn) {
    if (mounted) setState(fn);
  }

  void wipe() {
    for (final f in fields.values) {
      f.dispose();
    }
    fields.clear();
    form = null;
    review = false;
  }

  void clear() {
    correctionTasks = [];
    correction = null;
    correctionOffset = 0;
    timer?.cancel();
    expiry?.cancel();
    addressExpiry?.cancel();
    api.dispose();
    wipe();
    factor = setup = operations = workflow = booking = address = identity =
        schedule = stats = null;
    sites = [];
    selected = null;
    queue = [];
    tasks = [];
    rules = [];
    catalog = [];
    inventory = [];
    cases = [];
    filter = notice = scan = controlOutcome = null;
    lots = [];
    offset = page = 0;
    busy = checking = false;
    error = null;
  }

  void restart() {
    if (!mounted) return;
    clear();
    api = LabRepository(session);
    unawaited(run(start));
  }

  Future<void> run(Future<void> Function() task) async {
    if (busy || !mounted) return;
    final current = api;
    setState(() {
      busy = true;
      error = null;
      notice = null;
    });
    try {
      await task();
    } catch (e) {
      if (!mounted || current != api) return;
      final problem = e is ApiFailure ? e.problem : ApiProblem.invalidResponse;
      if (problem == ApiProblem.forbidden ||
          problem == ApiProblem.unauthorized ||
          problem == ApiProblem.sessionExpired ||
          (selected != null && problem == ApiProblem.notFound)) {
        clear();
      }
      error = problem;
    } finally {
      if (mounted && current == api) {
        setState(() {
          busy = false;
        });
      }
    }
  }

  Future<void> start() async {
    final current = api;
    final state = await current.factor();
    factor = state;
    if (state['verified'] != true) return;
    final duration = DateTime.parse(field<String>(state, 'expires_at'))
        .difference(DateTime.now());
    if (duration <= Duration.zero) throw const ApiFailure(ApiProblem.forbidden);
    expiry = Timer(duration, restart);
    sites = await current.sites(offset: offset);
  }

  Future<void> recheck() async {
    final current = api;
    final s = selected;
    if (checking || s == null) return;
    checking = true;
    try {
      await current.verify(s, offset);
    } catch (_) {
      if (mounted && api == current) restart();
    } finally {
      if (current == api) checking = false;
    }
  }

  Future<void> open(StaffSite s) async {
    final current = api;
    await current.verify(s, offset);
    selected = s;
    timer?.cancel();
    timer = Timer.periodic(
      const Duration(seconds: 20),
      (_) => unawaited(recheck()),
    );
    await reload();
  }

  Future<void> reload() async {
    correctionTasks = [];
    correction = null;
    correctionOffset = 0;
    final current = api;
    final s = selected!;
    identity = address = null;
    switch (s.role) {
      case Role.labAdmin:
      case Role.branchAdmin:
        final adminReads = await Future.wait([
          current.get(s, '/operations'),
          if (s.role == Role.labAdmin || s.grant['profile'] == true)
            current.get(s, '/booking-statistics'),
        ]);
        current.guard();
        operations = object(adminReads.first);
        stats = adminReads.length > 1 ? object(adminReads[1]) : null;
        if (s.role == Role.labAdmin) {
          final profile = await current.get(s, '/schedule');
          schedule = profile == null ? null : object(profile);
          if (schedule != null && s.grant['status'] == 'ACTIVE') {
            catalog = await current.list(
              s,
              '/catalog',
              query: {'day': apiDay(DateTime.now())},
            );
          }
          rules = await current.policies(s);
        }
      case Role.receptionist:
        final fresh = await current.list(
          s,
          '/queue',
          query: {'offset': '$page', 'reference': ?filter},
        );
        queue = fresh;
        if (booking != null) {
          final matches = fresh.where((b) => b['id'] == booking!['id']);
          if (matches.isEmpty) {
            booking = workflow = null;
          } else {
            await details(matches.first);
          }
        }
      case Role.phlebotomist:
        tasks = await current.list(s, '/visits');
      case Role.technician:
        final data = await Future.wait([
          current.list(s, '/bench'),
          current.policies(s),
        ]);
        current.guard();
        tasks = data[0];
        rules = data[1];
      case Role.pathologist:
        final data = await Future.wait([
          current.list(s, '/review-tasks'),
          current.list(s, '/assigned-cases'),
          current.policies(s),
        ]);
        current.guard();
        tasks = data[0];
        cases = data[1];
        rules = data[2];
      default:
        throw const ApiFailure(ApiProblem.forbidden);
    }
  }

  Future<void> details(JsonMap b) async {
    final id = resourceId(b, 'id');
    final result = object(await api.get(selected!, '/bookings/$id/workflow'));
    if (b['order_id'] != result['order_id']) {
      throw const ApiFailure(ApiProblem.conflict);
    }
    wipe();
    booking = b;
    workflow = result;
  }

  void begin(
    String title,
    String detail,
    List<String> labels,
    Commit save, {
    bool privileged = false,
  }) {
    if (busy) return;
    setState(() {
      wipe();
      error = null;
      notice = null;
      address = null;
      identity = null;
      form = (
        title: title,
        detail: detail,
        labels: labels,
        commit: save,
        id: bookingRequestId(),
        privileged: privileged,
      );
    });
  }

  Future<void> submit() async {
    final f = form!, s = selected!, current = api;
    final values = {for (final key in f.labels) key: value(key)};
    if (values.values.any((v) => v.isEmpty)) {
      throw const ApiFailure(ApiProblem.validation);
    }
    if (!review) {
      review = true;
      return;
    }
    await current.verify(s, offset);
    if (f.privileged) {
      final secret = fields['Account password']!;
      final password = secret.text;
      secret.clear();
      if (password.isEmpty) throw const ApiFailure(ApiProblem.validation);
      await current.confirm(password);
    }
    await f.commit(current, s, values, f.id);
    current.guard();
    wipe();
    notice = 'Saved by the laboratory service';
    await reload();
  }

  String value(String key) => fields[key]?.text.trim() ?? '';
  Widget input(String key, {bool secret = false, int max = 128}) => TextField(
    key: ValueKey(key),
    controller: fields.putIfAbsent(key, TextEditingController.new),
    enabled: !busy,
    decoration: InputDecoration(labelText: w(key), counterText: ''),
    obscureText: secret,
    maxLength: max,
    enableSuggestions: false,
    autocorrect: false,
    enableIMEPersonalizedLearning: false,
  );
  Widget action(
    String title,
    VoidCallback onTap, {
    IconData icon = Icons.arrow_forward_rounded,
  }) => FilledButton.tonalIcon(
    onPressed: busy ? null : onTap,
    icon: Icon(icon),
    label: Text(w(title)),
  );
  Widget command(
    String title,
    Future<void> Function() task, {
    IconData icon = Icons.arrow_forward_rounded,
  }) => action(title, () => run(task), icon: icon);
  Widget heading(String title) =>
      Text(w(title), style: Theme.of(context).textTheme.titleLarge);
  Widget card(
    String title,
    String detail, {
    VoidCallback? tap,
    IconData icon = Icons.assignment_outlined,
  }) => Card(
    clipBehavior: Clip.antiAlias,
    child: ListTile(
      leading: Icon(icon, color: Theme.of(context).colorScheme.primary),
      title: Text(title),
      subtitle: Text(detail),
      onTap: busy ? null : tap,
      trailing: tap == null ? null : const Icon(Icons.chevron_right),
    ),
  );
  List<Widget> editor(_Form f) => [
    heading(f.title),
    Text(f.detail),
    if (review) ...[
      for (final key in f.labels) Text('${w(key)}  ${value(key)}'),
      if (f.privileged) input('Account password', secret: true, max: 512),
      command('Confirm and submit', submit, icon: Icons.check),
      action(
        'Edit',
        () => setState(() {
          fields['Account password']?.clear();
          review = false;
        }),
      ),
    ] else ...[
      for (final label in f.labels) input(label),
      command('Review', submit),
    ],
    action('Cancel', () => setState(wipe), icon: Icons.close),
  ];
  List<Widget> mfa() {
    final enroll = factor!['enabled'] != true && setup == null;
    final label = enroll
        ? 'Account password'
        : setup == null
        ? 'Authenticator or recovery code'
        : 'Authenticator code';
    return [
      heading('Verify laboratory session'),
      if (setup != null) ...[
        Text(
          w(
            'Enter this key in your authenticator and save the recovery codes privately.',
          ),
        ),
        Text(field<String>(setup!, 'secret')),
        Text((setup!['recovery_codes'] as List).join('\n')),
      ],
      input(label, secret: true, max: 512),
      command(enroll ? 'Set up authenticator' : 'Verify', () async {
        final proof = fields[label]!.text;
        fields[label]!.clear();
        if (enroll) {
          setup = await api.factor(action: 'enroll', data: {'password': proof});
        } else {
          await api.factor(
            action: setup == null ? 'verify' : 'activate',
            data: {'code': proof.trim()},
          );
          setup = null;
          wipe();
          await start();
        }
      }),
    ];
  }

  List<Widget> body() {
    final words = Words.of(context);
    final s = selected;
    if (factor == null) return [if (!busy) action('Try again', restart)];
    if (factor!['verified'] != true) return mfa();
    if (s == null) {
      return [
        heading('Choose an authorized branch'),
        if (sites.isEmpty && !busy) Text(w('No active assignment')),
        for (final item in sites)
          card(
            item.name,
            '${words.role(item.role)} · ${item.grant["status"]}',
            icon: Icons.business_outlined,
            tap: () => run(() => open(item)),
          ),
        if (offset > 0)
          command('Previous', () async {
            offset -= 50;
            sites = await api.sites(offset: offset);
          }),
        if (sites.map((e) => e.id).toSet().length == 50)
          command('Next', () async {
            offset += 50;
            sites = await api.sites(offset: offset);
          }),
      ];
    }
    if (form != null) return editor(form!);
    return [
      card(s.name, words.role(s.role), icon: Icons.local_hospital_outlined),
      if (!busy)
        ...switch (s.role) {
          Role.labAdmin || Role.branchAdmin => administration(s),
          Role.receptionist => reception(s),
          Role.phlebotomist => visits(s),
          Role.technician => bench(s),
          Role.pathologist => reviewTasks(s),
          _ => <Widget>[],
        },
    ];
  }

  void back() {
    if (busy) return;
    if (form != null) {
      setState(wipe);
      return;
    }
    if (booking != null) {
      setState(() {
        wipe();
        booking = workflow = identity = null;
      });
      return;
    }
    restart();
  }

  @override
  Widget build(BuildContext context) {
    final lang = Localizations.localeOf(context).languageCode;
    return PopScope(
      canPop: selected == null && form == null,
      onPopInvokedWithResult: (done, _) {
        if (!done) back();
      },
      child: Scaffold(
        appBar: AppBar(
          leading: selected == null ? null : BackButton(onPressed: back),
          title: Text(api.workspace.labName ?? w('Laboratory')),
          actions: [
            if (selected != null && form == null)
              InboxButton(
                session,
                selected!.role,
                (_) => run(reload),
                site: selected!.id,
              ),
            if (selected != null && form == null)
              IconButton(
                tooltip: w('Refresh'),
                icon: const Icon(Icons.refresh),
                onPressed: busy ? null : () => run(reload),
              ),
            PopupMenuButton<String>(
              tooltip: w('Account'),
              onSelected: (value) {
                if (value == 'language') {
                  widget.changeLanguage(Locale(lang == 'hi' ? 'en' : 'hi'));
                }
                if (value == 'workspace') session.chooseWorkspace();
                if (value == 'logout') session.logout();
              },
              itemBuilder: (_) => [
                PopupMenuItem(
                  value: 'language',
                  child: Text(lang == 'hi' ? 'English' : 'हिन्दी'),
                ),
                if ((session.profile?.workspaces.length ?? 0) > 1)
                  PopupMenuItem(
                    value: 'workspace',
                    child: Text(w('Switch workspace')),
                  ),
                PopupMenuItem(value: 'logout', child: Text(w('Sign out'))),
              ],
            ),
          ],
        ),
        body: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 780),
              child: ListView(
                key: ValueKey((
                  selected?.id,
                  selected?.role,
                  form?.id,
                  booking?['id'],
                  review,
                )),
                padding: const EdgeInsets.all(16),
                children: [
                  for (final child in <Widget>[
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
                    if (notice != null)
                      Semantics(liveRegion: true, child: Text(w(notice!))),
                    ...body(),
                  ])
                    Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: child,
                    ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
