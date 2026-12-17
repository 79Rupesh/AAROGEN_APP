import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';

class PrivatePdf extends StatefulWidget {
  const PrivatePdf(this.document, {super.key});
  final Uint8List document;

  @override
  State<PrivatePdf> createState() => _PrivatePdfState();
}

class _PrivatePdfState extends State<PrivatePdf> with WidgetsBindingObserver {
  int _generation = 0;
  bool _closed = false;

  void _wipe(Uint8List document) {
    _generation++;
    _closed = true;
    _clearImage();
    document.fillRange(0, document.length, 0);
    _pages = 0;
    _pending = false;
  }

  @override
  void didUpdateWidget(PrivatePdf oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (!identical(oldWidget.document, widget.document)) {
      _wipe(oldWidget.document);
      _closed = false;
      _show(0);
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (!_closed &&
        (state == AppLifecycleState.hidden ||
            state == AppLifecycleState.paused ||
            state == AppLifecycleState.detached)) {
      setState(() => _wipe(widget.document));
    }
  }

  static const _channel = MethodChannel('aarogen/private_pdf');
  MemoryImage? _image;
  int _index = 0;
  int _pages = 0;
  bool _pending = false;
  bool _error = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _show(0);
  }

  void _clearImage() {
    if (_image case final image?) {
      PaintingBinding.instance.imageCache.evict(image, includeLive: true);
      image.bytes.fillRange(0, image.bytes.length, 0);
    }
    _image = null;
  }

  Future<void> _show(int index) async {
    if (_pending || _closed) return;
    final generation = _generation;
    setState(() {
      _pending = true;
      _error = false;
    });
    try {
      final result = await _channel.invokeMapMethod<String, Object?>(
        'renderPage',
        {'document': widget.document, 'index': index},
      );
      final channelImage = result?['image'] as Uint8List?;
      final count = result?['count'] as int?;
      if (channelImage == null || count == null || count < 1) {
        throw const FormatException();
      }
      if (!mounted || generation != _generation) return;
      // Flutter may expose channel message bytes as a read-only view.
      final image = Uint8List.fromList(channelImage);
      setState(() {
        _clearImage();
        _index = index;
        _pages = count;
        _image = MemoryImage(image);
      });
    } catch (_) {
      if (mounted && generation == _generation) {
        setState(() {
          _clearImage();
          _error = true;
        });
      }
    } finally {
      if (mounted && generation == _generation) {
        setState(() => _pending = false);
      }
    }
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _wipe(widget.document);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    if (_closed) return Text(words('Reopen the report to verify access.'));
    // The patient timeline scrolls vertically and supplies no height bound.
    // In the full-screen viewer reserve the actual height of the controls.
    return LayoutBuilder(
      builder: (context, bounds) => SizedBox(
        height: bounds.hasBoundedHeight ? bounds.maxHeight : 530,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          spacing: 12,
          children: [
            if (_pending) const LinearProgressIndicator(),
            if (_error) Text(words('The verified PDF could not be rendered.')),
            if (_image case final image?)
              Expanded(
                child: InteractiveViewer(
                  maxScale: 5,
                  child: Image(
                    image: image,
                    fit: BoxFit.contain,
                    semanticLabel: words('Verified PDF page'),
                  ),
                ),
              ),
            if (_pages > 0)
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  IconButton(
                    tooltip: words('Previous'),
                    onPressed: _pending || _index == 0
                        ? null
                        : () => _show(_index - 1),
                    icon: const Icon(Icons.chevron_left),
                  ),
                  Text('${_index + 1} / $_pages'),
                  IconButton(
                    tooltip: words('Next'),
                    onPressed: _pending || _index + 1 >= _pages
                        ? null
                        : () => _show(_index + 1),
                    icon: const Icon(Icons.chevron_right),
                  ),
                ],
              ),
          ],
        ),
      ),
    );
  }
}
