import 'package:material_ui/material_ui.dart';

import '../core/api_client.dart';
import '../features/auth/auth_contracts.dart';
import 'patient_strings.dart';
import 'doctor_strings.dart';
import 'lab_strings.dart';
import 'mobile_strings.dart';

class Words {
  const Words(this.locale);
  factory Words.of(BuildContext context) =>
      Words(Localizations.localeOf(context));
  final Locale locale;
  String call(String key) => locale.languageCode == 'hi'
      ? (_hindi[key] ??
            patientHindi[key] ??
            doctorHindi[key] ??
            labHindi[key] ??
            mobileHindi[key] ??
            key)
      : key;

  String problem(ApiProblem problem) => call(switch (problem) {
    ApiProblem.network => 'Check your connection and try again.',
    ApiProblem.timeout =>
      'The request timed out. Check the connection before trying again.',
    ApiProblem.invalidResponse =>
      'The service returned an unexpected response.',
    ApiProblem.unauthorized => 'Sign-in failed. Check your credentials.',
    ApiProblem.sessionExpired =>
      'Your session expired. Sign in again to continue.',
    ApiProblem.forbidden => 'Your account does not have access.',
    ApiProblem.notFound => 'The requested information is unavailable.',
    ApiProblem.conflict =>
      'The request conflicts with the current account or record.',
    ApiProblem.validation => 'Review the details and try again.',
    ApiProblem.throttled => 'Too many requests. Try again later.',
    ApiProblem.unavailable => 'The service is temporarily unavailable.',
    ApiProblem.cancelled => 'Request cancelled.',
    ApiProblem.storage => 'Secure session storage is unavailable.',
    ApiProblem.verificationInvalid =>
      'The verification code is invalid. Check the code or request a new one.',
    ApiProblem.verificationExpired =>
      'The verification code expired. Request a new one.',
    ApiProblem.verificationAttempts =>
      'The verification attempt limit was reached. Request a new code.',
    ApiProblem.verificationCooldown =>
      'Wait before requesting another verification code.',
    ApiProblem.deliveryUnconfirmed => 'SMS delivery could not be confirmed. Check your messages or try again later.',
  });

  String role(Role role) => call(switch (role) {
    Role.patient => 'Patient',
    Role.doctor => 'Doctor',
    Role.labAdmin => 'Lab Owner / Admin',
    Role.branchAdmin => 'Branch Admin',
    Role.receptionist => 'Receptionist',
    Role.technician => 'Technician',
    Role.phlebotomist => 'Phlebotomist',
    Role.pathologist => 'Pathologist',
  });

  static const _hindi = <String, String>{
    'Your health records and care in one place.':
        'आपके स्वास्थ्य रिकॉर्ड और देखभाल एक जगह।',
    'Sign in': 'साइन इन करें',
    'Create account': 'खाता बनाएं',
    'Continue': 'जारी रखें',
    'Privacy policy': 'गोपनीयता नीति',
    'Terms of use': 'उपयोग की शर्तें',
    'Language': 'भाषा',
    'Checking your session…': 'आपका सत्र जांच रहे हैं…',
    'Try again': 'फिर कोशिश करें',
    'App configuration is unavailable.': 'ऐप का कॉन्फ़िगरेशन उपलब्ध नहीं है।',
    'Email': 'ईमेल',
    'Password': 'पासवर्ड',
    'Full name': 'पूरा नाम',
    'Back': 'वापस',
    'Forgot password?': 'पासवर्ड भूल गए?',
    'Recover Health ID': 'स्वास्थ्य आईडी वापस पाएं',
    'Reset password': 'पासवर्ड रीसेट करें',
    'Send reset code': 'रीसेट कोड भेजें',
    'Confirm reset': 'रीसेट की पुष्टि करें',
    'Reset code': 'रीसेट कोड',
    'New password': 'नया पासवर्ड',
    'Phone number': 'फ़ोन नंबर',
    'Send verification code': 'सत्यापन कोड भेजें',
    'Verification code': 'सत्यापन कोड',
    'Legal name': 'कानूनी नाम',
    'Birth year (if needed)': 'जन्म वर्ष (यदि आवश्यक हो)',
    'Enter a valid email address.': 'मान्य ईमेल पता दर्ज करें।',
    'Enter your password.': 'अपना पासवर्ड दर्ज करें।',
    'Use at least 8 characters.': 'कम से कम 8 अक्षर इस्तेमाल करें।',
    'Enter your full name.': 'अपना पूरा नाम दर्ज करें।',
    'Enter a valid phone number.': 'मान्य फ़ोन नंबर दर्ज करें।',
    'Enter the six-digit code.': 'छह अंकों का कोड दर्ज करें।',
    'Enter your reset code.': 'अपना रीसेट कोड दर्ज करें।',
    'Enter a valid birth year.': 'मान्य जन्म वर्ष दर्ज करें।',
    'Verify your mobile number': 'अपना मोबाइल नंबर सत्यापित करें',
    'Verify and create account': 'सत्यापित करें और खाता बनाएं',
    'Resend code': 'कोड फिर भेजें',
    'Change number': 'नंबर बदलें',
    'I already have a verification code': 'मेरे पास पहले से सत्यापन कोड है',
    'Show password': 'पासवर्ड दिखाएं',
    'Hide password': 'पासवर्ड छिपाएं',
    'Request another reset code': 'एक और रीसेट कोड मांगें',
    'Check your SMS for the code to verify your mobile number.':
        'मोबाइल नंबर सत्यापित करने के लिए अपने SMS में कोड देखें।',
    'Mobile number verified and account created. Sign in to continue.': 'मोबाइल नंबर सत्यापित हो गया और खाता बन गया। जारी रखने के लिए साइन इन करें।',
    'If the account is eligible, check your email for a reset code.':
        'अगर खाता पात्र है, तो रीसेट कोड के लिए अपना ईमेल देखें।',
    'The reset code is invalid or expired. Request a new one.':
        'रीसेट कोड अमान्य है या उसकी समय सीमा समाप्त हो गई है। नया कोड मांगें।',
    'Password reset confirmed. Sign in with your new password.':
        'पासवर्ड रीसेट हुआ। नए पासवर्ड से साइन इन करें।',
    'If the number is eligible, check your SMS for a verification code.':
        'अगर नंबर पात्र है, तो सत्यापन कोड के लिए अपना SMS देखें।',
    'Identity could not be confirmed. Contact an authorized laboratory for help.': 'पहचान की पुष्टि नहीं हो सकी। सहायता के लिए अधिकृत प्रयोगशाला से संपर्क करें।',
    'Request a new code and enter your legal name and birth year.':
        'नया कोड मांगें और अपना कानूनी नाम तथा जन्म वर्ष दर्ज करें।',
    'Select a workspace': 'कार्यस्थान चुनें',
    'Switch workspace': 'कार्यस्थान बदलें',
    'Sign out': 'साइन आउट करें',
    'No authorized workspace is available.':
        'कोई अधिकृत कार्यस्थान उपलब्ध नहीं है।',
    'Signed out on this device. Server sign-out could not be confirmed.':
        'इस डिवाइस से साइन आउट हुआ। सर्वर पर पुष्टि नहीं हो सकी।',
    'Patient': 'मरीज़',
    'Doctor': 'डॉक्टर',
    'Lab Owner / Admin': 'लैब मालिक / व्यवस्थापक',
    'Branch Admin': 'शाखा व्यवस्थापक',
    'Receptionist': 'स्वागत कर्मचारी',
    'Technician': 'तकनीशियन',
    'Phlebotomist': 'नमूना संग्रहकर्ता',
    'Pathologist': 'पैथोलॉजिस्ट',
    'Clinical tools will be available in a later Android milestone.':
        'नैदानिक उपकरण बाद के Android संस्करण में उपलब्ध होंगे।',
    'Professional verification required': 'पेशेवर सत्यापन आवश्यक है',
    'Professional verification confirmed': 'पेशेवर सत्यापन की पुष्टि हुई',
    'Home': 'होम',
    'Medical records': 'स्वास्थ्य रिकॉर्ड',
    'Book tests': 'जांच बुक करें',
    'Profile': 'प्रोफ़ाइल',
    'Welcome': 'स्वागत है',
    'Digital Health Card': 'डिजिटल स्वास्थ्य कार्ड',
    'Permanent Health ID': 'स्थायी स्वास्थ्य आईडी',
    'Recent reports': 'हाल की रिपोर्ट',
    'Medical history': 'चिकित्सा इतिहास',
    'Consent requests and grants': 'सहमति अनुरोध और अनुमतियां',
    'Account security': 'खाते की सुरक्षा',
    'Mobile number verified': 'मोबाइल नंबर सत्यापित है',
    'Mobile number verification pending': 'मोबाइल नंबर का सत्यापन बाकी है',
    'Sample tracking entries': 'नमूना ट्रैकिंग प्रविष्टियां',
    'No records available.': 'कोई रिकॉर्ड उपलब्ध नहीं है।',
    'Report decryption and PDF viewing are planned for a later milestone.':
        'रिपोर्ट डिक्रिप्शन और PDF देखने की सुविधा बाद में आएगी।',
    'Appointment booking and rescheduling are planned for a later milestone.':
        'अपॉइंटमेंट बुकिंग और समय बदलने की सुविधा बाद में आएगी।',
    'Check your connection and try again.': 'कनेक्शन जांचें और फिर कोशिश करें।',
    'The request timed out. Check the connection before trying again.':
        'समय सीमा समाप्त हुई। फिर कोशिश करने से पहले कनेक्शन जांचें।',
    'The service returned an unexpected response.':
        'सेवा से अनपेक्षित जवाब मिला।',
    'Sign-in failed. Check your credentials.':
        'साइन इन विफल रहा। अपना ईमेल और पासवर्ड जांचें।',
    'Your session expired. Sign in again to continue.':
        'आपका सत्र समाप्त हो गया। जारी रखने के लिए फिर साइन इन करें।',
    'The requested information is unavailable.':
        'मांगी गई जानकारी उपलब्ध नहीं है।',
    'The verification code is invalid. Check the code or request a new one.':
        'सत्यापन कोड अमान्य है। कोड जांचें या नया कोड मांगें।',
    'The verification code expired. Request a new one.':
        'सत्यापन कोड की समय सीमा समाप्त हो गई है। नया कोड मांगें।',
    'The verification attempt limit was reached. Request a new code.':
        'सत्यापन के प्रयासों की सीमा पूरी हो गई है। नया कोड मांगें।',
    'Wait before requesting another verification code.':
        'दूसरा सत्यापन कोड मांगने से पहले प्रतीक्षा करें।',
    'SMS delivery could not be confirmed. Check your messages or try again later.': 'SMS पहुंचने की पुष्टि नहीं हुई। अपने संदेश देखें या बाद में फिर कोशिश करें।',
    'Your account does not have access.': 'आपके खाते को अनुमति नहीं है।',
    'The request conflicts with the current account or record.':
        'अनुरोध वर्तमान खाते या रिकॉर्ड से मेल नहीं खाता।',
    'Review the details and try again.': 'विवरण जांचें और फिर कोशिश करें।',
    'Too many requests. Try again later.':
        'बहुत अधिक अनुरोध। बाद में फिर कोशिश करें।',
    'The service is temporarily unavailable.':
        'सेवा अस्थायी रूप से अनुपलब्ध है।',
    'Request cancelled.': 'अनुरोध रद्द हुआ।',
    'Secure session storage is unavailable.':
        'सुरक्षित सत्र भंडारण उपलब्ध नहीं है।',
    'Could not open this link.': 'लिंक नहीं खुल सका।',
  };
}
