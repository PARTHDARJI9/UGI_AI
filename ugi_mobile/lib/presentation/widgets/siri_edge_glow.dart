import 'dart:math' as math;
import 'package:flutter/material.dart';

/// iPhone Apple Intelligence-style animated glowing border around the screen edges.
class SiriEdgeGlow extends StatefulWidget {
  final bool active;
  final double strokeWidth;

  const SiriEdgeGlow({
    super.key,
    this.active = true,
    this.strokeWidth = 6.0,
  });

  @override
  State<SiriEdgeGlow> createState() => _SiriEdgeGlowState();
}

class _SiriEdgeGlowState extends State<SiriEdgeGlow> with SingleTickerProviderStateMixin {
  late final AnimationController _ctrl;

  @override
  void initState() {
    super.initState();
    _ctrl = AnimationController(
      vsync: this,
      duration: const Duration(seconds: 3),
    );
    if (widget.active) _ctrl.repeat();
  }

  @override
  void didUpdateWidget(covariant SiriEdgeGlow oldWidget) {
    super.didUpdateWidget(oldWidget);
    final reduceMotion = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    if (widget.active && !reduceMotion) {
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
    if (!widget.active) return const SizedBox.shrink();
    return IgnorePointer(
      child: RepaintBoundary(
        child: AnimatedBuilder(
          animation: _ctrl,
          builder: (context, _) {
            return CustomPaint(
              size: MediaQuery.of(context).size,
              painter: _SiriEdgePainter(
                progress: _ctrl.value,
                strokeWidth: widget.strokeWidth,
              ),
            );
          },
        ),
      ),
    );
  }
}

class _SiriEdgePainter extends CustomPainter {
  final double progress;
  final double strokeWidth;

  _SiriEdgePainter({required this.progress, required this.strokeWidth});

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Offset.zero & size;
    final rrect = RRect.fromRectAndRadius(rect.deflate(2), const Radius.circular(28));
    final shader = SweepGradient(
      center: Alignment.center,
      transform: GradientRotation(progress * math.pi * 2),
      colors: const [
        Color(0xFF5EEBFF),
        Color(0xFF0077FF),
        Color(0xFF9B51E0),
        Color(0xFFFF2E4D),
        Color(0xFFFFB020),
        Color(0xFF5EEBFF),
      ],
    ).createShader(rect);

    final glowPaint = Paint()
      ..shader = shader
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth * 2.4
      ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 14);
    canvas.drawRRect(rrect, glowPaint);

    final crispPaint = Paint()
      ..shader = shader
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth * 0.7;
    canvas.drawRRect(rrect, crispPaint);
  }

  @override
  bool shouldRepaint(covariant _SiriEdgePainter oldDelegate) => oldDelegate.progress != progress;
}
