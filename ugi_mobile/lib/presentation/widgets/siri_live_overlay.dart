import 'dart:async';
import 'package:flutter/material.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/theme/ugi_theme.dart';
import '../../core/ugi_core.dart';
import '../../services/device_control_service.dart';
import '../../services/voice_service.dart';
import 'holographic_orb.dart';
import 'siri_edge_glow.dart';

class SiriLiveOverlay extends StatefulWidget {
  const SiriLiveOverlay({super.key});

  static Future<void> show(BuildContext context) async {
    await showGeneralDialog(
      context: context,
      barrierDismissible: true,
      barrierLabel: 'PENTHER Siri Overlay',
      barrierColor: Colors.black.withValues(alpha: 0.45),
      transitionDuration: const Duration(milliseconds: 220),
      pageBuilder: (ctx, anim1, anim2) => const SiriLiveOverlay(),
    );
  }

  @override
  State<SiriLiveOverlay> createState() => _SiriLiveOverlayState();
}

class _SiriLiveOverlayState extends State<SiriLiveOverlay> {
  String _statusText = 'Hey Parth!';
  String _transcript = '';
  Timer? _silenceTimer;
  StreamSubscription<VoiceState>? _voiceStateSub;
  bool _listeningStarted = false;
  bool _executed = false;
  bool _closing = false;

  @override
  void initState() {
    super.initState();
    _voiceStateSub = VoiceService().stateStream.listen((st) {
      if (!mounted || _closing || _executed) return;
      if (_listeningStarted && st == VoiceState.idle && _transcript.trim().isNotEmpty) {
        _executeTranscript(_transcript.trim());
      }
    });
    _startSiriSequence();
  }

  Future<void> _executeTranscript(String cmd) async {
    if (_executed || _closing || cmd.isEmpty) return;
    _executed = true;
    _silenceTimer?.cancel();
    await VoiceService().stopListening();
    if (mounted) {
      setState(() => _statusText = 'કામ કરી રહ્યો છું...');
    }
    final msg = await UgiCore().processUserInput(cmd);
    if (mounted) {
      setState(() => _statusText = msg.text);
    }
    await Future.delayed(const Duration(seconds: 2));
    _closeOverlay();
  }

  Future<void> _startSiriSequence() async {
    await DeviceControlService().playSiriChime();
    await VoiceService().speak('Hey Parth!', lang: AssistantLanguage.english);
    await Future.delayed(const Duration(milliseconds: 150));
    if (!mounted || _closing) return;

    setState(() {
      _statusText = 'સાંભળી રહ્યો છું... (બોલો)';
    });
    _resetSilenceTimer();

    await VoiceService().startListening(
      onResult: (text, isFinal) async {
        if (!mounted || _closing || _executed) return;
        setState(() => _transcript = text);
        if (text.trim().isNotEmpty) {
          _resetSilenceTimer();
        }
        if (isFinal && text.trim().isNotEmpty) {
          await _executeTranscript(text.trim());
        }
      },
      onError: (_) {
        if (_transcript.trim().isNotEmpty && !_executed) {
          _executeTranscript(_transcript.trim());
        } else {
          _closeOverlay();
        }
      },
    );
    if (mounted && !_closing) {
      _listeningStarted = true;
    }
  }

  void _resetSilenceTimer() {
    _silenceTimer?.cancel();
    _silenceTimer = Timer(const Duration(seconds: 7), () {
      if (!_executed && mounted) {
        _closeOverlay();
      }
    });
  }

  Future<void> _closeOverlay() async {
    if (_closing) return;
    _closing = true;
    _silenceTimer?.cancel();
    await VoiceService().stopListening();
    VoiceService().resumeWakeWordIfEnabled();
    if (mounted && Navigator.of(context).canPop()) {
      Navigator.of(context).pop();
    }
  }

  @override
  void dispose() {
    _silenceTimer?.cancel();
    _voiceStateSub?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Material(
      type: MaterialType.transparency,
      child: Stack(
        children: [
          const Positioned.fill(child: SiriEdgeGlow(active: true, strokeWidth: 6.5)),
          SafeArea(
            child: Align(
              alignment: Alignment.bottomCenter,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(24, 0, 24, 42),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    HolographicOrb(size: 132, onTap: _closeOverlay),
                    const SizedBox(height: 10),
                    Text(
                      _transcript.isNotEmpty ? '"$_transcript"' : _statusText,
                      textAlign: TextAlign.center,
                      maxLines: 3,
                      overflow: TextOverflow.ellipsis,
                      style: UgiTheme.monoStyle(
                        size: 14,
                        color: _transcript.isNotEmpty ? UgiTheme.cyan : UgiTheme.textPrimary,
                        weight: FontWeight.w700,
                      ).copyWith(
                        shadows: const [
                          Shadow(color: Colors.black, blurRadius: 10),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
