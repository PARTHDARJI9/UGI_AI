import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import '../../core/theme/ugi_theme.dart';

/// Near-black #05070A sci-fi HUD background with faint '+' grid marks and thin curved lines.
class HudBackground extends StatelessWidget {
  final Widget child;
  const HudBackground({super.key, required this.child});

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        const Positioned.fill(
          child: RepaintBoundary(
            child: CustomPaint(
              painter: _HudGridPainter(),
            ),
          ),
        ),
        Positioned.fill(child: child),
      ],
    );
  }
}

class _HudGridPainter extends CustomPainter {
  const _HudGridPainter();

  @override
  void paint(Canvas canvas, Size size) {
    canvas.drawRect(
      Offset.zero & size,
      Paint()..color = UgiTheme.background,
    );

    // Faint '+' grid marks
    final plusPaint = Paint()
      ..color = UgiTheme.cyan.withValues(alpha: 0.08)
      ..strokeWidth = 1.0;
    const step = 44.0;
    const arm = 3.5;

    for (double y = step * 0.5; y < size.height; y += step) {
      for (double x = step * 0.5; x < size.width; x += step) {
        canvas.drawLine(Offset(x - arm, y), Offset(x + arm, y), plusPaint);
        canvas.drawLine(Offset(x, y - arm), Offset(x, y + arm), plusPaint);
      }
    }

    // Thin curved HUD arcs
    final arcPaint = Paint()
      ..color = UgiTheme.cyan.withValues(alpha: 0.07)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.0;

    canvas.drawCircle(Offset(size.width * 0.5, size.height * 0.22), size.width * 0.58, arcPaint);
    canvas.drawCircle(Offset(size.width * 0.5, size.height * 0.22), size.width * 0.78, arcPaint);
    canvas.drawCircle(Offset(size.width * 0.5, size.height * 1.05), size.width * 0.85, arcPaint);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

/// Cut-corner HUD panel with 1px border, corner brackets, and soft glow.
class HudPanel extends StatelessWidget {
  final Widget child;
  final EdgeInsetsGeometry padding;
  final EdgeInsetsGeometry margin;
  final Color borderColor;
  final Color? backgroundColor;
  final bool hasGlow;
  final double cutSize;
  final VoidCallback? onTap;

  const HudPanel({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(14),
    this.margin = EdgeInsets.zero,
    this.borderColor = UgiTheme.cyan,
    this.backgroundColor,
    this.hasGlow = false,
    this.cutSize = 10,
    this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final panel = Container(
      margin: margin,
      decoration: hasGlow
          ? BoxDecoration(
              boxShadow: [
                BoxShadow(
                  color: borderColor.withValues(alpha: 0.16),
                  blurRadius: 18,
                  spreadRadius: 0,
                ),
              ],
            )
          : null,
      child: CustomPaint(
        painter: _HudPanelPainter(
          borderColor: borderColor,
          backgroundColor: backgroundColor,
          cutSize: cutSize,
        ),
        child: Padding(
          padding: padding,
          child: child,
        ),
      ),
    );

    if (onTap != null) {
      return GestureDetector(
        onTap: () {
          HapticFeedback.selectionClick();
          onTap!();
        },
        child: panel,
      );
    }
    return panel;
  }
}

class _HudPanelPainter extends CustomPainter {
  final Color borderColor;
  final Color? backgroundColor;
  final double cutSize;

  _HudPanelPainter({required this.borderColor, this.backgroundColor, required this.cutSize});

  @override
  void paint(Canvas canvas, Size size) {
    final c = cutSize.clamp(4.0, math.min(size.width, size.height) * 0.25);
    final path = Path()
      ..moveTo(c, 0)
      ..lineTo(size.width, 0)
      ..lineTo(size.width, size.height - c)
      ..lineTo(size.width - c, size.height)
      ..lineTo(0, size.height)
      ..lineTo(0, c)
      ..close();

    // Panel fill
    canvas.drawPath(
      path,
      Paint()..color = backgroundColor ?? UgiTheme.surface.withValues(alpha: 0.88),
    );

    // 1px border
    canvas.drawPath(
      path,
      Paint()
        ..color = borderColor.withValues(alpha: 0.32)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.0,
    );

    // Corner brackets
    final bracketPaint = Paint()
      ..color = borderColor.withValues(alpha: 0.9)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.6;
    const bLen = 10.0;

    // Top-right bracket
    canvas.drawLine(Offset(size.width - bLen, 0), Offset(size.width, 0), bracketPaint);
    canvas.drawLine(Offset(size.width, 0), Offset(size.width, bLen), bracketPaint);

    // Bottom-left bracket
    canvas.drawLine(Offset(0, size.height - bLen), Offset(0, size.height), bracketPaint);
    canvas.drawLine(Offset(0, size.height), Offset(bLen, size.height), bracketPaint);
  }

  @override
  bool shouldRepaint(covariant _HudPanelPainter oldDelegate) =>
      oldDelegate.borderColor != borderColor || oldDelegate.cutSize != cutSize;
}

/// Tactile sci-fi HUD button with cut corners and cyan or red alert styling.
class HudButton extends StatelessWidget {
  final String label;
  final IconData? icon;
  final VoidCallback? onPressed;
  final bool isAlert;
  final bool filled;
  final double height;

  const HudButton({
    super.key,
    required this.label,
    this.icon,
    this.onPressed,
    this.isAlert = false,
    this.filled = false,
    this.height = 44,
  });

  @override
  Widget build(BuildContext context) {
    final accent = isAlert ? UgiTheme.rose : UgiTheme.cyan;
    final enabled = onPressed != null;

    return GestureDetector(
      onTap: enabled
          ? () {
              HapticFeedback.lightImpact();
              onPressed!();
            }
          : null,
      child: Opacity(
        opacity: enabled ? 1.0 : 0.45,
        child: CustomPaint(
          painter: _HudPanelPainter(
            borderColor: accent,
            cutSize: 8,
          ),
          child: Container(
            height: height,
            padding: const EdgeInsets.symmetric(horizontal: 14),
            decoration: filled
                ? BoxDecoration(color: accent.withValues(alpha: 0.16))
                : null,
            child: Row(
              mainAxisAlignment: MainAxisAlignment.center,
              mainAxisSize: MainAxisSize.min,
              children: [
                if (icon != null) ...[
                  Icon(icon, size: 16, color: accent),
                  const SizedBox(width: 8),
                ],
                Flexible(
                  child: Text(
                    label,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: UgiTheme.headingStyle(
                      size: 11.5,
                      color: accent,
                      letterSpacing: 1.2,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Standardized Sci-Fi HUD section / screen header.
class HudHeader extends StatelessWidget {
  final String title;
  final String? code;
  final Color accent;
  final Widget? trailing;

  const HudHeader({
    super.key,
    required this.title,
    this.code,
    this.accent = UgiTheme.cyan,
    this.trailing,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(
          width: 3,
          height: 16,
          decoration: BoxDecoration(
            color: accent,
            boxShadow: [BoxShadow(color: accent.withValues(alpha: 0.6), blurRadius: 6)],
          ),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            title.toUpperCase(),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: UgiTheme.headingStyle(
              size: 12,
              color: UgiTheme.textPrimary,
              letterSpacing: 1.5,
            ),
          ),
        ),
        if (code != null) ...[
          const SizedBox(width: 8),
          Text(
            code!,
            style: UgiTheme.monoStyle(size: 10.5, color: UgiTheme.textMuted),
          ),
        ],
        if (trailing != null) ...[
          const SizedBox(width: 8),
          trailing!,
        ],
      ],
    );
  }
}

class RadialSegment {
  final String label;
  final IconData icon;
  final Color color;
  final VoidCallback onTap;

  const RadialSegment({
    required this.label,
    required this.icon,
    required this.color,
    required this.onTap,
  });
}

/// Rotating multi-ring radial dial around the HolographicOrb with 6 interactive segments.
class RadialDial extends StatefulWidget {
  final double size;
  final Widget centerChild;
  final List<RadialSegment> segments;
  final bool isActive;

  const RadialDial({
    super.key,
    required this.size,
    required this.centerChild,
    required this.segments,
    this.isActive = true,
  });

  @override
  State<RadialDial> createState() => _RadialDialState();
}

class _RadialDialState extends State<RadialDial> with SingleTickerProviderStateMixin {
  late final AnimationController _ctrl;

  @override
  void initState() {
    super.initState();
    _ctrl = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 26),
    );
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _syncAnimation();
  }

  @override
  void didUpdateWidget(covariant RadialDial oldWidget) {
    super.didUpdateWidget(oldWidget);
    _syncAnimation();
  }

  void _syncAnimation() {
    final reduceMotion = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    final tickerActive = TickerMode.valuesOf(context).enabled;
    if (!reduceMotion && tickerActive && widget.isActive) {
      if (!_ctrl.isAnimating) _ctrl.repeat();
    } else {
      _ctrl.stop();
    }
  }

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final s = widget.size;
    final nodeRadius = s * 0.405;

    return SizedBox(
      width: s,
      height: s,
      child: AnimatedBuilder(
        animation: _ctrl,
        builder: (context, _) {
          return Stack(
            alignment: Alignment.center,
            children: [
              RepaintBoundary(
                child: CustomPaint(
                  size: Size(s, s),
                  painter: _RadialDialPainter(
                    progress: _ctrl.value,
                    segmentCount: widget.segments.length,
                  ),
                ),
              ),

              // Central Holographic Orb / 3D Robot Sun
              widget.centerChild,

              // 6 Interactive Planet-Orbiting Nodes
              for (int i = 0; i < widget.segments.length; i++)
                _buildSegmentNode(
                  i,
                  widget.segments.length,
                  nodeRadius,
                  widget.segments[i],
                  s,
                  _ctrl.value,
                ),
            ],
          );
        },
      ),
    );
  }

  Widget _buildSegmentNode(
    int index,
    int total,
    double radius,
    RadialSegment seg,
    double size,
    double orbitProgress,
  ) {
    final angle = -math.pi / 2 + (2 * math.pi * index / total) + (orbitProgress * 2 * math.pi);
    final cx = size / 2 + radius * math.cos(angle);
    final cy = size / 2 + radius * math.sin(angle);
    final depthScale = 0.90 + 0.12 * math.sin(angle);

    return Positioned(
      left: cx - 32,
      top: cy - 22,
      width: 64,
      height: 44,
      child: Transform.scale(
        scale: depthScale,
        child: GestureDetector(
          onTap: () {
            HapticFeedback.selectionClick();
            seg.onTap();
          },
          child: Container(
            decoration: BoxDecoration(
              color: UgiTheme.surface.withValues(alpha: 0.92),
              borderRadius: BorderRadius.circular(6),
              border: Border.all(color: seg.color.withValues(alpha: 0.65), width: 1.0),
              boxShadow: [
                BoxShadow(color: seg.color.withValues(alpha: 0.22), blurRadius: 10),
              ],
            ),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Icon(seg.icon, size: 15, color: seg.color),
                const SizedBox(height: 2),
                Text(
                  seg.label,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: UgiTheme.monoStyle(
                    size: 8.5,
                    weight: FontWeight.w700,
                    color: UgiTheme.textPrimary,
                    letterSpacing: 0.5,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _RadialDialPainter extends CustomPainter {
  final double progress;
  final int segmentCount;

  _RadialDialPainter({required this.progress, required this.segmentCount});

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final maxR = size.width * 0.48;

    // Outer dashed ring
    final outerPaint = Paint()
      ..color = UgiTheme.cyan.withValues(alpha: 0.25)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.0;

    final rot = progress * 2 * math.pi;
    for (int i = 0; i < 24; i++) {
      final a = rot + (i * 2 * math.pi / 24);
      canvas.drawArc(
        Rect.fromCircle(center: center, radius: maxR),
        a,
        0.14,
        false,
        outerPaint,
      );
    }

    // Counter-rotating inner telemetry ring
    final innerPaint = Paint()
      ..color = UgiTheme.cyan.withValues(alpha: 0.42)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.6;
    for (int i = 0; i < segmentCount; i++) {
      final a = -rot * 1.4 + (i * 2 * math.pi / segmentCount);
      canvas.drawArc(
        Rect.fromCircle(center: center, radius: maxR * 0.66),
        a,
        0.55,
        false,
        innerPaint,
      );
    }

    // Static middle guide circle
    canvas.drawCircle(
      center,
      maxR * 0.84,
      Paint()
        ..color = UgiTheme.cyan.withValues(alpha: 0.14)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.0,
    );
  }

  @override
  bool shouldRepaint(covariant _RadialDialPainter oldDelegate) =>
      oldDelegate.progress != progress || oldDelegate.segmentCount != segmentCount;
}
