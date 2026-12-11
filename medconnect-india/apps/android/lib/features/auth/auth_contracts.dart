import '../../core/api_client.dart';

enum Role {
  patient,
  doctor,
  labAdmin,
  branchAdmin,
  receptionist,
  technician,
  phlebotomist,
  pathologist;

  static Role? staff(String code) => switch (code) {
    'LAB_ADMIN' => labAdmin,
    'RECEPTIONIST' => receptionist,
    'TECHNICIAN' => technician,
    'PHLEBOTOMIST' => phlebotomist,
    'PATHOLOGIST' => pathologist,
    _ => null,
  };
}

typedef Workspace = ({Role role, String? labId, String? labName});

final class Profile {
  Profile.fromJson(JsonMap data)
    : name = field<String>(data, 'full_name'),
      email = field<String>(data, 'email'),
      phone = optionalField<String>(data, 'phone_number'),
      active = field<bool>(data, 'is_active'),
      verifiedDoctor = field<bool>(data, 'is_doctor_verified'),
      verifiedPhone = optionalField<bool>(data, 'is_phone_verified'),
      workspaces = List.unmodifiable([
        if (data['account_type'] == 'PATIENT' ||
            data['global_patient_id'] is String)
          (role: Role.patient, labId: null, labName: null),
        if (data['is_doctor'] == true)
          (role: Role.doctor, labId: null, labName: null),
        ...rows(data['memberships'], (member) => member)
            .where((m) => m['is_active'] == true)
            .map(
              (m) => (
                role: Role.staff(field<String>(m, 'role')),
                labId: field<String>(m, 'laboratory_id'),
                labName: field<String>(m, 'laboratory_name'),
              ),
            )
            .where((m) => m.role != null)
            .map((m) => (role: m.role!, labId: m.labId, labName: m.labName)),
      ]);

  final String name;
  final String email;
  final String? phone;
  final bool active;
  final bool verifiedDoctor;
  final bool? verifiedPhone;
  final List<Workspace> workspaces;
}

final class SessionTokens {
  SessionTokens.fromJson(JsonMap data)
    : access = field<String>(data, 'access_token'),
      refresh = field<String>(data, 'refresh_token'),
      lifetime = Duration(seconds: field<int>(data, 'expires_in_seconds')) {
    if (access.isEmpty || refresh.isEmpty || lifetime <= Duration.zero) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
  }

  final String access;
  final String refresh;
  final Duration lifetime;
}

final class AccountRegistration {
  const AccountRegistration(this.name, this.email, this.password);
  final String name, email, password;
  JsonMap toJson() => {
    'full_name': name,
    'email': email,
    'password': password,
    'account_type': 'PATIENT',
  };
}

final class HealthIdResult {
  HealthIdResult.fromJson(JsonMap data)
    : found = field<bool>(data, 'found'),
      challenge = optionalField<String>(data, 'challenge_type'),
      healthId = optionalField<String>(data, 'permanent_patient_id') {
    if (found && !RegExp(r'^[0-9]{14}$').hasMatch(healthId ?? '')) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
  }
  final bool found;
  final String? challenge, healthId;
}

enum OtpPurpose {
  registration('REGISTRATION'),
  recovery('ID_RECOVERY');

  const OtpPurpose(this.code);
  final String code;
}

final class OtpReceipt {
  OtpReceipt.fromJson(JsonMap data)
    : resendDelay = Duration(
        seconds: optionalField<int>(data, 'resend_after_seconds') ?? 0,
      ) {
    if (!field<bool>(data, 'success') ||
        resendDelay.isNegative ||
        resendDelay > const Duration(hours: 1)) {
      throw const ApiFailure(ApiProblem.invalidResponse);
    }
  }

  final Duration resendDelay;
}
