import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:material_ui/material_ui.dart';

import '../features/auth/session_controller.dart';
import '../core/api_client.dart';
import 'strings.dart';

const mobileChannel = MethodChannel('aarogen/mobile');

abstract interface class DeviceProtection {
  Future<int> load();
  Future<void> write(int minutes);
  Future<bool> confirm(bool hindi);
  Future<bool> available();
}

class AndroidProtection implements DeviceProtection {
  const AndroidProtection();
  static const storage = FlutterSecureStorage();
  static const key = 'aarogen.device.lock.v1';
  @override
  Future<int> load() async {
    final raw = await storage.read(key: key);
    if (raw == null) return 0;
    final n = int.parse(raw);
    if (![1, 5, 15].contains(n)) throw const FormatException();
    return n;
  }

  @override
  Future<void> write(int minutes) => minutes == 0
      ? storage.delete(key: key)
      : storage.write(key: key, value: '$minutes');
  @override
  Future<bool> confirm(bool hindi) async =>
      await mobileChannel.invokeMethod<bool>('authenticate', {'hi': hindi}) ??
      false;
  @override
  Future<bool> available() async =>
      await mobileChannel.invokeMethod<bool>('available') ?? false;
}

class AppGuard extends StatefulWidget {
  const AppGuard({
    super.key,
    required this.session,
    required this.child,
    required this.protection,
  });
  final SessionController session;
  final Widget child;
  final DeviceProtection protection;
  @override
  AppGuardState createState() => AppGuardState();
}

class AppGuardState extends State<AppGuard> with WidgetsBindingObserver {
  int? minutes;
  String? restriction;
  int _policyGeneration = 0;
  Future<void> checkPolicy() async {
    final request = ++_policyGeneration;
    final client = widget.session.service.api;
    if (client.config.bookingBase == null) return;
    try {
      final build = field<int>(
        object(await mobileChannel.invokeMapMethod<String, Object?>('build')),
        'build',
      );
      final row = object(
        await client.request(
          'GET',
          '/lab-booking/mobile/version',
          booking: true,
        ),
      );
      final state = field<bool>(row, 'maintenance')
          ? 'Under maintenance'
          : build < field<int>(row, 'minimum')
          ? 'Update required'
          : null;
      if (mounted && request == _policyGeneration && restriction != state) {
        setState(() => restriction = state);
      }
    } on Exception {
      return;
    }
  }

  bool locked = true, busy = false, failed = false, paused = false;
  Timer? timer;
  int epoch = 0;
  bool _checkingReturn = false;

  Future<void> _resumeSession() async {
    final observed = epoch;
    if (widget.session.state == SessionState.ready ||
        widget.session.state == SessionState.selecting) {
      setState(() => _checkingReturn = true);
    }
    await widget.session.revalidate();
    if (mounted && !paused && observed == epoch && _checkingReturn) {
      setState(() => _checkingReturn = false);
    }
  }

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    widget.session.addListener(sessionChanged);
    unawaited(load());
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) unawaited(checkPolicy());
    });
  }

  Future<void> load() async {
    try {
      final value = await widget.protection.load();
      if (!mounted) return;
      setState(() {
        minutes = value;
        locked = value > 0;
        failed = false;
      });
    } catch (_) {
      if (mounted) setState(() => failed = true);
    }
  }

  void sessionChanged() {
    if (widget.session.state == SessionState.signedOut) {
      unawaited(clearPending());
    }
  }

  Future<void> clearPending() async {
    try {
      await mobileChannel.invokeMethod<void>('clear');
    } on PlatformException {
      return;
    } on MissingPluginException {
      return;
    }
  }

  void resetTimer() {
    timer?.cancel();
    if (!locked && (minutes ?? 0) > 0) {
      timer = Timer(Duration(minutes: minutes!), lock);
    }
  }

  void lock() {
    timer?.cancel();
    if (mounted && (minutes ?? 0) > 0 && !locked) {
      setState(() => locked = true);
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.paused ||
        state == AppLifecycleState.hidden) {
      paused = true;
      if (!busy) epoch++;
      lock();
    }
    if (state == AppLifecycleState.resumed) {
      final returning = paused;
      paused = false;
      if (!returning) return;
      if (!locked) unawaited(_resumeSession());
      unawaited(checkPolicy());
    }
  }

  Future<bool> authenticate() async {
    if (busy || paused) return false;
    final captured = epoch;
    setState(() {
      busy = true;
      failed = false;
    });
    try {
      final ok = await widget.protection.confirm(
        Localizations.localeOf(context).languageCode == 'hi',
      );
      return mounted && !paused && ok && epoch == captured;
    } catch (_) {
      return false;
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> unlock() async {
    if (!await authenticate()) {
      if (mounted) setState(() => failed = true);
      return;
    }
    if (!mounted) return;
    final observed = epoch;
    await widget.session.revalidate();
    if (mounted && !paused && observed == epoch) {
      setState(() => locked = false);
      resetTimer();
    }
  }

  Future<void> configure(int value) async {
    if (![0, 1, 5, 15].contains(value) || !await authenticate()) {
      throw const ApiFailure(ApiProblem.forbidden);
    }
    await widget.protection.write(value);
    if (mounted) {
      setState(() {
        minutes = value;
        locked = value != 0 && paused;
      });
      resetTimer();
    }
  }

  Future<void> forget() async {
    if (busy) return;
    setState(() => busy = true);
    try {
      await widget.session.logout();
      if (widget.session.state != SessionState.signedOut) {
        throw const ApiFailure(ApiProblem.storage);
      }
      await widget.protection.write(0);
      if (mounted) {
        setState(() {
          minutes = 0;
          locked = false;
          failed = false;
        });
      }
    } catch (_) {
      if (mounted) setState(() => failed = true);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    widget.session.removeListener(sessionChanged);
    timer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final w = Words.of(context);
    if (restriction != null) {
      return Scaffold(
        body: SafeArea(
          child: Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(w(restriction!)),
                Text(w('Use the approved distribution channel.')),
                TextButton(onPressed: checkPolicy, child: Text(w('Retry'))),
                TextButton(
                  onPressed: widget.session.logout,
                  child: Text(w('Sign out')),
                ),
              ],
            ),
          ),
        ),
      );
    }
    if (locked) {
      return Scaffold(
        body: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(Icons.lock_outline, size: 40),
                  Text(
                    w('AAROGEN is locked'),
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                  if (failed)
                    Text(
                      w(
                        'Could not unlock. Check your device security or sign out.',
                      ),
                    ),
                  if (minutes != null)
                    FilledButton(
                      onPressed: busy ? null : unlock,
                      child: Text(w('Unlock')),
                    )
                  else if (!failed)
                    const CircularProgressIndicator(),
                  if (minutes != null || failed)
                    TextButton(
                      onPressed: busy ? null : forget,
                      child: Text(w('Sign out and reset app lock')),
                    ),
                ],
              ),
            ),
          ),
        ),
      );
    }
    if (_checkingReturn) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    return Listener(
      behavior: HitTestBehavior.translucent,
      onPointerDown: (_) => resetTimer(),
      onPointerSignal: (_) => resetTimer(),
      child: widget.child,
    );
  }
}
