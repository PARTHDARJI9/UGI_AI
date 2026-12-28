import 'package:flutter/material.dart';
import '../../core/theme/ugi_theme.dart';
import 'hud_widgets.dart';

/// Sci-Fi HUD Panel wrapper preserving GlassCard's API across all screens.
class GlassCard extends StatelessWidget {
  final Widget child;
  final EdgeInsetsGeometry padding;
  final EdgeInsetsGeometry margin;
  final double borderRadius;
  final Color? borderColor;
  final Color? backgroundColor;
  final VoidCallback? onTap;
  final bool hasGlow;

  const GlassCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(14),
    this.margin = EdgeInsets.zero,
    this.borderRadius = 4,
    this.borderColor,
    this.backgroundColor,
    this.onTap,
    this.hasGlow = false,
  });

  @override
  Widget build(BuildContext context) {
    return HudPanel(
      padding: padding,
      margin: margin,
      borderColor: borderColor ?? UgiTheme.cyan,
      backgroundColor: backgroundColor,
      hasGlow: hasGlow,
      onTap: onTap,
      child: child,
    );
  }
}
