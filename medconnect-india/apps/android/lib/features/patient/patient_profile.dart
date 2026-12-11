import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';
import '../../core/api_client.dart';
import 'patient_repository.dart';
import 'patient_widgets.dart';

class PatientProfilePanel extends StatelessWidget {
  const PatientProfilePanel(this.repository, {super.key});
  final PatientRepository repository;

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    final profile = repository.session.profile!;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 12,
      children: [
        Text(profile.name),
        Text(profile.email),
        if (profile.phone case final phone?) Text(phone),
        Text(
          words(
            profile.verifiedPhone == true
                ? 'Mobile number verified'
                : 'Mobile number verification pending',
          ),
        ),
        LoadPanel<PatientCard>(
          title: 'Permanent Health ID',
          fetch: repository.card,
          show: (context, card) => SelectableText(card.healthId),
        ),
        LoadPanel<JsonMap>(
          title: 'Personal information',
          fetch: repository.profile,
          show: (context, data) => _ProfileForm(repository, data),
        ),
      ],
    );
  }
}

class _ProfileForm extends StatefulWidget {
  const _ProfileForm(this.repository, this.data);
  final PatientRepository repository;
  final JsonMap data;

  @override
  State<_ProfileForm> createState() => _ProfileFormState();
}

class _ProfileFormState extends State<_ProfileForm> {
  final _cancel = Completer<void>();
  final _form = GlobalKey<FormState>();
  late final _address = TextEditingController(
    text: optionalField<String>(widget.data, 'address'),
  );
  late final _emergency = TextEditingController(
    text: optionalField<String>(widget.data, 'emergency_contact'),
  );
  late String? _dob = optionalField<String>(widget.data, 'dob');
  late String? _gender = optionalField<String>(widget.data, 'gender');
  bool _saving = false, _saved = false;
  ApiProblem? _error;

  @override
  void dispose() {
    _cancel.complete();
    _address.dispose();
    _emergency.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (_saving || !_form.currentState!.validate()) return;
    setState(() {
      _saving = true;
      _saved = false;
      _error = null;
    });
    try {
      await widget.repository.saveProfile({
        'address': _address.text.trim(),
        'emergency_contact': _emergency.text.trim(),
        'dob': _dob,
        'gender': _gender,
      }, _cancel.future);
      if (mounted) setState(() => _saved = true);
    } on ApiFailure catch (error) {
      if (mounted) setState(() => _error = error.problem);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    return Form(
      key: _form,
      onChanged: () {
        if (_saved) setState(() => _saved = false);
      },
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: 12,
        children: [
          OutlinedButton(
            onPressed: _saving
                ? null
                : () async {
                    final date = await showDatePicker(
                      context: context,
                      initialDate: _dob == null
                          ? DateTime(2000)
                          : DateTime.parse(_dob!),
                      firstDate: DateTime(1900),
                      lastDate: DateTime.now(),
                    );
                    if (date != null && mounted) {
                      setState(() {
                        _dob = date.toIso8601String().split('T').first;
                        _saved = false;
                      });
                    }
                  },
            child: Text('${words('Date of birth')} ${_dob ?? ''}'),
          ),
          DropdownButtonFormField<String>(
            initialValue: _gender,
            decoration: InputDecoration(labelText: words('Gender')),
            items: [
              for (final gender in ['FEMALE', 'MALE', 'OTHER'])
                DropdownMenuItem(value: gender, child: Text(words(gender))),
            ],
            onChanged: _saving
                ? null
                : (gender) => setState(() => _gender = gender),
          ),
          TextFormField(
            controller: _address,
            enabled: !_saving,
            maxLength: 500,
            maxLines: 3,
            decoration: InputDecoration(labelText: words('Address')),
          ),
          TextFormField(
            controller: _emergency,
            enabled: !_saving,
            maxLength: 16,
            keyboardType: TextInputType.phone,
            decoration: InputDecoration(labelText: words('Emergency contact')),
            validator: (value) =>
                RegExp(r'^(?:\+?[0-9]{10,15})?$').hasMatch((value ?? '').trim())
                ? null
                : words('Enter a valid contact number.'),
          ),
          FilledButton(
            onPressed: _saving ? null : _save,
            child: Text(words('Save profile')),
          ),
          if (_saving) const LinearProgressIndicator(),
          if (_saved) Text(words('Profile saved')),
          if (_error case final error?) Text(words.problem(error)),
        ],
      ),
    );
  }
}
