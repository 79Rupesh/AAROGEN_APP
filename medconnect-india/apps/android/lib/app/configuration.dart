import 'package:flutter/foundation.dart';

enum AppEnvironment {
  emulator,
  local,
  sandbox,
  staging,
  production;

  bool get isDevelopment => switch (this) {
    emulator || local || sandbox => true,
    staging || production => false,
  };
}

final class AppConfig {
  const AppConfig._(
    this.environment,
    this.apiBase,
    this.legalOrigin,
    this.bookingBase,
    this.phrBase,
  );

  factory AppConfig.fromBuild() {
    const environment = String.fromEnvironment('AAROGEN_ENV');
    // There is no independently approved production origin for this build.
    if (environment == 'production') {
      throw StateError('Production distribution is blocked.');
    }
    return AppConfig.parse(
      environment: environment,
      api: const String.fromEnvironment('AAROGEN_API_BASE_URL'),
      legal: const String.fromEnvironment('AAROGEN_LEGAL_ORIGIN'),
      booking: const String.fromEnvironment('AAROGEN_BOOKING_BASE_URL'),
      phr: const String.fromEnvironment('AAROGEN_PHR_BASE_URL'),
      debug: kDebugMode,
    );
  }

  factory AppConfig.parse({
    required String environment,
    required String api,
    String legal = '',
    String booking = '',
    String phr = '',
    required bool debug,
  }) {
    final mode = AppEnvironment.values.byName(environment);
    final development = mode.isDevelopment;
    if (development && !debug) {
      throw const FormatException('Development requires a debug build.');
    }
    final base = _origin(api, allowLocalHttp: development);
    if (!development && !debug) {
      final host = base.host.toLowerCase().replaceFirst(RegExp(r'\.$'), '');
      if (_localHosts.contains(host) ||
          host.endsWith('.localhost') ||
          host.contains(':') ||
          !host.contains('.') ||
          RegExp(r'^[0-9.]+$').hasMatch(host)) {
        throw const FormatException('A named remote HTTPS origin is required.');
      }
    }
    final bookingBase = booking.isEmpty
        ? null
        : _origin(booking, allowLocalHttp: development && debug);
    final phrBase = phr.isEmpty
        ? null
        : _origin(phr, allowLocalHttp: development && debug);
    for (final sandbox in [bookingBase, phrBase]) {
      if (sandbox != null &&
          (!development ||
              sandbox.host != base.host ||
              sandbox.scheme != base.scheme ||
              (!_localHosts.contains(base.host) &&
                  mode != AppEnvironment.sandbox))) {
        throw const FormatException(
          'Configure the sandbox service at the same trusted host and scheme.',
        );
      }
    }
    return AppConfig._(
      mode,
      base,
      legal.isEmpty ? null : _origin(legal),
      bookingBase,
      phrBase,
    );
  }

  static const _localHosts = {'10.0.2.2', '127.0.0.1', 'localhost'};

  static Uri _origin(String input, {bool allowLocalHttp = false}) {
    final uri = Uri.tryParse(input);
    if (uri == null ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment ||
        (uri.path.isNotEmpty && uri.path != '/')) {
      throw const FormatException('Configure a valid origin.');
    }
    final localHttp =
        allowLocalHttp &&
        uri.scheme == 'http' &&
        _localHosts.contains(uri.host);
    if (uri.scheme != 'https' && !localHttp) {
      throw const FormatException('HTTPS required.');
    }
    return uri;
  }

  final AppEnvironment environment;
  final Uri apiBase;
  final Uri? legalOrigin;
  final Uri? bookingBase;
  final Uri? phrBase;

  Uri endpoint(
    String path, {
    Map<String, String>? query,
    bool booking = false,
    bool phr = false,
  }) {
    if (!path.startsWith('/') ||
        path.startsWith('//') ||
        path.split('/').any((segment) => segment == '..') ||
        path.contains(RegExp(r'[?#\\]'))) {
      throw const FormatException('Invalid API path.');
    }
    if (booking && phr) throw const FormatException('Choose one API service.');
    final origin = phr
        ? phrBase
        : booking
        ? bookingBase
        : apiBase;
    if (origin == null) throw const FormatException('Sandbox is unavailable.');
    return origin.replace(
      path: phr ? path : '/api/v1$path',
      queryParameters: query,
    );
  }
}
