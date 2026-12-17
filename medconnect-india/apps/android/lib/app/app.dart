import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../core/api_client.dart';
import '../core/widgets.dart';
import '../features/auth/auth_contracts.dart';
import '../features/auth/auth_screen.dart';
import '../features/doctor/doctor_workspace.dart';
import '../features/auth/session_controller.dart';
import '../features/lab/lab_workspace.dart';
import '../features/patient/patient_dashboard.dart';
import 'configuration.dart';
import 'app_guard.dart';
import 'strings.dart';
import 'theme.dart';

class AarogenApp extends StatefulWidget {
  const AarogenApp({
    required this.config,
    required this.session,
    this.protection,
    super.key,
  });
  final DeviceProtection? protection;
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
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) unawaited(widget.session?.restore());
    });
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
      // AppGuard revalidates after system unlock when a device lock is active.
      if (at != null && widget.protection == null) {
        unawaited(widget.session?.revalidate());
      }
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
    builder: (context, child) =>
        widget.session != null && widget.protection != null
        ? AppGuard(
            session: widget.session!,
            protection: widget.protection!,
            child: child!,
          )
        : child!,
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
                      cacheWidth: 384,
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
                      : selected.role == Role.doctor
                      ? DoctorWorkspace(
                          session,
                          key: ValueKey(selected),
                          changeLanguage: (locale) =>
                              setState(() => _locale = locale),
                        )
                      : LabWorkspace(
                          session,
                          changeLanguage: (locale) =>
                              setState(() => _locale = locale),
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
