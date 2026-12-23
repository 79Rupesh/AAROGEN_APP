import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';
import 'package:qr_flutter/qr_flutter.dart';
import 'package:url_launcher/url_launcher.dart';

import '../../app/strings.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';
import '../../core/widgets.dart';
import '../auth/session_controller.dart';
import '../auth/auth_contracts.dart';
import '../mobile/notice_center.dart';
import 'booking_repository.dart';
import 'booking_screen.dart';
import 'clinical_records.dart';
import 'documents_screen.dart';
import 'finance_screen.dart';
import 'medical_records.dart';
import 'patient_consent.dart';
import 'patient_profile.dart';
import 'patient_repository.dart';
import 'patient_vault.dart';
import 'patient_widgets.dart';

class PatientDashboard extends StatefulWidget {
  const PatientDashboard(this.session, {this.changeLanguage, super.key});
  final SessionController session;
  final ValueChanged<Locale>? changeLanguage;

  @override
  State<PatientDashboard> createState() => _PatientDashboardState();
}

class _PatientDashboardState extends State<PatientDashboard>
    with WidgetsBindingObserver {
  static const _tabs = [
    ('Home', Icons.home_outlined),
    ('Book tests', Icons.calendar_month_outlined),
    ('Medical records', Icons.folder_open_outlined),
    ('Profile', Icons.person_outline),
  ];
  late final patient = PatientRepository(widget.session);
  late final finance = FinanceRepository(widget.session.service.api, '', session: widget.session);
  late final booking = BookingRepository(patient);
  late final vault = PatientVault(patient);
  int _tab = 0, _revision = 0, _bookingMode = 0;
  String? _section;
  String? _orderId;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.hidden ||
        state == AppLifecycleState.paused ||
        state == AppLifecycleState.detached) {
      vault.lock();
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    vault.dispose();
    super.dispose();
  }

  void _navigate(
    int value, {
    String? section,
    int bookingMode = 0,
    String? orderId,
  }) => setState(() {
    _tab = value;
    _section = section;
    _orderId = orderId;
    _bookingMode = bookingMode;
    _revision++;
  });

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    final profile = widget.session.profile!;
    return Scaffold(
      appBar: AppBar(
        leading: _section != null
            ? IconButton(
                tooltip: words('Back'),
                onPressed: () => _navigate(_tab),
                icon: const Icon(Icons.arrow_back),
              )
            : Padding(
                padding: const EdgeInsets.all(12),
                child: Image.asset(
                  Brand.logo,
                  cacheWidth: 128,
                  excludeFromSemantics: true,
                ),
              ),
        title: Text(_section == null ? 'AAROGEN' : words(_section!)),
        actions: [
          if (patient.hasBooking)
            InboxButton(widget.session, Role.patient, (target) {
              switch (target.route) {
                case 'reports':
                  _navigate(
                    2,
                    section: 'Reports for this order',
                    orderId: target.order,
                  );
                case 'bookings':
                  _navigate(1, bookingMode: 1);
                case 'consents':
                  _navigate(3, section: 'Consent Management');
                case 'appointments':
                case 'prescriptions':
                  _navigate(2, section: 'Doctor records');
              }
            }),
          if (profile.workspaces.length > 1)
            IconButton(
              tooltip: words('Switch workspace'),
              onPressed: widget.session.chooseWorkspace,
              icon: const Icon(Icons.swap_horiz),
            ),
          IconButton(
            tooltip: words('Sign out'),
            onPressed: widget.session.logout,
            icon: const Icon(Icons.logout),
          ),
        ],
      ),
      body: PageContent(
        key: ValueKey((_tab, _section, _revision)),
        children: switch ((_tab, _section)) {
          (_, 'Digital Health Card') => [_card(context, full: true)],
          (_, 'Consent Management') => [PatientConsent(patient)],
          (_, 'Help Center') => [_help(context)],
          (_, 'Personal information') => [PatientProfilePanel(patient)],
          (_, 'Account security') => [_security(context)],
          (_, 'Historical documents') => [DocumentsScreen(patient)],
          (_, 'Billing & Receipts') => [
            SizedBox(
              height: MediaQuery.sizeOf(context).height * 0.65,
              child: PatientFinanceView(
                key: ValueKey(widget.session.interactionEpoch),
                repository: finance,
              ),
            ),
          ],
          (_, 'Doctor records') => [ClinicalRecords(patient)],
          (0, _) => _home(context),
          (1, _) => [
            BookingScreen(
              booking,
              initialMode: _bookingMode,
              openOrderReports: (order) => _navigate(
                2,
                section: 'Reports for this order',
                orderId: order,
              ),
            ),
            _samples(context),
            OutlinedButton(
              onPressed: () => _navigate(1, section: 'Billing & Receipts'),
              child: Text(words('Billing & Receipts')),
            ),
          ],
          (2, _) => [
            OutlinedButton(
              onPressed: () => _navigate(2, section: 'Doctor records'),
              child: Text(words('Doctor records')),
            ),
            if (widget.session.service.api.config.phrBase != null)
              OutlinedButton(
                onPressed: () => _navigate(2, section: 'Historical documents'),
                child: Text(words('Historical documents')),
              ),
            MedicalRecords(patient, vault, orderId: _orderId),
          ],
          _ => _profile(context),
        },
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: _navigate,
        destinations: [
          for (final (label, icon) in _tabs)
            NavigationDestination(icon: Icon(icon), label: words(label)),
        ],
      ),
    );
  }

  Widget _card(BuildContext context, {bool full = false}) {
    final words = Words.of(context);
    final profile = widget.session.profile!;
    return LoadPanel<PatientCard>(
      title: 'Digital Health Card',
      fetch: patient.card,
      show: (context, card) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        spacing: 10,
        children: [
          Text(card.name ?? profile.name),
          Text(words('Permanent Health ID')),
          SelectableText(
            card.healthId,
            style: Theme.of(context).textTheme.headlineSmall,
          ),
          Text(words(card.status)),
          Text(
            words(
              profile.verifiedPhone == true
                  ? 'Mobile number verified'
                  : 'Mobile number verification pending',
            ),
          ),
          if (full) ...[
            if (card.issued case final issued?)
              Text('${words('Issued')} ${displayTime(context, issued)}'),
            if (card.qrText case final payload?)
              Center(
                child: Semantics(
                  label: words('Patient Health ID QR code'),
                  image: true,
                  child: QrImageView(
                    data: payload,
                    size: 210,
                    backgroundColor: Colors.white,
                  ),
                ),
              )
            else
              Text(words('Health card QR is unavailable.')),
            OutlinedButton.icon(
              icon: const Icon(Icons.copy),
              label: Text(words('Copy Health ID')),
              onPressed: () async {
                String message;
                try {
                  await const MethodChannel('aarogen/health_card')
                      .invokeMethod<void>('copy', {'id': card.healthId});
                  message = 'Health ID copied';
                } catch (_) {
                  message = 'Could not copy Health ID.';
                }
                if (context.mounted) {
                  ScaffoldMessenger.of(context)
                      .showSnackBar(SnackBar(content: Text(words(message))));
                }
              },
            ),
          ] else
            OutlinedButton(
              onPressed: () => _navigate(0, section: 'Digital Health Card'),
              child: Text(words('View health card')),
            ),
        ],
      ),
    );
  }

  List<Widget> _home(BuildContext context) {
    final words = Words.of(context);
    return [
      Row(
        children: [
          Expanded(
            child: Text(
              '${words('Welcome')}, ${widget.session.profile!.name}',
              style: Theme.of(context).textTheme.headlineSmall,
            ),
          ),
          IconButton(
            tooltip: words('Profile'),
            onPressed: () => _navigate(3),
            icon: const Icon(Icons.person_outline),
          ),
          IconButton(
            tooltip: words('Refresh'),
            onPressed: () => setState(() => _revision++),
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      _card(context),
      Wrap(
        spacing: 8,
        runSpacing: 8,
        children: [
          if (patient.hasBooking)
            OutlinedButton(
              onPressed: () => _navigate(1),
              child: Text(words('Find laboratories')),
            ),
          OutlinedButton(
            onPressed: () => _navigate(2),
            child: Text(words('Medical records')),
          ),
          OutlinedButton(
            onPressed: () => _navigate(3, section: 'Consent Management'),
            child: Text(words('Consent Management')),
          ),
        ],
      ),
      if (patient.hasBooking)
        LoadPanel<List<JsonMap>>(
          title: 'Upcoming bookings',
          fetch: booking.bookings,
          show: (context, data) => _items(
            words,
            data
                .where(
                  (row) =>
                      row['status'] == 'CONFIRMED' &&
                      (DateTime.tryParse('${row['starts']}')
                              ?.isAfter(DateTime.now()) ??
                          false),
                )
                .take(3),
            (row) => ListTile(
              title: Text(field<String>(row, 'reference')),
              subtitle: Text(displayTime(context, row['starts'])),
              onTap: () => _navigate(1, bookingMode: 1),
            ),
          ),
        ),
      LoadPanel<List<Summary>>(
        title: 'Recent reports',
        fetch: patient.reports,
        show: (context, data) => data.isEmpty
            ? Text(words('No records available.'))
            : Column(
                children: [
                  for (final item in data.take(3))
                    ListTile(
                      title: Text(item.title),
                      subtitle: Text(item.detail ?? ''),
                      onTap: () => _navigate(2),
                    ),
                ],
              ),
      ),
      _samples(context, compact: true),
      LoadPanel<List<JsonMap>>(
        title: 'Recent prescriptions',
        fetch: patient.history,
        show: (context, data) => _items(
          words,
          data
              .where((row) => object(row['details'])['kind'] == 'Prescription')
              .take(3),
          (row) => ListTile(
            title: Text(field<String>(row, 'doctor')),
            subtitle: Text(displayTime(context, row['created_at'])),
            onTap: () => _navigate(2),
          ),
        ),
      ),
      LoadPanel<List<JsonMap>>(
        title: 'Pending consent',
        fetch: patient.consents,
        show: (context, data) => _items(
          words,
          data.where((row) => row['status'] == 'PENDING').take(3),
          (row) => ListTile(
            title: Text(
              (row['requesting_doctor_name'] ??
                      row['requesting_lab_name'] ??
                      words('Consent request'))
                  .toString(),
            ),
            subtitle: Text(displayTime(context, row['expires_at'])),
            onTap: () => _navigate(3, section: 'Consent Management'),
          ),
        ),
      ),
    ];
  }

  Widget _items(
    Words words,
    Iterable<JsonMap> data,
    Widget Function(JsonMap) tile,
  ) => data.isEmpty
      ? Text(words('No records available.'))
      : Column(children: data.map(tile).toList());

  Widget _samples(BuildContext context, {bool compact = false}) {
    final words = Words.of(context);
    return LoadPanel<List<JsonMap>>(
      title: 'Sample tracking entries',
      fetch: patient.orders,
      show: (context, data) => _items(
        words,
        compact ? data.take(3) : data,
        (row) => ListTile(
          title: Text('${row['order_number']} · ${row['laboratory_name']}'),
          subtitle: Text(
            '${row['specimen_type']} · ${words('${row['sample_status']}')} · ${words('${row['order_status']}')}',
          ),
        ),
      ),
    );
  }

  List<Widget> _profile(BuildContext context) {
    final words = Words.of(context);
    return [
      Text(
        widget.session.profile!.name,
        style: Theme.of(context).textTheme.headlineSmall,
      ),
      for (final (label, icon) in [
        ('Personal information', Icons.person_outline),
        ('Digital Health Card', Icons.badge_outlined),
        ('Consent Management', Icons.verified_user_outlined),
        ('Account security', Icons.lock_outline),
        ('Help Center', Icons.help_outline),
      ])
        ListTile(
          title: Text(words(label)),
          leading: Icon(icon),
          trailing: const Icon(Icons.chevron_right),
          onTap: () => _navigate(3, section: label),
        ),
      if (widget.changeLanguage != null)
        DropdownButtonFormField<String>(
          initialValue: words.locale.languageCode,
          decoration: InputDecoration(labelText: words('Language')),
          items: const [
            DropdownMenuItem(value: 'en', child: Text('English')),
            DropdownMenuItem(value: 'hi', child: Text('हिन्दी')),
          ],
          onChanged: (language) {
            if (language != null) widget.changeLanguage!(Locale(language));
          },
        ),
      OutlinedButton(
        onPressed: widget.session.logout,
        child: Text(words('Sign out')),
      ),
    ];
  }

  Widget _security(BuildContext context) {
    final words = Words.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 12,
      children: [
        Text(widget.session.profile!.email),
        Text(
          words(
            widget.session.profile!.verifiedPhone == true
                ? 'Mobile number verified'
                : 'Mobile number verification pending',
          ),
        ),
        PatientVaultPanel(vault),
        Text(
          words(
            'Account and Health ID recovery are available from the sign-in screen.',
          ),
        ),
        OutlinedButton(
          onPressed: widget.session.logout,
          child: Text(words('Sign out')),
        ),
      ],
    );
  }

  Widget _help(BuildContext context) {
    final words = Words.of(context);
    final legal = widget.session.service.api.config.legalOrigin;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 12,
      children: [
        for (final (title, instructions) in [
          (
            'Digital Health Card',
            'Use your Health ID to identify your account at a participating laboratory.',
          ),
          (
            'Account recovery',
            'Account and Health ID recovery are available from the sign-in screen.',
          ),
          (
            'My bookings',
            'Review confirmed appointments in My bookings. Contact the laboratory for booking assistance.',
          ),
          (
            'Medical records',
            'Use your encrypted backup and vault passphrase to open protected laboratory reports.',
          ),
          (
            'Document verification',
            'The application displays the verification status recorded by the service.',
          ),
          (
            'Consent Management',
            'Review who requested access and revoke active grants you no longer want to share.',
          ),
          (
            'Privacy',
            'Sign out on shared devices. Keep your encrypted backup and passphrase secure.',
          ),
          ('Troubleshooting', 'Check your connection and try again.'),
        ])
          ExpansionTile(
            title: Text(words(title)),
            children: [ListTile(title: Text(words(instructions)))],
          ),
        if (legal != null)
          for (final (label, path) in [
            ('Privacy policy', '/privacy'),
            ('Terms and conditions', '/terms'),
          ])
            OutlinedButton(
              onPressed: () async {
                final opened = await launchUrl(
                  legal.replace(path: path),
                  mode: LaunchMode.externalApplication,
                );
                if (!opened && context.mounted) {
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(
                      content: Text(
                        words('The requested information is unavailable.'),
                      ),
                    ),
                  );
                }
              },
              child: Text(words(label)),
            ),
      ],
    );
  }
}
