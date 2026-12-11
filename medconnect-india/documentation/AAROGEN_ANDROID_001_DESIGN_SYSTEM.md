# AAROGEN ANDROID-001 design system

`apps/android/lib/app/theme.dart` centralizes the supplied AAROGEN palette for Material 3. Core colors include blue `#0756B8`, cyan `#12B8DC`, green `#45B936` and deep navy `#102B4E`. Light surfaces use `#F5F9FC`, `#FFFFFF` and `#EEF5F9` with dark foreground and borders. Dark mode derives a dark color scheme and retains brand accents. The theme sets text roles, form fields, navigation, buttons, cards, focus, radius and layout tokens.

The native launcher uses proportional approved artwork at 48, 72, 96, 144 and 192 px and an adaptive resource for API 26+. Android 12+ uses system splash styles. Earlier supported versions use a branded launch background. Flutter startup shows session and configuration progress as it happens.

`lib/core/widgets.dart` constrains wide layouts, scrolls short screens, and provides reusable loading, empty and error treatments. Touch targets, keyboard focus, readable field validation and text scaling use Flutter semantics and Material components. `lib/app/strings.dart` centralizes English and Hindi screen copy. Hindi clinical and legal wording requires review before release. Patient/backend content retains its source values.

