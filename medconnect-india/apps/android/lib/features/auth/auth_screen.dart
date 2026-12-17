import 'dart:async';

import 'package:material_ui/material_ui.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../app/configuration.dart';
import '../../app/strings.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/widgets.dart';
import 'auth_contracts.dart';
import 'session_controller.dart';

enum AuthPage { welcome, login, register, reset, recover }

class AuthScreen extends StatefulWidget {
  const AuthScreen({
    required this.page,
    required this.changePage,
    required this.config,
    required this.session,
    required this.changeLanguage,
    super.key,
  });
  final AuthPage page;
  final ValueChanged<AuthPage> changePage;
  final AppConfig config;
  final SessionController session;
  final ValueChanged<Locale> changeLanguage;

  @override
  State<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends State<AuthScreen> with WidgetsBindingObserver {
  final _form = GlobalKey<FormState>();
  final _controllers = <String, TextEditingController>{};
  bool _busy = false, _confirmReset = false, _codeRequested = false;
  bool _completed = false, _passwordVisible = false, _requiresBirthYear = false;
  Timer? _resendTimer;
  String? _notice, _recoveredId;
  ApiProblem? _problem;

  TextEditingController _controller(String label) =>
      _controllers.putIfAbsent(label, TextEditingController.new);
  String _text(String name) => _controller(name).text.trim();
  String _secret(String name) => _controller(name).text;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.hidden ||
        state == AppLifecycleState.paused) {
      for (final label in const [
        'Password',
        'New password',
        'Reset code',
        'Verification code',
      ]) {
        _controllers[label]?.clear();
      }
      if (_passwordVisible) setState(() => _passwordVisible = false);
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _resendTimer?.cancel();
    for (final controller in _controllers.values) {
      controller.clear();
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _run(Future<void> Function() action) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _problem = null;
      _notice = null;
    });
    try {
      await action();
    } on ApiFailure catch (error) {
      if (mounted) {
        setState(() {
          _problem = error.problem;
          if (error.retryAfter case final wait?) _waitForResend(wait);
        });
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Widget _field(
    String label, {
    bool secret = false,
    TextInputType? keyboard,
    String? Function(String)? validate,
    String? autofill,
    bool readOnly = false,
  }) {
    final words = Words.of(context);
    final passwordField = label == 'Password' || label == 'New password';
    return TextFormField(
      key: ValueKey(label),
      controller: _controller(label),
      enabled: !_busy,
      readOnly: readOnly,
      obscureText: secret && !(passwordField && _passwordVisible),
      keyboardType: keyboard,
      autocorrect: !secret,
      enableSuggestions: !secret,
      autofillHints: autofill == null ? null : [autofill],
      decoration: InputDecoration(
        labelText: words(label),
        suffixIcon: passwordField
            ? IconButton(
                tooltip: words(
                  _passwordVisible ? 'Hide password' : 'Show password',
                ),
                onPressed: _busy
                    ? null
                    : () => setState(() {
                        _passwordVisible = !_passwordVisible;
                      }),
                icon: Icon(
                  _passwordVisible ? Icons.visibility_off : Icons.visibility,
                ),
              )
            : null,
      ),
      validator: (value) {
        final error = validate?.call(value ?? '');
        return error == null ? null : words(error);
      },
    );
  }

  String? _email(String input) =>
      RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(input.trim())
      ? null
      : 'Enter a valid email address.';
  String? _newPassword(String input) => input.length >= 8 && input.length <= 128
      ? null
      : 'Use at least 8 characters.';
  String? _phone(String input) =>
      RegExp(r'^\+?[0-9]{10,15}$').hasMatch(input.trim())
      ? null
      : 'Enter a valid phone number.';

  String? _birthYear(String input) {
    if (input.trim().isEmpty && !_requiresBirthYear) return null;
    final year = int.tryParse(input.trim());
    return year != null && year >= 1900 && year <= DateTime.now().year
        ? null
        : 'Enter a valid birth year.';
  }

  void _waitForResend(Duration delay) {
    _resendTimer?.cancel();
    if (delay > Duration.zero) {
      _resendTimer = Timer(delay, () {
        if (mounted) setState(() {});
      });
    }
  }

  Future<void> _sendCode(OtpPurpose purpose) async {
    final receipt = await widget.session.service.requestOtp(
      _text('Phone number'),
      purpose,
    );
    if (!mounted) return;
    _controller('Verification code').clear();
    _waitForResend(receipt.resendDelay);
    _codeRequested = true;
    _notice = purpose == OtpPurpose.registration
        ? 'Check your SMS for the code to verify your mobile number.'
        : 'If the number is eligible, check your SMS for a verification code.';
  }

  void _changeNumber() => setState(() {
    _controller('Verification code').clear();
    _controller('Password').clear();
    _controller('Legal name').clear();
    _controller('Birth year (if needed)').clear();
    _resendTimer?.cancel();
    _codeRequested = false;
    _requiresBirthYear = false;
    _problem = null;
    _notice = null;
  });

  Future<void> _submit() async {
    if (_form.currentState?.validate() != true) return;
    FocusScope.of(context).unfocus();
    final service = widget.session.service;
    final email = _text('Email');
    switch (widget.page) {
      case AuthPage.login:
        final password = _secret('Password');
        _controller('Password').clear();
        await widget.session.login(email, password);
      case AuthPage.register:
        if (!_codeRequested) {
          await _sendCode(OtpPurpose.registration);
          return;
        }
        final code = _text('Verification code');
        _controller('Verification code').clear();
        await service.enrollPatient(
          AccountRegistration(_text('Full name'), email, _secret('Password')),
          _text('Phone number'),
          code,
          int.tryParse(_text('Birth year (if needed)')),
        );
        if (!mounted) return;
        _controller('Password').clear();
        _completed = true;
        _notice =
            'Mobile number verified and account created. Sign in to continue.';
      case AuthPage.reset:
        if (_confirmReset) {
          final code = _text('Reset code');
          _controller('Reset code').clear();
          await service.confirmReset(code, _secret('New password'));
          if (!mounted) return;
          _controller('Reset code').clear();
          _controller('New password').clear();
          _completed = true;
          _notice = 'Password reset confirmed. Sign in with your new password.';
        } else {
          await service.requestReset(email);
          if (!mounted) return;
          _confirmReset = true;
          _notice =
              'If the account is eligible, check your email for a reset code.';
        }
      case AuthPage.recover:
        final phone = _text('Phone number');
        if (_codeRequested) {
          final code = _secret('Verification code').trim();
          _controller('Verification code').clear();
          final result = await service.recoverHealthId(
            phone,
            code,
            _text('Legal name'),
            int.tryParse(_text('Birth year (if needed)')),
          );
          if (!mounted) return;
          if (result.found) {
            _recoveredId = result.healthId;
            _completed = true;
            _controller('Legal name').clear();
            _controller('Birth year (if needed)').clear();
          } else {
            _requiresBirthYear = result.challenge == 'BIRTH_YEAR';
            _notice = result.challenge != null
                ? 'Request a new code and enter your legal name and birth year.'
                : 'Identity could not be confirmed. Contact an authorized laboratory for help.';
          }
        } else {
          await _sendCode(OtpPurpose.recovery);
        }
      case AuthPage.welcome:
        break;
    }
  }

  Future<void> _openLegal(String path) async {
    final legal = widget.config.legalOrigin;
    if (legal == null) return;
    try {
      if (await launchUrl(
        legal.replace(path: path),
        mode: LaunchMode.externalApplication,
      )) {
        return;
      }
    } catch (_) {
      // Keep provider errors out of the patient-facing message.
    }
    if (mounted) setState(() => _notice = 'Could not open this link.');
  }

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    final theme = Theme.of(context);
    final page = widget.page;
    final email = _field(
      'Email',
      keyboard: TextInputType.emailAddress,
      validate: _email,
      autofill: AutofillHints.email,
    );
    final password = _field(
      'Password',
      secret: true,
      autofill: page == AuthPage.register
          ? AutofillHints.newPassword
          : AutofillHints.password,
      validate: page == AuthPage.register
          ? _newPassword
          : (p) => p.isEmpty ? 'Enter your password.' : null,
    );
    final title = switch (page) {
      AuthPage.welcome => 'AAROGEN',
      AuthPage.login => 'Sign in',
      AuthPage.register => 'Create account',
      AuthPage.reset => 'Reset password',
      AuthPage.recover => 'Recover Health ID',
    };

    return Scaffold(
      appBar: AppBar(
        title: page == AuthPage.welcome ? null : const Text('AAROGEN'),
        leading: page == AuthPage.welcome
            ? null
            : IconButton(
                tooltip: MaterialLocalizations.of(context).backButtonTooltip,
                icon: const BackButtonIcon(),
                onPressed: _busy
                    ? null
                    : () => widget.changePage(
                        page == AuthPage.login
                            ? AuthPage.welcome
                            : AuthPage.login,
                      ),
              ),
        actions: [
          PopupMenuButton<Locale>(
            tooltip: words('Language'),
            icon: const Icon(Icons.language),
            onSelected: widget.changeLanguage,
            itemBuilder: (_) => const [
              PopupMenuItem(value: Locale('en'), child: Text('English')),
              PopupMenuItem(value: Locale('hi'), child: Text('हिन्दी')),
            ],
          ),
        ],
      ),
      body: PageContent(
        center: page == AuthPage.welcome,
        children: [
          if (page == AuthPage.welcome) ...[
            Center(
              child: Container(
                width: 150,
                height: 150,
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  color: theme.colorScheme.surface,
                  boxShadow: const [
                    BoxShadow(
                      color: Color(0x170756B8),
                      blurRadius: 30,
                      offset: Offset(0, 12),
                    ),
                  ],
                ),
                padding: const EdgeInsets.all(15),
                child: Image.asset(
                  Brand.logo,
                  cacheWidth: 512,
                  fit: BoxFit.contain,
                  excludeFromSemantics: true,
                ),
              ),
            ),
            Text(
              title,
              textAlign: TextAlign.center,
              style: theme.textTheme.displaySmall?.copyWith(
                fontWeight: FontWeight.w800,
                letterSpacing: 2,
              ),
            ),
            Text(
              words('Your health records and care in one place.'),
              textAlign: TextAlign.center,
              style: theme.textTheme.titleMedium,
            ),
            const SizedBox(height: 8),
            FilledButton(
              onPressed: () => widget.changePage(AuthPage.login),
              child: Text(words('Sign in')),
            ),
            OutlinedButton(
              onPressed: () => widget.changePage(AuthPage.register),
              child: Text(words('Create account')),
            ),
          ] else ...[
            Text(
              words(title),
              style: theme.textTheme.headlineMedium?.copyWith(
                fontWeight: FontWeight.w700,
              ),
            ),
            if (page == AuthPage.register && _codeRequested && !_completed)
              Text(
                words('Verify your mobile number'),
                style: theme.textTheme.titleLarge,
              ),
            if (!_completed)
              AutofillGroup(
                onDisposeAction: AutofillContextAction.cancel,
                child: Form(
                  key: _form,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    spacing: Brand.gap,
                    children: [
                      if (page == AuthPage.login) ...[email, password],
                      if (page == AuthPage.register || page == AuthPage.recover)
                        _field(
                          'Phone number',
                          keyboard: TextInputType.phone,
                          validate: _phone,
                          readOnly: _codeRequested,
                        ),
                      if ((page == AuthPage.register ||
                              page == AuthPage.recover) &&
                          _codeRequested)
                        _field(
                          'Verification code',
                          secret: true,
                          keyboard: TextInputType.number,
                          autofill: AutofillHints.oneTimeCode,
                          validate: (v) =>
                              RegExp(r'^[0-9]{6}$').hasMatch(v.trim())
                              ? null
                              : 'Enter the six-digit code.',
                        ),
                      if (page == AuthPage.register && _codeRequested) ...[
                        _field(
                          'Full name',
                          autofill: AutofillHints.name,
                          validate: (v) => v.trim().length < 2
                              ? 'Enter your full name.'
                              : null,
                        ),
                        email,
                        password,
                        _field(
                          'Birth year (if needed)',
                          keyboard: TextInputType.number,
                          validate: _birthYear,
                        ),
                      ],
                      if (page == AuthPage.reset) ...[
                        if (!_confirmReset)
                          email
                        else ...[
                          _field(
                            'Reset code',
                            secret: true,
                            validate: (v) => v.trim().isEmpty
                                ? 'Enter your reset code.'
                                : null,
                          ),
                          _field(
                            'New password',
                            secret: true,
                            validate: _newPassword,
                          ),
                        ],
                      ],
                      if (page == AuthPage.recover && _codeRequested) ...[
                        _field(
                          'Legal name',
                          validate: (v) => v.trim().length < 2
                              ? 'Enter your full name.'
                              : null,
                        ),
                        _field(
                          'Birth year (if needed)',
                          keyboard: TextInputType.number,
                          validate: _birthYear,
                        ),
                      ],
                      FilledButton(
                        onPressed:
                            _busy ||
                                (!_codeRequested &&
                                    (page == AuthPage.register ||
                                        page == AuthPage.recover) &&
                                    _resendTimer?.isActive == true)
                            ? null
                            : () => _run(_submit),
                        child: Text(
                          words(switch (page) {
                            AuthPage.reset =>
                              _confirmReset
                                  ? 'Confirm reset'
                                  : 'Send reset code',
                            AuthPage.recover =>
                              _codeRequested
                                  ? 'Recover Health ID'
                                  : 'Send verification code',
                            AuthPage.register =>
                              _codeRequested
                                  ? 'Verify and create account'
                                  : 'Send verification code',
                            _ => title,
                          }),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            if (_codeRequested && !_completed)
              Wrap(
                alignment: WrapAlignment.center,
                children: [
                  TextButton(
                    onPressed: _busy || _resendTimer?.isActive == true
                        ? null
                        : () => _run(
                            () => _sendCode(
                              page == AuthPage.register
                                  ? OtpPurpose.registration
                                  : OtpPurpose.recovery,
                            ),
                          ),
                    child: Text(words('Resend code')),
                  ),
                  TextButton(
                    onPressed: _busy ? null : _changeNumber,
                    child: Text(words('Change number')),
                  ),
                ],
              ),
            if ((page == AuthPage.register || page == AuthPage.recover) &&
                !_codeRequested &&
                const {
                  ApiProblem.verificationCooldown,
                  ApiProblem.deliveryUnconfirmed,
                  ApiProblem.timeout,
                  ApiProblem.network,
                  ApiProblem.unavailable,
                }.contains(_problem))
              TextButton(
                onPressed: _busy
                    ? null
                    : () {
                        if (_form.currentState?.validate() == true) {
                          setState(() {
                            _codeRequested = true;
                            _problem = null;
                          });
                        }
                      },
                child: Text(words('I already have a verification code')),
              ),
            if (page == AuthPage.login)
              Wrap(
                alignment: WrapAlignment.center,
                children: [
                  TextButton(
                    onPressed: () => widget.changePage(AuthPage.reset),
                    child: Text(words('Forgot password?')),
                  ),
                  TextButton(
                    onPressed: () => widget.changePage(AuthPage.recover),
                    child: Text(words('Recover Health ID')),
                  ),
                ],
              ),
            if (page == AuthPage.reset && !_completed)
              TextButton(
                onPressed: _busy
                    ? null
                    : () => setState(() {
                        _confirmReset = !_confirmReset;
                        _controller('Reset code').clear();
                        _controller('New password').clear();
                        _notice = null;
                      }),
                child: Text(
                  words(
                    _confirmReset
                        ? 'Request another reset code'
                        : 'Confirm reset',
                  ),
                ),
              ),
            if ((page == AuthPage.register || _completed) && !_busy)
              TextButton(
                onPressed: () => widget.changePage(AuthPage.login),
                child: Text(words('Sign in')),
              ),
          ],
          if (_busy) const LinearProgressIndicator(),
          if (_problem ?? widget.session.problem case final problem?)
            MessagePanel(
              _confirmReset && problem == ApiProblem.validation
                  ? words(
                      'The reset code is invalid or expired. Request a new one.',
                    )
                  : words.problem(problem),
              icon: Icons.error_outline,
            ),
          if (widget.session.localOnlySignOut)
            MessagePanel(
              words(
                'Signed out on this device. Server sign-out could not be confirmed.',
              ),
            ),
          if (_notice case final notice?) MessagePanel(words(notice)),
          if (_recoveredId case final healthId?)
            MessagePanel(
              '${words('Permanent Health ID')} · $healthId',
              icon: Icons.badge_outlined,
            ),
          if (widget.config.legalOrigin != null)
            Wrap(
              alignment: WrapAlignment.center,
              spacing: 10,
              children: [
                TextButton(
                  onPressed: () => _openLegal('/privacy'),
                  child: Text(words('Privacy policy')),
                ),
                TextButton(
                  onPressed: () => _openLegal('/terms'),
                  child: Text(words('Terms of use')),
                ),
              ],
            ),
        ],
      ),
    );
  }
}
