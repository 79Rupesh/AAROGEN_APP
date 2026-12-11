import 'dart:async';

import 'package:material_ui/material_ui.dart';

import '../../app/strings.dart';
import '../../app/theme.dart';
import '../../core/api_client.dart';

class LoadPanel<T> extends StatefulWidget {
  const LoadPanel({
    required this.title,
    required this.fetch,
    required this.show,
    super.key,
  });
  final String title;
  final Future<T> Function(Future<void> cancel) fetch;
  final Widget Function(BuildContext context, T value) show;

  @override
  State<LoadPanel<T>> createState() => _LoadPanelState<T>();
}

class _LoadPanelState<T> extends State<LoadPanel<T>> {
  final _cancel = Completer<void>();
  late Future<T> _value = widget.fetch(_cancel.future);

  @override
  void dispose() {
    _cancel.complete();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final words = Words.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(Brand.gap),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          spacing: 12,
          children: [
            Text(
              words(widget.title),
              style: Theme.of(context).textTheme.titleLarge,
            ),
            FutureBuilder<T>(
              future: _value,
              builder: (context, snapshot) {
                if (snapshot.connectionState != ConnectionState.done) {
                  return const LinearProgressIndicator();
                }
                if (snapshot.hasError) {
                  final error = snapshot.error;
                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Semantics(
                        liveRegion: true,
                        child: Text(
                          words.problem(
                            error is ApiFailure
                                ? error.problem
                                : ApiProblem.invalidResponse,
                          ),
                        ),
                      ),
                      TextButton(
                        onPressed: () => setState(
                          () => _value = widget.fetch(_cancel.future),
                        ),
                        child: Text(words('Try again')),
                      ),
                    ],
                  );
                }
                try {
                  return widget.show(context, snapshot.requireData);
                } on ApiFailure catch (error) {
                  return Text(words.problem(error.problem));
                }
              },
            ),
          ],
        ),
      ),
    );
  }
}
