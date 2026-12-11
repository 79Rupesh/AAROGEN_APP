import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../core/api_client.dart';
import 'auth_contracts.dart';
import 'auth_service.dart';

enum SessionState { checking, signedOut, selecting, ready, unavailable }

final class SessionController extends ChangeNotifier {
  SessionController(this.service, this.store);

  final AuthService service;
  final SessionStore store;
  SessionState state = SessionState.checking;
  ApiProblem? problem;
  Profile? profile;
  Workspace? workspace;
  bool localOnlySignOut = false;
  SessionTokens? _tokens;
  Future<void>? _refreshing;
  Future<void> _operations = Future<void>.value();
  Completer<void> _scope = Completer<void>();
  int _epoch = 0;
  int _interactionEpoch = 0;
  bool _disposed = false;
  bool _requiresStorageCleanup = false;
  bool _loginPending = false;

  /// Keeps a native picker bound to this login across foreground revalidation.
  int get interactionEpoch => _interactionEpoch;

  Future<void> _serialize(Future<void> Function() fn) {
    final result = _operations.then((_) => fn());
    _operations = result.then((_) {}, onError: (Object _, StackTrace _) {});
    return result;
  }

  void _newScope() {
    _epoch++;
    _scope.complete();
    _scope = Completer<void>();
  }

  void _update(SessionState next, [ApiProblem? issue]) {
    state = next;
    problem = issue;
    if (!_disposed) notifyListeners();
  }

  void _install(Profile current, {Workspace? preferred}) {
    if (!current.active) throw const ApiFailure(ApiProblem.forbidden);
    profile = current;
    final allowed = current.workspaces;
    workspace = allowed.contains(preferred)
        ? preferred
        : (allowed.length == 1 ? allowed.single : null);
    _update(workspace != null ? SessionState.ready : SessionState.selecting);
  }

  Future<void> _clearStored() async {
    _requiresStorageCleanup = true;
    try {
      await store.clear();
      _requiresStorageCleanup = false;
    } catch (_) {
      throw const ApiFailure(ApiProblem.storage);
    }
  }

  Future<void> _save(SessionTokens tokens) async {
    try {
      await store.write(tokens.refresh);
    } catch (_) {
      await _clearStored();
      throw const ApiFailure(ApiProblem.storage);
    }
    _tokens = tokens;
  }

  void _invalidate() {
    _interactionEpoch++;
    _newScope();
    _tokens = null;
    workspace = null;
    profile = null;
  }

  Future<void> _abandon(ApiProblem issue, {bool retryable = false}) async {
    _invalidate();
    if (retryable &&
        const {
          ApiProblem.network,
          ApiProblem.timeout,
          ApiProblem.unavailable,
        }.contains(issue)) {
      _update(SessionState.unavailable, issue);
      return;
    }
    try {
      await _clearStored();
      _update(
        SessionState.signedOut,
        retryable && issue == ApiProblem.unauthorized
            ? ApiProblem.sessionExpired
            : issue,
      );
    } on ApiFailure catch (error) {
      _update(SessionState.unavailable, error.problem);
    }
  }

  Future<void> restore() => _serialize(() async {
    if (_disposed ||
        state == SessionState.ready ||
        state == SessionState.selecting) {
      return;
    }
    _update(SessionState.checking);
    if (_requiresStorageCleanup) {
      try {
        await _clearStored();
        _update(SessionState.signedOut);
      } on ApiFailure catch (error) {
        _update(SessionState.unavailable, error.problem);
      }
      return;
    }
    String? refresh;
    try {
      refresh = await store.read();
    } catch (_) {
      _update(SessionState.unavailable, ApiProblem.storage);
      return;
    }
    if (refresh == null) {
      _update(SessionState.signedOut);
      return;
    }
    try {
      await _save(await service.refresh(refresh));
      _install(await service.me(_tokens!.access));
    } on ApiFailure catch (error) {
      await _abandon(error.problem, retryable: true);
    }
  });

  Future<void> login(String email, String password) async {
    if (_loginPending || state != SessionState.signedOut || _disposed) return;
    _loginPending = true;
    try {
      await _serialize(() async {
        if (state != SessionState.signedOut || _disposed) return;
        _newScope();
        localOnlySignOut = false;
        _update(SessionState.checking);
        try {
          final tokens = await service.login(email, password);
          final current = await service.me(tokens.access);
          if (!current.active) throw const ApiFailure(ApiProblem.forbidden);
          await _save(tokens);
          _install(current);
        } on ApiFailure catch (error) {
          await _abandon(error.problem);
        }
      });
    } finally {
      _loginPending = false;
    }
  }

  void acknowledgeExpiry() {
    if (state == SessionState.signedOut &&
        problem == ApiProblem.sessionExpired) {
      _update(SessionState.signedOut);
    }
  }

  bool select(Workspace next) {
    if ((state != SessionState.ready && state != SessionState.selecting) ||
        profile?.workspaces.contains(next) != true) {
      return false;
    }
    _newScope();
    workspace = next;
    _update(SessionState.ready);
    return true;
  }

  void chooseWorkspace() {
    if (state != SessionState.ready || profile!.workspaces.length < 2) return;
    _newScope();
    workspace = null;
    _update(SessionState.selecting);
  }

  Future<void> revalidate() => _serialize(() async {
    if (_tokens == null ||
        (state != SessionState.ready && state != SessionState.selecting)) {
      return;
    }
    final previous = workspace;
    _newScope();
    profile = null;
    workspace = null;
    _update(SessionState.checking);
    try {
      try {
        _install(await service.me(_tokens!.access), preferred: previous);
      } on ApiFailure catch (error) {
        if (error.problem != ApiProblem.unauthorized) rethrow;
        await _save(await service.refresh(_tokens!.refresh));
        _install(await service.me(_tokens!.access), preferred: previous);
      }
    } on ApiFailure catch (error) {
      await _abandon(error.problem, retryable: true);
    }
  });

  Future<void> logout() => _serialize(() async {
    final tokens = _tokens;
    _invalidate();
    localOnlySignOut = false;
    _update(SessionState.checking);
    if (tokens == null) {
      try {
        localOnlySignOut = await store.read() != null;
      } catch (_) {
        localOnlySignOut = true;
      }
    }
    ApiProblem? storageProblem;
    try {
      await _clearStored();
    } on ApiFailure catch (error) {
      storageProblem = error.problem;
    }
    if (tokens != null) {
      try {
        try {
          await service.logout(tokens.access);
        } on ApiFailure catch (error) {
          if (error.problem != ApiProblem.unauthorized) rethrow;
          final renewed = await service.refresh(tokens.refresh);
          await service.logout(renewed.access);
        }
      } on ApiFailure {
        localOnlySignOut = true;
      }
    }
    _update(
      storageProblem == null
          ? SessionState.signedOut
          : SessionState.unavailable,
      storageProblem,
    );
  });

  Future<Object?> get(
    String path, {
    Future<void>? cancel,
    Map<String, String>? query,
    bool booking = false,
  }) => request('GET', path, cancel: cancel, query: query, booking: booking);

  Future<Object?> request(
    String method,
    String path, {
    Future<void>? cancel,
    JsonMap? json,
    Map<String, String>? query,
    bool booking = false,
    bool readOnly = false,
    bool phr = false,
    String? idempotencyKey,
    String? documentGrant,
  }) async {
    final start = _epoch;
    final tokens = _tokens;
    if (tokens == null || state != SessionState.ready) {
      throw const ApiFailure(ApiProblem.unauthorized);
    }
    final abort = cancel == null
        ? _scope.future
        : Future.any<void>([_scope.future, cancel]);
    Future<Object?> send(String token) => service.api.request(
      method,
      path,
      accessToken: token,
      cancel: abort,
      query: query,
      booking: booking,
      phr: phr,
      idempotencyKey: idempotencyKey,
      documentGrant: documentGrant,
      json: json,
    );
    Object? result;
    try {
      result = await send(tokens.access);
    } on ApiFailure catch (error) {
      if (error.problem != ApiProblem.unauthorized || start != _epoch) {
        rethrow;
      }
      if (identical(tokens, _tokens)) {
        final pending = _refreshing ??= _serialize(() async {
          if (start != _epoch || !identical(tokens, _tokens)) return;
          try {
            await _save(await service.refresh(tokens.refresh));
            final current = await service.me(_tokens!.access);
            if (!current.active || !current.workspaces.contains(workspace)) {
              throw const ApiFailure(ApiProblem.forbidden);
            }
            profile = current;
          } on ApiFailure catch (error) {
            await _abandon(error.problem, retryable: true);
            rethrow;
          }
        }).whenComplete(() => _refreshing = null);
        await pending;
      }
      if (start != _epoch || _tokens == null) {
        throw const ApiFailure(ApiProblem.cancelled);
      }
      // A mutation is only retried on explicit user action.
      if ((method != 'GET' && !readOnly) || documentGrant != null) rethrow;
      try {
        result = await send(_tokens!.access);
      } on ApiFailure catch (second) {
        if (!booking && !phr && second.problem == ApiProblem.unauthorized) {
          await _serialize(() async {
            if (start == _epoch) {
              await _abandon(ApiProblem.unauthorized, retryable: true);
            }
          });
        }
        rethrow;
      }
    }
    if (start != _epoch) {
      if (result is PrivateDocument) {
        result.bytes.fillRange(0, result.bytes.length, 0);
      }
      throw const ApiFailure(ApiProblem.cancelled);
    }
    return result;
  }

  @override
  void dispose() {
    _disposed = true;
    _invalidate();
    super.dispose();
  }
}
