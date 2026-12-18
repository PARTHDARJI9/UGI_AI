import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/voice_service.dart';

enum AvatarEmotion {
  neutral,
  thinking,
  speaking,
  happy,
  alert,
}

class DigitalHumanAvatar extends StatefulWidget {
  final double height;
  final VoidCallback? onTap;

  const DigitalHumanAvatar({
    super.key,
    this.height = 240,
    this.onTap,
  });

  @override
  State<DigitalHumanAvatar> createState() => _DigitalHumanAvatarState();
}

class _DigitalHumanAvatarState extends State<DigitalHumanAvatar>
    with SingleTickerProviderStateMixin {
  late AnimationController _animController;

  @override
  void initState() {
    super.initState();
    _animController = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 3),
    )..repeat();
  }

  @override
  void dispose() {
    _animController.dispose();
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

            AvatarEmotion emotion = AvatarEmotion.neutral;
            if (state == VoiceState.thinking) {
              emotion = AvatarEmotion.thinking;
            } else if (state == VoiceState.speaking || soundLevel > 0.1) {
              emotion = AvatarEmotion.speaking;
            } else if (state == VoiceState.listening) {
              emotion = AvatarEmotion.alert;
            }

            return GestureDetector(
              onTap: widget.onTap,
              child: AnimatedBuilder(
                animation: _animController,
                builder: (context, child) {
                  return SizedBox(
                    height: widget.height,
                    width: widget.height * 0.9,
                    child: CustomPaint(
                      painter: _DigitalHumanPainter(
                        progress: _animController.value,
                        emotion: emotion,
                        soundLevel: soundLevel,
                      ),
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

class _DigitalHumanPainter extends CustomPainter {
  final double progress;
  final AvatarEmotion emotion;
  final double soundLevel;

  _DigitalHumanPainter({
    required this.progress,
    required this.emotion,
    required this.soundLevel,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);

    // 1. Holographic Pod & Scanline Grid
    final gridPaint = Paint()
      ..color = UgiTheme.cyan.withValues(alpha: 0.12)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.0;

    for (double y = 0; y < size.height; y += 16) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), gridPaint);
    }

    // Outer Cyber Aura
    final auraRadius = size.width * 0.42;
    final auraPaint = Paint()
      ..shader = RadialGradient(
        colors: [
          (emotion == AvatarEmotion.alert ? UgiTheme.emerald : UgiTheme.cyan).withValues(alpha: 0.25),
          Colors.transparent,
        ],
      ).createShader(Rect.fromCircle(center: center, radius: auraRadius * 1.3));
    canvas.drawCircle(center, auraRadius * 1.3, auraPaint);

    // 2. Futuristic Head Silhouette Frame
    final headRect = RRect.fromRectAndRadius(
      Rect.fromCenter(center: center, width: size.width * 0.65, height: size.height * 0.72),
      const Radius.circular(36),
    );

    final headPaint = Paint()
      ..shader = const LinearGradient(
        colors: [Color(0xFF0F172A), Color(0xFF060913)],
        begin: Alignment.topCenter,
        end: Alignment.bottomCenter,
      ).createShader(headRect.outerRect);
    canvas.drawRRect(headRect, headPaint);

    final borderPaint = Paint()
      ..color = (emotion == AvatarEmotion.thinking ? UgiTheme.amber : UgiTheme.cyan).withValues(alpha: 0.6)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.8;
    canvas.drawRRect(headRect, borderPaint);

    // 3. Cybernetic Eyes
    final eyeY = center.dy - (size.height * 0.08);
    final leftEyeX = center.dx - (size.width * 0.16);
    final rightEyeX = center.dx + (size.width * 0.16);
    final eyeGlow = 4.0 + (math.sin(progress * math.pi * 2) * 2.0);

    final eyePaint = Paint()
      ..color = emotion == AvatarEmotion.thinking ? UgiTheme.amber : UgiTheme.cyan
      ..style = PaintingStyle.fill
      ..maskFilter = MaskFilter.blur(BlurStyle.solid, eyeGlow);

    canvas.drawRRect(
      RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(leftEyeX, eyeY), width: 24, height: 8), const Radius.circular(4)),
      eyePaint,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(Rect.fromCenter(center: Offset(rightEyeX, eyeY), width: 24, height: 8), const Radius.circular(4)),
      eyePaint,
    );

    // 4. Voice-Reactive Lip-Sync Mouth Morphing
    final mouthY = center.dy + (size.height * 0.18);
    final mouthOpenness = emotion == AvatarEmotion.speaking ? (8.0 + (soundLevel * 20.0)) : 3.0;
    final mouthWidth = 32.0 + (soundLevel * 14.0);

    final mouthPaint = Paint()
      ..color = emotion == AvatarEmotion.speaking ? UgiTheme.cyan : UgiTheme.textSecondary
      ..style = PaintingStyle.fill;

    canvas.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromCenter(center: Offset(center.dx, mouthY), width: mouthWidth, height: mouthOpenness),
        const Radius.circular(6),
      ),
      mouthPaint,
    );

    // 5. Vertical Scanning Light Ray
    final scanY = (progress * size.height);
    final scanPaint = Paint()
      ..shader = LinearGradient(
        colors: [
          Colors.transparent,
          UgiTheme.cyan.withValues(alpha: 0.3),
          Colors.transparent,
        ],
      ).createShader(Rect.fromLTWH(0, scanY - 8, size.width, 16));
    canvas.drawRect(Rect.fromLTWH(0, scanY - 8, size.width, 16), scanPaint);
  }

  @override
  bool shouldRepaint(covariant _DigitalHumanPainter oldDelegate) {
    return oldDelegate.progress != progress ||
        oldDelegate.emotion != emotion ||
        oldDelegate.soundLevel != soundLevel;
  }
}
