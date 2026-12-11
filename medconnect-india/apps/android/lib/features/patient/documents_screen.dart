import 'dart:async';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';
import '../../core/api_client.dart';
import 'document_repository.dart';
import 'medical_records.dart';
import 'patient_repository.dart';
import 'patient_widgets.dart';
import 'private_pdf.dart';

const _picker = MethodChannel('aarogen/document_picker');

class DocumentsScreen extends StatefulWidget {
  const DocumentsScreen(this.repository, {super.key});
  final PatientRepository repository;

  @override
  State<DocumentsScreen> createState() => _DocumentsScreenState();
}

class _DocumentsScreenState extends State<DocumentsScreen>
    with WidgetsBindingObserver {
  final _cancel = Completer<void>();
  final _title = TextEditingController();
  PrivateDocument? _view;
  MemoryImage? _image;
  PreparedDocument? _upload;
  String? _notice;
  ApiProblem? _error;
  bool _busy = false;
  int _revision = 0, _offset = 0, _scope = 0;

  DocumentRepository get documents => DocumentRepository(widget.repository);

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
      _scope++;
      setState(() {
        _clearView();
        _upload = null;
      });
    }
  }

  void _clearView() {
    if (_image case final image?) {
      PaintingBinding.instance.imageCache.evict(image, includeLive: true);
    }
    _image = null;
    if (_view case final view?) view.bytes.fillRange(0, view.bytes.length, 0);
    _view = null;
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _cancel.complete();
    _title.dispose();
    _clearView();
    _upload = null;
    super.dispose();
  }

  Future<List<JsonMap>> _documents(Future<void> cancel) =>
      documents.list(cancel, offset: _offset);

  Future<void> _run(Future<void> Function(int scope) action) async {
    if (_busy) return;
    final scope = _scope;
    setState(() {
      _busy = true;
      _error = null;
      _notice = null;
    });
    try {
      await action(scope);
    } on ApiFailure catch (error) {
      if (mounted && scope == _scope) setState(() => _error = error.problem);
    } catch (_) {
      if (mounted && scope == _scope) {
        setState(() => _error = ApiProblem.invalidResponse);
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _select() => _run((scope) async {
    final id = await documents.owner(_cancel.future);
    if (!mounted || scope != _scope) return;
    await _picker.invokeMethod<void>('select', {
      'owner': documents.selectionOwner(id),
    });
  });

  Future<void> _submit() => _run((scope) async {
    final id = await documents.owner(_cancel.future);
    if (!mounted || scope != _scope) return;
    if (_upload == null) {
      final title = _title.text.trim();
      if (title.length < 2) throw const ApiFailure(ApiProblem.validation);
      final selection = await _picker.invokeMapMethod<String, Object?>('take', {
        'owner': documents.selectionOwner(id),
      });
      final selectedBytes = selection?['bytes'] as Uint8List?;
      if (selectedBytes == null) {
        if (mounted) {
          setState(
            () => _notice = 'Select a PDF, JPEG or PNG before uploading.',
          );
        }
        return;
      }
      final bytes = Uint8List.fromList(selectedBytes);
      try {
        if (!mounted || scope != _scope) return;
        final prepared = await PreparedDocument.fromBytes(
          id,
          title,
          field<String>(selection!, 'mime'),
          bytes,
        );
        if (!mounted || scope != _scope) return;
        _upload = prepared;
      } finally {
        bytes.fillRange(0, bytes.length, 0);
      }
    }
    try {
      final receipt = await documents.upload(_upload!, _cancel.future);
      if (!mounted || scope != _scope) return;
      setState(() {
        _notice = receipt['scan_status'] == 'CLEAN'
            ? 'Document uploaded. Clinical verification is pending.'
            : 'Document received. Viewing requires a clean scan.';
        _upload = null;
        _title.clear();
        _offset = 0;
        _revision++;
      });
    } on ApiFailure catch (error) {
      if ({
        ApiProblem.validation,
        ApiProblem.notFound,
        ApiProblem.forbidden,
      }.contains(error.problem)) {
        _upload = null;
      }
      rethrow;
    }
  });

  Future<void> _open(JsonMap row) => _run((scope) async {
    final document = await documents.download(row, _cancel.future);
    if (!mounted || scope != _scope) {
      document.bytes.fillRange(0, document.bytes.length, 0);
      return;
    }
    setState(() {
      _clearView();
      _view = document;
      if (document.contentType != 'application/pdf') {
        _image = MemoryImage(document.bytes);
      }
    });
  });

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    if (_view case final view?) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: 12,
        children: [
          OutlinedButton(
            onPressed: () => setState(_clearView),
            child: Text(words('Close document')),
          ),
          if (view.contentType == 'application/pdf')
            PrivatePdf(view.bytes)
          else if (_image case final image?)
            SizedBox(
              height: 470,
              child: InteractiveViewer(
                child: Image(
                  image: image,
                  semanticLabel: words('Medical document'),
                  fit: BoxFit.contain,
                ),
              ),
            ),
        ],
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 12,
      children: [
        if (_busy) const LinearProgressIndicator(),
        Text(words('Medical document sandbox')),
        if (_notice case final notice?) Text(words(notice)),
        if (_error case final error?) Text(words.problem(error)),
        Text(
          words(
            'Select a PDF, JPEG or PNG up to 10 MB. After selecting, return here and upload it.',
          ),
        ),
        OutlinedButton(
          onPressed: _busy || _upload != null ? null : _select,
          child: Text(words('Select a file')),
        ),
        TextField(
          controller: _title,
          maxLength: 255,
          enabled: !_busy && _upload == null,
          decoration: InputDecoration(labelText: words('Document title')),
        ),
        FilledButton(
          onPressed: _busy ? null : _submit,
          child: Text(
            words(
              _upload == null ? 'Upload selected file' : 'Retry same upload',
            ),
          ),
        ),
        LoadPanel<List<JsonMap>>(
          key: ValueKey((_revision, _offset)),
          title: 'Historical documents',
          fetch: _documents,
          show: (context, data) => Column(
            children: [
              if (data.isEmpty) Text(words('No records available.')),
              for (final row in data)
                ExpansionTile(
                  title: Text(field<String>(row, 'title')),
                  subtitle: Text(
                    '${words(field<String>(row, 'verification_status'))} · ${displayTime(context, row['record_date'])}',
                  ),
                  children: [
                    ListTile(
                      title: Text(words(field<String>(row, 'provenance'))),
                      subtitle: Text(
                        '${words(field<String>(row, 'scan_status'))} · ${row['content_type']}',
                      ),
                    ),
                    if (row['scan_status'] == 'CLEAN')
                      OutlinedButton(
                        onPressed: _busy ? null : () => _open(row),
                        child: Text(words('Open document')),
                      ),
                  ],
                ),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  TextButton(
                    onPressed: _offset == 0
                        ? null
                        : () => setState(() => _offset -= 25),
                    child: Text(words('Previous')),
                  ),
                  TextButton(
                    onPressed: data.length != 25
                        ? null
                        : () => setState(() => _offset += 25),
                    child: Text(words('Next')),
                  ),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }
}
