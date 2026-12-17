part of 'notice_center.dart';

class MobileSettings extends StatefulWidget {
  const MobileSettings(this.api, {super.key});
  final MobileRepository api;
  @override
  State<MobileSettings> createState() => _SettingsState();
}

class _SettingsState extends State<MobileSettings> {
  JsonMap? prefs;
  String permission = 'Unknown', version = '', update = '';
  bool saving = false, available = false, biometric = false;
  ApiProblem? error;
  static const options = {
    'push': 'Push notifications',
    'sms': 'SMS',
    'email': 'Email',
    'booking': 'Bookings',
    'appointments': 'Appointments',
    'reminders': 'Reminders',
    'operations': 'Operations',
  };
  @override
  void initState() {
    super.initState();
    unawaited(sync());
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) unawaited(device());
    });
  }

  Future<void> sync({String? key, Object? value}) async {
    if (saving) return;
    setState(() {
      saving = true;
      error = null;
    });
    try {
      final p = key == null
          ? await widget.api.preferences()
          : await widget.api.save({...prefs!, key: value});
      for (final key in options.keys) {
        field<bool>(p, key);
      }
      if (!['en', 'hi'].contains(p['language'])) {
        throw const ApiFailure(ApiProblem.invalidResponse);
      }
      if (mounted && widget.api.valid) prefs = p;
    } on ApiFailure catch (e) {
      error = e.problem;
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  Future<void> device() async {
    try {
      final local = context.findAncestorStateOfType<AppGuardState>();
      final hindi = Localizations.localeOf(context).languageCode == 'hi';
      available = await local?.widget.protection.available() ?? false;
      permission =
          await mobileChannel.invokeMethod<String>('permission', {
            'hi': hindi,
          }) ??
          'Unknown';
      biometric = await mobileChannel.invokeMethod<bool>('biometric') ?? false;
      final data = object(
        await mobileChannel.invokeMapMethod<String, Object?>('build'),
      );
      final build = field<int>(data, 'build');
      version = '${field<String>(data, 'version')} +$build';
      if (mounted) setState(() {});
      final policy = await widget.api.policy();
      update = field<bool>(policy, 'maintenance')
          ? 'Under maintenance'
          : build < field<int>(policy, 'minimum')
          ? 'Update required'
          : build < field<int>(policy, 'latest')
          ? 'Update available'
          : 'Up to date';
    } on Exception {
      update = 'Update check unavailable';
    }
    if (mounted) setState(() {});
  }

  Future<void> ask() async {
    if (saving) return;
    setState(() => saving = true);
    try {
      if (permission == 'settings') {
        await mobileChannel.invokeMethod<void>('settings');
      } else {
        permission =
            await mobileChannel.invokeMethod<String>('request', {
              'hi': Localizations.localeOf(context).languageCode == 'hi',
            }) ??
            'Unknown';
      }
    } on Exception {
      permission = 'Unknown';
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  Future<void> configure(AppGuardState lock, int value) async {
    if (saving) return;
    setState(() => saving = true);
    try {
      await lock.configure(value);
    } on Exception {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text(Words.of(context)('App lock unchanged'))),
        );
      }
    } finally {
      if (mounted) setState(() => saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final w = Words.of(context);
    final lock = context.findAncestorStateOfType<AppGuardState>();
    Widget heading(String key) => Padding(
      padding: const EdgeInsets.symmetric(vertical: 12),
      child: Text(w(key), style: Theme.of(context).textTheme.titleMedium),
    );
    return Scaffold(
      appBar: AppBar(title: Text(w('Preferences and help'))),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            heading('Notification preferences'),
            Text(
              w(
                'External delivery is disabled. Safety updates stay in your inbox.',
              ),
            ),
            if (saving) const LinearProgressIndicator(),
            if (error != null) ...[
              Text(w.problem(error!)),
              TextButton(
                onPressed: saving ? null : () => sync(),
                child: Text(w('Retry')),
              ),
            ],
            if (prefs != null) ...[
              for (final e in options.entries)
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(w(e.value)),
                  value: prefs![e.key] as bool,
                  onChanged: saving ? null : (v) => sync(key: e.key, value: v),
                ),
              Text(w('Delivery language')),
              Wrap(
                spacing: 8,
                children: [
                  for (final e in const {
                    'en': 'English',
                    'hi': 'हिन्दी',
                  }.entries)
                    ChoiceChip(
                      label: Text(e.value),
                      selected: prefs!['language'] == e.key,
                      onSelected: saving
                          ? null
                          : (_) => sync(key: 'language', value: e.key),
                    ),
                ],
              ),
            ],
            heading('Device notifications'),
            Text(
              w(
                'Allow general alerts on this device. The inbox works without permission.',
              ),
            ),
            Text(
              w(switch (permission) {
                'granted' => 'Allowed',
                'denied' => 'Permission denied',
                'settings' => 'Disabled in settings',
                _ => 'Unavailable',
              }),
            ),
            if (permission == 'denied' || permission == 'settings')
              OutlinedButton(
                onPressed: saving ? null : ask,
                child: Text(
                  w(
                    permission == 'settings'
                        ? 'Open settings'
                        : 'Request permission',
                  ),
                ),
              ),
            heading('App lock'),
            if (available)
              Text(
                w(
                  biometric
                      ? 'Strong biometrics available'
                      : 'Device credential only',
                ),
              ),
            Text(
              w(
                'Use device biometrics or screen lock on return and after inactivity. This setting applies to this device.',
              ),
            ),
            if (available && lock != null)
              Wrap(
                spacing: 8,
                children: [
                  for (final n in [0, 1, 5, 15])
                    ChoiceChip(
                      label: Text(n == 0 ? w('Off') : '$n ${w("min")}'),
                      selected: lock.minutes == n,
                      onSelected: saving ? null : (_) => configure(lock, n),
                    ),
                ],
              )
            else
              Text(w('Set up a secure device screen lock first.')),
            heading('App version'),
            Text(version),
            if (update.isNotEmpty) Text(w(update)),
            if (update == 'Update available' || update == 'Update required')
              Text(w('Use the approved distribution channel.')),
            TextButton(onPressed: device, child: Text(w('Check for updates'))),
            heading('Help and support'),
            for (final e in const {
              'Account security': 'Never share passwords, codes or private keys. Sign out on shared devices.',
              'Health ID': 'Find your Health ID on your digital card. Use account recovery if you cannot sign in.',
              'Encrypted reports': 'Open the latest authorized report online. Check your vault access if decryption fails.',
              'Bookings': 'Check your booking history before retrying. Contact your laboratory for scheduling help.',
              'Report an app issue': 'Tell your service desk the app version and steps. Omit personal information, screenshots and logs.',
            }.entries)
              ExpansionTile(
                title: Text(w(e.key)),
                children: [
                  Padding(
                    padding: const EdgeInsets.all(12),
                    child: Text(w(e.value)),
                  ),
                ],
              ),
            Text(
              w(
                'For medical advice contact a clinician. For emergencies use local emergency services.',
              ),
            ),
          ],
        ),
      ),
    );
  }
}
