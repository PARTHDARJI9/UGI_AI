import 'dart:async';
import 'dart:math' as math;
import 'package:flutter/material.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/voice_service.dart';

class VoiceWaveformHud extends StatefulWidget {
  final double height;
  final int barCount;

  const VoiceWaveformHud({
    super.key,
    this.height = 48,
    this.barCount = 28,
  });

  @override
  State<VoiceWaveformHud> createState() => _VoiceWaveformHudState();
}

class _VoiceWaveformHudState extends State<VoiceWaveformHud>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;
  StreamSubscription<VoiceState>? _stateSub;
  VoiceState _voiceState = VoiceService().state;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 900),
    );

    _syncController(_voiceState);
    _stateSub = VoiceService().stateStream.listen((newState) {
      if (!mounted) return;
      setState(() => _voiceState = newState);
      _syncController(newState);
    });
  }

  void _syncController(VoiceState s) {
    final active = (s == VoiceState.listening || s == VoiceState.speaking);
    if (active) {
      if (!_controller.isAnimating) {
        _controller.repeat();
      }
    } else {
      if (_controller.isAnimating) {
        _controller.stop();
        _controller.value = 0.0;
      }
    }
  }

  @override
  void dispose() {
    _stateSub?.cancel();
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isActive = _voiceState == VoiceState.listening || _voiceState == VoiceState.speaking;

    return StreamBuilder<double>(
      stream: VoiceService().soundLevelStream,
      initialData: 0.0,
      builder: (context, snapshot) {
        final level = isActive ? (snapshot.data ?? 0.0) : 0.0;

        return AnimatedBuilder(
          animation: _controller,
          builder: (context, child) {
            return SizedBox(
              height: widget.height,
              child: Row(
                mainAxisAlignment: MainAxisAlignment.center,
                crossAxisAlignment: CrossAxisAlignment.center,
                children: List.generate(widget.barCount, (index) {
                  final double dynamicHeight;
                  if (!isActive) {
                    // Calm resting line when neither listening nor speaking
                    dynamicHeight = 4.0;
                  } else if (_voiceState == VoiceState.speaking) {
                    final phase = (index / widget.barCount) * math.pi * 2;
                    final wave = math.sin(_controller.value * math.pi * 2 + phase).abs();
                    final pulse = math.cos(_controller.value * math.pi * 4 + phase * 0.5).abs();
                    dynamicHeight = (widget.height * 0.16) + (wave * pulse * widget.height * 0.68);
                  } else {
                    // Listening: react live to microphone sound level
                    final phase = (index / widget.barCount) * math.pi * 2;
                    final wave = math.sin(_controller.value * math.pi * 2 + phase).abs();
                    final boost = level > 0.05 ? level : 0.15;
                    dynamicHeight = (widget.height * 0.12) + (wave * boost * widget.height * 0.80);
                  }

                  Color barColor;
                  if (!isActive) {
                    barColor = UgiTheme.surfaceBorder;
                  } else if (_voiceState == VoiceState.speaking) {
                    barColor = index % 3 == 0 ? UgiTheme.purple : UgiTheme.emerald;
                  } else {
                    barColor = level > 0.35 ? UgiTheme.emerald : UgiTheme.cyan;
                  }

                  return AnimatedContainer(
                    duration: const Duration(milliseconds: 90),
                    margin: const EdgeInsets.symmetric(horizontal: 1.5),
                    width: 3.0,
                    height: dynamicHeight.clamp(4.0, widget.height),
                    decoration: BoxDecoration(
                      color: barColor,
                      borderRadius: BorderRadius.circular(2),
                      boxShadow: isActive
                          ? [
                              BoxShadow(
                                color: barColor.withValues(alpha: 0.45),
                                blurRadius: 5,
                                spreadRadius: 0.5,
                              ),
                            ]
                          : null,
                    ),
                  );
                }),
              ),
            );
          },
        );
      },
    );
  }
}
