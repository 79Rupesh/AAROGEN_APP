import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';

class PrivatePdf extends StatefulWidget {
  const PrivatePdf(this.document, {super.key});
  final Uint8List document;

  @override
  State<PrivatePdf> createState() => _PrivatePdfState();
}

class _PrivatePdfState extends State<PrivatePdf> {
  static const _channel = MethodChannel('aarogen/private_pdf');
  MemoryImage? _image;
  int _index = 0;
  int _pages = 0;
  bool _pending = false;
  bool _error = false;

  @override
  void initState() {
    super.initState();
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
    if (_pending) return;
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
      if (!mounted) return;
      // Flutter may expose channel message bytes as a read-only view.
      final image = Uint8List.fromList(channelImage);
      setState(() {
        _clearImage();
        _index = index;
        _pages = count;
        _image = MemoryImage(image);
      });
    } catch (_) {
      if (mounted) {
        setState(() {
          _clearImage();
          _error = true;
        });
      }
    } finally {
      if (mounted) setState(() => _pending = false);
    }
  }

  @override
  void dispose() {
    _clearImage();
    widget.document.fillRange(0, widget.document.length, 0);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 12,
      children: [
        if (_pending) const LinearProgressIndicator(),
        if (_error) Text(words('The verified PDF could not be rendered.')),
        if (_image case final image?)
          SizedBox(
            height: 470,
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
    );
  }
}
