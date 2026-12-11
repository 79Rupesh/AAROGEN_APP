import 'package:material_ui/material_ui.dart';

import '../app/theme.dart';

class PageContent extends StatelessWidget {
  const PageContent({required this.children, this.center = false, super.key});
  final List<Widget> children;
  final bool center;

  @override
  Widget build(BuildContext context) => SafeArea(
    child: LayoutBuilder(
      builder: (context, size) {
        final padding = size.maxWidth >= 600 ? 32.0 : 20.0;
        return SingleChildScrollView(
          padding: EdgeInsets.all(padding),
          child: Center(
            child: ConstrainedBox(
              constraints: BoxConstraints(
                maxWidth: Brand.maxWidth,
                minHeight: center && size.maxHeight > padding * 2
                    ? size.maxHeight - padding * 2
                    : 0,
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                mainAxisAlignment: center
                    ? MainAxisAlignment.center
                    : MainAxisAlignment.start,
                spacing: Brand.gap,
                children: children,
              ),
            ),
          ),
        );
      },
    ),
  );
}

class MessagePanel extends StatelessWidget {
  const MessagePanel(this.message, {this.icon = Icons.info_outline, super.key});
  final String message;
  final IconData icon;

  @override
  Widget build(BuildContext context) => Card(
    child: Padding(
      padding: const EdgeInsets.all(Brand.gap),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, size: 21),
          const SizedBox(width: 12),
          Expanded(child: Semantics(liveRegion: true, child: Text(message))),
        ],
      ),
    ),
  );
}
