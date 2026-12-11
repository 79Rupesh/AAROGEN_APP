import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../../core/api_client.dart';
import 'auth_contracts.dart';

abstract interface class SessionStore {
  Future<String?> read();
  Future<void> write(String value);
  Future<void> clear();
}

final class SecureSessionStore implements SessionStore {
  SecureSessionStore(
    String origin, {
    this._storage = const FlutterSecureStorage(),
  }) : _key = 'aarogen.refresh.$origin';
  final FlutterSecureStorage _storage;
  final String _key;

  @override
  Future<String?> read() => _storage.read(key: _key);
  @override
  Future<void> write(String value) => _storage.write(key: _key, value: value);
  @override
  Future<void> clear() => _storage.delete(key: _key);
}

final class AuthService {
  const AuthService(this.api);
  final ApiClient api;

  Future<SessionTokens> login(String email, String password) async =>
      SessionTokens.fromJson(
        object(
          await api.request(
            'POST',
            '/auth/login',
            json: {'email': email, 'password': password},
          ),
        ),
      );
  Future<SessionTokens> refresh(String token) async => SessionTokens.fromJson(
    object(
      await api.request(
        'POST',
        '/auth/refresh',
        json: {'refresh_token': token},
      ),
    ),
  );
  Future<Profile> me(String token) async => Profile.fromJson(
    object(await api.request('GET', '/auth/me', accessToken: token)),
  );
  Future<void> logout(String token) async {
    await api.request('POST', '/auth/logout', accessToken: token);
  }

  Future<void> register(AccountRegistration form) async {
    Profile.fromJson(
      object(await api.request('POST', '/auth/register', json: form.toJson())),
    );
  }

  Future<void> requestReset(String email) async {
    field<String>(
      object(
        await api.request(
          'POST',
          '/auth/password-reset/request',
          json: {'email': email},
        ),
      ),
      'message',
    );
  }

  Future<void> confirmReset(String token, String password) async {
    field<String>(
      object(
        await api.request(
          'POST',
          '/auth/password-reset/confirm',
          json: {'token': token, 'new_password': password},
        ),
      ),
      'message',
    );
  }

  Future<OtpReceipt> requestOtp(String phone, OtpPurpose purpose) async {
    return OtpReceipt.fromJson(
      object(
        await api.request(
          'POST',
          '/patients/otp/request',
          json: {'phone_number': phone, 'purpose': purpose.code},
        ),
      ),
    );
  }

  Future<void> enrollPatient(
    AccountRegistration account,
    String phone,
    String code,
    int? birthYear,
  ) async {
    final card = object(
      await api.request(
        'POST',
        '/patients/register',
        json: {
          'full_name': account.name,
          'email': account.email,
          'password': account.password,
          'phone_number': phone,
          'otp_code': code,
          'birth_year': ?birthYear,
        },
      ),
    );
    if (!RegExp(r'^[0-9]{14}$')
        .hasMatch(field<String>(card, 'permanent_patient_id'))) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
  }

  Future<HealthIdResult> recoverHealthId(
    String phone,
    String code,
    String name,
    int? birthYear,
  ) async => HealthIdResult.fromJson(
    object(
      await api.request(
        'POST',
        '/patients/recover',
        json: {
          'phone_number': phone,
          'otp_code': code,
          if (name.isNotEmpty) 'legal_name_challenge': name,
          'birth_year_challenge': ?birthYear,
        },
      ),
    ),
  );
}
