import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/theme/ugi_theme.dart';
import '../../core/ugi_core.dart';
import '../../services/voice_service.dart';

class HolographicOrb extends StatefulWidget {
  final double size;
  final VoidCallback? onTap;

  const HolographicOrb({
    super.key,
    this.size = 180,
    this.onTap,
  });

  @override
  State<HolographicOrb> createState() => _HolographicOrbState();
}

class _HolographicOrbState extends State<HolographicOrb>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 4),
    )..repeat();
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return StreamBuilder<VoiceState>(
      stream: VoiceService().stateStream,
      initialData: VoiceService().state,
      builder: (context, stateSnap) {
        final state = stateSnap.data ?? VoiceState.idle;

        return StreamBuilder<double>(
          stream: VoiceService().soundLevelStream,
          initialData: 0.0,
          builder: (context, soundSnap) {
            final soundLevel = soundSnap.data ?? 0.0;

            return StreamBuilder<AvatarDisplayMode>(
              stream: UgiCore().avatarModeStream,
              initialData: UgiCore().avatarMode,
              builder: (context, modeSnap) {
                final avatarMode = modeSnap.data ?? AvatarDisplayMode.holographicOrb;
                return GestureDetector(
                  onTap: widget.onTap,
                  child: AnimatedBuilder(
                    animation: _controller,
                    builder: (context, child) {
                      return CustomPaint(
                        size: Size(widget.size, widget.size),
                        painter: avatarMode == AvatarDisplayMode.digitalHuman3D
                            ? _Robot3DPainter(
                                progress: _controller.value,
                                state: state,
                                soundLevel: soundLevel,
                              )
                            : _OrbPainter(
                                progress: _controller.value,
                                state: state,
                                soundLevel: soundLevel,
                              ),
                      );
                    },
                  ),
                );
              },
            );
          },
        );
      },
    );
  }
}

class _OrbPainter extends CustomPainter {
  final double progress;
  final VoiceState state;
  final double soundLevel;

  _OrbPainter({
    required this.progress,
    required this.state,
    required this.soundLevel,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final baseRadius = (size.width / 2) * 0.55;

    // Determine Theme Colors based on State
    Color coreColor = UgiTheme.cyan;
    Color outerColor = const Color(0xFF0077FF);
    Color particleColor = UgiTheme.cyan;

    if (state == VoiceState.listening) {
      coreColor = UgiTheme.emerald;
      outerColor = UgiTheme.cyan;
      particleColor = UgiTheme.emerald;
    } else if (state == VoiceState.thinking) {
      coreColor = UgiTheme.amber;
      outerColor = const Color(0xFFFF5500);
      particleColor = UgiTheme.amber;
    } else if (state == VoiceState.speaking) {
      coreColor = UgiTheme.cyan;
      outerColor = UgiTheme.purple;
      particleColor = UgiTheme.cyan;
    } else if (state == VoiceState.error) {
      coreColor = UgiTheme.rose;
      outerColor = Colors.redAccent;
      particleColor = UgiTheme.rose;
    }

    // 1. Outer Diffuse Aura Glow
    final auraPulse = (math.sin(progress * math.pi * 2) * 0.15) + (soundLevel * 0.35);
    final auraPaint = Paint()
      ..shader = RadialGradient(
        colors: [
          coreColor.withValues(alpha: 0.4),
          outerColor.withValues(alpha: 0.15),
          Colors.transparent,
        ],
        stops: const [0.2, 0.6, 1.0],
      ).createShader(Rect.fromCircle(center: center, radius: baseRadius * (1.6 + auraPulse)));

    canvas.drawCircle(center, baseRadius * (1.6 + auraPulse), auraPaint);

    // 2. Rotating Holographic Rings
    final ringCount = 3;
    for (int i = 0; i < ringCount; i++) {
      final ringProgress = (progress + (i * 0.33)) % 1.0;
      final ringRadius = baseRadius * (0.85 + (i * 0.25) + (soundLevel * 0.2));
      final ringAngle = (ringProgress * math.pi * 2) * (i.isEven ? 1 : -1);

      final ringPaint = Paint()
        ..color = coreColor.withValues(alpha: 0.35 - (i * 0.08))
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.5;

      canvas.save();
      canvas.translate(center.dx, center.dy);
      canvas.rotate(ringAngle);

      final rect = Rect.fromCenter(
        center: Offset.zero,
        width: ringRadius * 2,
        height: ringRadius * 1.5,
      );
      canvas.drawOval(rect, ringPaint);
      canvas.restore();
    }

    // 3. Central Core Sphere
    final corePulse = (math.cos(progress * math.pi * 2) * 0.08) + (soundLevel * 0.25);
    final corePaint = Paint()
      ..shader = RadialGradient(
        colors: [
          Colors.white,
          coreColor,
          outerColor,
        ],
        stops: const [0.0, 0.45, 1.0],
      ).createShader(Rect.fromCircle(center: center, radius: baseRadius * (1.0 + corePulse)));

    canvas.drawCircle(center, baseRadius * (1.0 + corePulse), corePaint);

    // 4. Orbiting Data Particles
    final particleCount = 12;
    for (int i = 0; i < particleCount; i++) {
      final angle = (i * (math.pi * 2 / particleCount)) + (progress * math.pi * 2);
      final dist = baseRadius * (1.25 + (math.sin(progress * 4 + i) * 0.2) + (soundLevel * 0.3));
      final px = center.dx + math.cos(angle) * dist;
      final py = center.dy + math.sin(angle) * dist;

      final pPaint = Paint()
        ..color = particleColor.withValues(alpha: 0.8)
        ..style = PaintingStyle.fill;

      canvas.drawCircle(Offset(px, py), 2.2 + (soundLevel * 2), pPaint);
    }
  }

  @override
  bool shouldRepaint(covariant _OrbPainter oldDelegate) {
    return oldDelegate.progress != progress ||
        oldDelegate.state != state ||
        oldDelegate.soundLevel != soundLevel;
  }
}

class _Robot3DPainter extends CustomPainter {
  final double progress;
  final VoiceState state;
  final double soundLevel;

  _Robot3DPainter({
    required this.progress,
    required this.state,
    required this.soundLevel,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final c = Offset(size.width / 2, size.height / 2);
    final r = (size.width / 2) * 0.62;
    final hoverY = math.sin(progress * math.pi * 2) * 2.5;
    final hc = Offset(c.dx, c.dy + hoverY);

    final glowColor = state == VoiceState.listening
        ? UgiTheme.emerald
        : state == VoiceState.thinking
            ? UgiTheme.amber
            : state == VoiceState.error
                ? UgiTheme.rose
                : UgiTheme.cyan;

    // 1. 3D Outer Holographic Halo
    final aura = Paint()
      ..shader = RadialGradient(
        colors: [
          glowColor.withValues(alpha: 0.35 + soundLevel * 0.25),
          const Color(0xFF0055FF).withValues(alpha: 0.12),
          Colors.transparent,
        ],
      ).createShader(Rect.fromCircle(center: hc, radius: r * 1.55));
    canvas.drawCircle(hc, r * 1.55, aura);

    // 2. Cyber-Panther Ear Fins (3D metallic)
    final earPaint = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
        colors: [Color(0xFF3E4C5E), Color(0xFF141B24)],
      ).createShader(Rect.fromCircle(center: hc, radius: r));

    final leftEar = Path()
      ..moveTo(hc.dx - r * 0.62, hc.dy - r * 0.25)
      ..lineTo(hc.dx - r * 0.85, hc.dy - r * 0.92)
      ..lineTo(hc.dx - r * 0.30, hc.dy - r * 0.65)
      ..close();
    final rightEar = Path()
      ..moveTo(hc.dx + r * 0.62, hc.dy - r * 0.25)
      ..lineTo(hc.dx + r * 0.85, hc.dy - r * 0.92)
      ..lineTo(hc.dx + r * 0.30, hc.dy - r * 0.65)
      ..close();
    canvas.drawPath(leftEar, earPaint);
    canvas.drawPath(rightEar, earPaint);

    // 3. 3D Sculpted Helmet / Armor Head
    final headRect = Rect.fromCenter(center: hc, width: r * 1.48, height: r * 1.52);
    final headPath = Path()
      ..moveTo(hc.dx, hc.dy - r * 0.78)
      ..lineTo(hc.dx + r * 0.66, hc.dy - r * 0.45)
      ..lineTo(hc.dx + r * 0.72, hc.dy + r * 0.18)
      ..lineTo(hc.dx + r * 0.38, hc.dy + r * 0.74)
      ..lineTo(hc.dx, hc.dy + r * 0.84)
      ..lineTo(hc.dx - r * 0.38, hc.dy + r * 0.74)
      ..lineTo(hc.dx - r * 0.72, hc.dy + r * 0.18)
      ..lineTo(hc.dx - r * 0.66, hc.dy - r * 0.45)
      ..close();

    final headFill = Paint()
      ..shader = const LinearGradient(
        begin: Alignment.topLeft,
        end: Alignment.bottomRight,
        colors: [Color(0xFF2D3949), Color(0xFF131922), Color(0xFF0A0E14)],
      ).createShader(headRect);
    canvas.drawPath(headPath, headFill);

    final headEdge = Paint()
      ..color = glowColor.withValues(alpha: 0.7)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.6;
    canvas.drawPath(headPath, headEdge);

    // 4. Visor Plate
    final visorPath = Path()
      ..moveTo(hc.dx - r * 0.56, hc.dy - r * 0.18)
      ..lineTo(hc.dx, hc.dy - r * 0.05)
      ..lineTo(hc.dx + r * 0.56, hc.dy - r * 0.18)
      ..lineTo(hc.dx + r * 0.48, hc.dy + r * 0.16)
      ..lineTo(hc.dx, hc.dy + r * 0.22)
      ..lineTo(hc.dx - r * 0.48, hc.dy + r * 0.16)
      ..close();
    canvas.drawPath(visorPath, Paint()..color = const Color(0xFF05080D));

    // 5. Glowing 3D Cyber Eyes + Forehead Core
    final eyePaint = Paint()
      ..color = glowColor
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 3);
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(center: Offset(hc.dx - r * 0.26, hc.dy + r * 0.01), width: r * 0.26, height: r * 0.10),
        const Radius.circular(3),
      ),
      eyePaint,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(center: Offset(hc.dx + r * 0.26, hc.dy + r * 0.01), width: r * 0.26, height: r * 0.10),
        const Radius.circular(3),
      ),
      eyePaint,
    );
    canvas.drawCircle(Offset(hc.dx, hc.dy - r * 0.44), r * 0.09, eyePaint);

    // 6. Articulated Jaw Voice Equalizer
    final barCount = 5;
    for (int i = 0; i < barCount; i++) {
      final amp = state == VoiceState.speaking
          ? (0.35 + 0.65 * ((math.sin(progress * math.pi * 6 + i) + 1) / 2))
          : (0.2 + soundLevel * 0.8);
      final bx = hc.dx + (i - 2) * (r * 0.13);
      final bh = r * 0.18 * amp;
      canvas.drawRRect(
        RRect.fromRectAndRadius(
          Rect.fromCenter(center: Offset(bx, hc.dy + r * 0.48), width: r * 0.07, height: bh.clamp(3.0, r * 0.22)),
          const Radius.circular(2),
        ),
        Paint()..color = glowColor.withValues(alpha: 0.9),
      );
    }
  }

  @override
  bool shouldRepaint(covariant _Robot3DPainter oldDelegate) {
    return oldDelegate.progress != progress ||
        oldDelegate.state != state ||
        oldDelegate.soundLevel != soundLevel;
  }
}
