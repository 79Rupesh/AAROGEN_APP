import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../core/api_client.dart';
import '../core/widgets.dart';
import '../features/auth/auth_contracts.dart';
import '../features/auth/auth_screen.dart';
import '../features/auth/session_controller.dart';
import '../features/lab/health_card_scanner.dart';
import '../features/patient/patient_dashboard.dart';
import 'configuration.dart';
import 'strings.dart';
import 'theme.dart';

class AarogenApp extends StatefulWidget {
  const AarogenApp({required this.config, required this.session, super.key});
  final AppConfig? config;
  final SessionController? session;

  @override
  State<AarogenApp> createState() => _AarogenAppState();
}

class _AarogenAppState extends State<AarogenApp> with WidgetsBindingObserver {
  Locale? _locale;
  AuthPage _authPage = AuthPage.welcome;
  DateTime? _backgroundAt;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    unawaited(widget.session?.restore());
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused ||
        state == AppLifecycleState.hidden) {
      _backgroundAt ??= DateTime.now();
    } else if (state == AppLifecycleState.resumed) {
      final at = _backgroundAt;
      _backgroundAt = null;
      if (at != null) unawaited(widget.session?.revalidate());
    }
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'AAROGEN',
    debugShowCheckedModeBanner: false,
    theme: Brand.theme(Brightness.light),
    darkTheme: Brand.theme(Brightness.dark),
    locale: _locale,
    supportedLocales: const [Locale('en'), Locale('hi')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    initialRoute: '/',
    home: Builder(
      builder: (context) {
        final config = widget.config;
        final session = widget.session;
        final words = Words.of(context);
        if (config == null || session == null) {
          return Scaffold(
            body: PageContent(
              center: true,
              children: [
                MessagePanel(
                  words('App configuration is unavailable.'),
                  icon: Icons.error_outline,
                ),
              ],
            ),
          );
        }
        return ListenableBuilder(
          listenable: session,
          builder: (context, _) {
            return switch (session.state) {
              SessionState.checking => Scaffold(
                body: PageContent(
                  center: true,
                  children: [
                    Image.asset(
                      Brand.logo,
                      height: 104,
                      excludeFromSemantics: true,
                    ),
                    const Text('AAROGEN', textAlign: TextAlign.center),
                    Semantics(
                      liveRegion: true,
                      child: Text(
                        words('Checking your session…'),
                        textAlign: TextAlign.center,
                      ),
                    ),
                    const LinearProgressIndicator(),
                  ],
                ),
              ),
              SessionState.unavailable => Scaffold(
                body: PageContent(
                  center: true,
                  children: [
                    if (session.problem case final problem?)
                      MessagePanel(
                        words.problem(problem),
                        icon: Icons.error_outline,
                      ),
                    FilledButton(
                      onPressed: session.restore,
                      child: Text(words('Try again')),
                    ),
                    TextButton(
                      onPressed: session.logout,
                      child: Text(words('Sign out')),
                    ),
                  ],
                ),
              ),
              SessionState.signedOut
                  when session.problem == ApiProblem.sessionExpired =>
                Scaffold(
                  body: PageContent(
                    center: true,
                    children: [
                      MessagePanel(
                        words.problem(ApiProblem.sessionExpired),
                        icon: Icons.lock_clock_outlined,
                      ),
                      FilledButton(
                        onPressed: () {
                          setState(() => _authPage = AuthPage.login);
                          session.acknowledgeExpiry();
                        },
                        child: Text(words('Sign in')),
                      ),
                    ],
                  ),
                ),
              SessionState.signedOut => AuthScreen(
                key: ValueKey(_authPage),
                page: _authPage,
                changePage: (page) => setState(() => _authPage = page),
                config: config,
                session: session,
                changeLanguage: (locale) => setState(() => _locale = locale),
              ),
              SessionState.selecting => _WorkspaceSelection(session),
              SessionState.ready => switch (session.workspace) {
                final selected?
                    when session.profile?.workspaces.contains(selected) ==
                        true =>
                  selected.role == Role.patient
                      ? PatientDashboard(
                          session,
                          key: ValueKey(selected),
                          changeLanguage: (locale) =>
                              setState(() => _locale = locale),
                        )
                      : _RoleWorkspace(
                          session,
                          selected,
                          key: ValueKey(selected),
                        ),
                _ => _WorkspaceSelection(session),
              },
            };
          },
        );
      },
    ),
  );
}

class _WorkspaceSelection extends StatelessWidget {
  const _WorkspaceSelection(this.session);
  final SessionController session;

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    final options = session.profile?.workspaces ?? const [];
    return Scaffold(
      appBar: AppBar(title: Text(words('Select a workspace'))),
      body: PageContent(
        children: [
          if (options.isEmpty)
            MessagePanel(words('No authorized workspace is available.')),
          for (final choice in options)
            OutlinedButton(
              onPressed: () => session.select(choice),
              child: Padding(
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Text(
                  choice.labName == null
                      ? words.role(choice.role)
                      : '${words.role(choice.role)} · ${choice.labName}',
                ),
              ),
            ),
          TextButton(onPressed: session.logout, child: Text(words('Sign out'))),
        ],
      ),
    );
  }
}

class _RoleWorkspace extends StatelessWidget {
  const _RoleWorkspace(this.session, this.workspace, {super.key});
  final SessionController session;
  final Workspace workspace;

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    final profile = session.profile!;
    return Scaffold(
      appBar: AppBar(
        title: Text(words.role(workspace.role)),
        actions: [
          if (profile.workspaces.length > 1)
            IconButton(
              tooltip: words('Switch workspace'),
              onPressed: session.chooseWorkspace,
              icon: const Icon(Icons.swap_horiz),
            ),
          IconButton(
            tooltip: words('Sign out'),
            onPressed: session.logout,
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: PageContent(
        children: [
          Text(profile.name, style: Theme.of(context).textTheme.headlineSmall),
          if (workspace.labName case final lab?) Text(lab),
          if (workspace.role == Role.doctor)
            MessagePanel(
              words(
                profile.verifiedDoctor
                    ? 'Professional verification confirmed'
                    : 'Professional verification required',
              ),
            ),
          if (workspace.labId != null)
            HealthCardScanner(session)
          else
            MessagePanel(
              words(
                'Clinical tools will be available in a later Android milestone.',
              ),
            ),
        ],
      ),
    );
  }
}
