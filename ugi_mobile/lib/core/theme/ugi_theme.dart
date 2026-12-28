import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// PENTHER Sci-Fi HUD Design Tokens & Theme System
class UgiTheme {
  // Core Sci-Fi HUD Palette
  static const Color background = Color(0xFF05070A); // Near-black void
  static const Color surface = Color(0xFF0A0F16);    // Dark HUD panel fill
  static const Color surfaceLight = Color(0xFF101824);
  static const Color surfaceBorder = Color(0xFF1B2B3C);

  // HUD Accents
  static const Color cyan = Color(0xFF5EEBFF);       // Ice Cyan Primary
  static final ValueNotifier<Color> accentNotifier = ValueNotifier<Color>(cyan);
  static const List<Map<String, dynamic>> accentPresets = [
    {'name': 'CYBER CYAN', 'color': Color(0xFF5EEBFF)},
    {'name': 'ROYAL GOLD', 'color': Color(0xFFFFB020)},
    {'name': 'CRIMSON RED', 'color': Color(0xFFFF2E4D)},
    {'name': 'EMERALD', 'color': Color(0xFF2EE6A6)},
  ];
  static const Color cyanGlow = Color(0x445EEBFF);
  static const Color rose = Color(0xFFFF2E4D);       // Alert / Action Red
  static const Color redGlow = Color(0x44FF2E4D);
  static const Color amber = Color(0xFFFFB020);
  static const Color amberGlow = Color(0x33FFB020);
  static const Color emerald = Color(0xFF2EE6A6);
  static const Color purple = Color(0xFF8B6BFF);

  // HUD Typography Colors
  static const Color textPrimary = Color(0xFFEAF6FF);
  static const Color textSecondary = Color(0xFFB4CCE0);
  static const Color textMuted = Color(0xFF6B7C8F);

  // Gradients
  static const LinearGradient cyanGradient = LinearGradient(
    colors: [Color(0xFF5EEBFF), Color(0xFF1D9BF0)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const LinearGradient goldGradient = LinearGradient(
    colors: [Color(0xFFFFB020), Color(0xFFFF2E4D)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const LinearGradient cardGradient = LinearGradient(
    colors: [Color(0xFF0D141E), Color(0xFF070B10)],
    begin: Alignment.topLeft,
    end: Alignment.bottomRight,
  );

  static const RadialGradient orbGradient = RadialGradient(
    colors: [
      Color(0xFF5EEBFF),
      Color(0xFF1C64F2),
      Color(0x00000000),
    ],
    stops: [0.0, 0.55, 1.0],
  );

  // Typography Helpers
  static TextStyle headingStyle({
    double size = 16,
    FontWeight weight = FontWeight.w700,
    Color color = textPrimary,
    double letterSpacing = 1.4,
  }) {
    return GoogleFonts.orbitron(
      fontSize: size,
      fontWeight: weight,
      color: color,
      letterSpacing: letterSpacing,
    );
  }

  static TextStyle monoStyle({
    double size = 12,
    FontWeight weight = FontWeight.w500,
    Color color = textPrimary,
    double letterSpacing = 0.4,
  }) {
    return GoogleFonts.jetBrainsMono(
      fontSize: size,
      fontWeight: weight,
      color: color,
      letterSpacing: letterSpacing,
    );
  }

  static ThemeData get darkTheme {
    final baseText = GoogleFonts.rajdhaniTextTheme(ThemeData.dark().textTheme).apply(
      bodyColor: textPrimary,
      displayColor: textPrimary,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      scaffoldBackgroundColor: background,
      primaryColor: cyan,
      splashFactory: NoSplash.splashFactory,
      highlightColor: cyan.withValues(alpha: 0.08),
      colorScheme: const ColorScheme.dark(
        primary: cyan,
        secondary: rose,
        tertiary: emerald,
        surface: surface,
        error: rose,
        onPrimary: background,
        onSurface: textPrimary,
      ),
      textTheme: baseText,
      appBarTheme: AppBarTheme(
        backgroundColor: background.withValues(alpha: 0.94),
        elevation: 0,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: GoogleFonts.orbitron(
          fontSize: 15,
          fontWeight: FontWeight.w700,
          letterSpacing: 1.5,
          color: textPrimary,
        ),
        iconTheme: const IconThemeData(color: cyan),
      ),
      cardTheme: CardThemeData(
        color: surface,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(4),
          side: BorderSide(color: cyan.withValues(alpha: 0.25), width: 1.0),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          backgroundColor: cyan.withValues(alpha: 0.16),
          foregroundColor: cyan,
          elevation: 0,
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(4),
            side: BorderSide(color: cyan.withValues(alpha: 0.7), width: 1.0),
          ),
          textStyle: GoogleFonts.orbitron(
            fontSize: 12,
            fontWeight: FontWeight.w700,
            letterSpacing: 1.1,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: cyan,
          side: BorderSide(color: cyan.withValues(alpha: 0.6), width: 1.0),
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(4),
          ),
          textStyle: GoogleFonts.orbitron(
            fontSize: 11.5,
            fontWeight: FontWeight.w600,
            letterSpacing: 1.0,
          ),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: surface,
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(4),
          borderSide: BorderSide(color: cyan.withValues(alpha: 0.3)),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(4),
          borderSide: BorderSide(color: cyan.withValues(alpha: 0.28), width: 1.0),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(4),
          borderSide: const BorderSide(color: cyan, width: 1.4),
        ),
        labelStyle: GoogleFonts.jetBrainsMono(color: textSecondary, fontSize: 12),
        hintStyle: GoogleFonts.jetBrainsMono(color: textMuted, fontSize: 12),
        prefixIconColor: cyan,
        suffixIconColor: textSecondary,
      ),
      dividerTheme: DividerThemeData(
        color: cyan.withValues(alpha: 0.18),
        thickness: 0.8,
      ),
    );
  }
}
