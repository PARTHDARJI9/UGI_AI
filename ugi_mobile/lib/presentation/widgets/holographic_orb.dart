import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/theme/ugi_theme.dart';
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

            return GestureDetector(
              onTap: widget.onTap,
              child: AnimatedBuilder(
                animation: _controller,
                builder: (context, child) {
                  return CustomPaint(
                    size: Size(widget.size, widget.size),
                    painter: _OrbPainter(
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
