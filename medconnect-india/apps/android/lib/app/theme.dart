import 'package:material_ui/material_ui.dart';

abstract final class Brand {
  static const blue = Color(0xFF0756B8);
  static const cyan = Color(0xFF12B8DC);
  static const green = Color(0xFF45B936);
  static const navy = Color(0xFF102B4E);
  static const background = Color(0xFFF5F9FC);
  static const surface = Color(0xFFFFFFFF);
  static const mutedSurface = Color(0xFFEEF5F9);
  static const ink = Color(0xFF172B36);
  static const muted = Color(0xFF647782);
  static const border = Color(0xFFD9E4E9);
  static const gap = 16.0;
  static const radius = 20.0;
  static const maxWidth = 620.0;
  static const logo = 'assets/branding/aarogen-logo.png';

  static ThemeData theme(Brightness brightness) {
    final light = brightness == Brightness.light;
    final colors = ColorScheme.fromSeed(
      seedColor: blue,
      brightness: brightness,
    );
    final scheme = light
        ? colors.copyWith(
            primary: blue,
            secondary: navy,
            surface: surface,
            surfaceContainerLow: mutedSurface,
            onSurface: ink,
            outlineVariant: border,
            onSurfaceVariant: muted,
          )
        : colors;
    final rounded = RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(radius),
    );
    return ThemeData(
      colorScheme: scheme,
      brightness: brightness,
      useMaterial3: true,
      scaffoldBackgroundColor: light ? background : colors.surface,
      cardTheme: CardThemeData(
        elevation: 0,
        shape: rounded.copyWith(side: BorderSide(color: scheme.outlineVariant)),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: scheme.surface,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(14)),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(48, 52),
          shape: rounded,
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size(48, 52),
          shape: rounded,
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        indicatorColor: light
            ? const Color(0xFFD6EBFF)
            : scheme.secondaryContainer,
      ),
    );
  }
}
