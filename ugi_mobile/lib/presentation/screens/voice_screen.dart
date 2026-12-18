import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/models/agent_message.dart';
import '../../core/theme/ugi_theme.dart';
import '../../core/ugi_core.dart';
import '../../services/voice_service.dart';
import '../widgets/agent_thought_stream.dart';
import '../widgets/glass_card.dart';
import '../widgets/holographic_orb.dart';
import '../widgets/voice_waveform_hud.dart';

class VoiceScreen extends StatefulWidget {
  const VoiceScreen({super.key});

  @override
  State<VoiceScreen> createState() => _VoiceScreenState();
}

class _VoiceScreenState extends State<VoiceScreen> {
  final TextEditingController _textController = TextEditingController();
  final ScrollController _scrollController = ScrollController();
  bool _isListening = false;
  String _liveTranscript = '';

  @override
  void initState() {
    super.initState();
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_scrollController.hasClients) {
        _scrollController.animateTo(
          _scrollController.position.maxScrollExtent,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
      }
    });
  }

  void _toggleListening() async {
    if (_isListening) {
      await VoiceService().stopListening();
      setState(() {
        _isListening = false;
      });
      if (_liveTranscript.trim().isNotEmpty) {
        final query = _liveTranscript;
        setState(() {
          _liveTranscript = '';
        });
        await UgiCore().processUserInput(query);
        _scrollToBottom();
      }
    } else {
      setState(() {
        _isListening = true;
        _liveTranscript = '';
      });
      await VoiceService().startListening(
        onResult: (text, isFinal) {
          setState(() {
            _liveTranscript = text;
          });
          if (isFinal && text.trim().isNotEmpty) {
            VoiceService().stopListening();
            setState(() {
              _isListening = false;
              _liveTranscript = '';
            });
            UgiCore().processUserInput(text);
            _scrollToBottom();
          }
        },
      );
    }
  }

  void _handleTextSubmit() async {
    final text = _textController.text.trim();
    if (text.isEmpty) return;
    _textController.clear();
    await UgiCore().processUserInput(text);
    _scrollToBottom();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('NEURAL VOICE AI', style: GoogleFonts.orbitron(fontSize: 16, fontWeight: FontWeight.bold)),
        actions: [
          // Language selector
          PopupMenuButton<AssistantLanguage>(
            icon: const Icon(Icons.translate, color: UgiTheme.cyan),
            onSelected: (lang) {
              VoiceService().setLanguage(lang);
              setState(() {});
            },
            itemBuilder: (context) {
              return AssistantLanguage.values.map((l) {
                return PopupMenuItem(
                  value: l,
                  child: Text('${l.nativeLabel} (${l.englishLabel})'),
                );
              }).toList();
            },
          ),
          IconButton(
            icon: const Icon(Icons.delete_sweep_outlined, color: UgiTheme.textMuted),
            onPressed: () {
              UgiCore().clearConversation();
            },
          ),
        ],
      ),
      body: SafeArea(
        child: Column(
          children: [
            // 1. Orb & Audio Waveform HUD
            Container(
              padding: const EdgeInsets.symmetric(vertical: 8),
              decoration: const BoxDecoration(
                border: Border(bottom: BorderSide(color: UgiTheme.surfaceBorder, width: 0.8)),
              ),
              child: Column(
                children: [
                  const HolographicOrb(size: 110),
                  const SizedBox(height: 4),
                  const VoiceWaveformHud(height: 32, barCount: 32),
                  if (_liveTranscript.isNotEmpty)
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
                      child: Text(
                        '"$_liveTranscript"',
                        style: const TextStyle(fontSize: 12, fontStyle: FontStyle.italic, color: UgiTheme.cyan),
                        textAlign: TextAlign.center,
                      ),
                    ),
                ],
              ),
            ),

            // 2. Chat Conversation History Stream
            Expanded(
              child: StreamBuilder<List<AgentMessage>>(
                stream: UgiCore().conversationStream,
                initialData: UgiCore().conversationHistory,
                builder: (context, snapshot) {
                  final messages = snapshot.data ?? [];
                  return ListView.builder(
                    controller: _scrollController,
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                    itemCount: messages.length,
                    itemBuilder: (context, index) {
                      final msg = messages[index];
                      final isUser = msg.sender == MessageSender.user;

                      return Align(
                        alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
                        child: Container(
                          margin: const EdgeInsets.symmetric(vertical: 6),
                          constraints: BoxConstraints(maxWidth: MediaQuery.of(context).size.width * 0.82),
                          child: GlassCard(
                            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                            borderColor: isUser ? UgiTheme.cyan.withValues(alpha: 0.5) : UgiTheme.surfaceBorder,
                            backgroundColor: isUser ? UgiTheme.cyan.withValues(alpha: 0.12) : UgiTheme.surface.withValues(alpha: 0.85),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                if (!isUser && msg.routedAgent != null)
                                  Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      Container(
                                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                                        decoration: BoxDecoration(
                                          color: UgiTheme.amber.withValues(alpha: 0.15),
                                          borderRadius: BorderRadius.circular(4),
                                        ),
                                        child: Text(
                                          msg.routedAgent!.title.toUpperCase(),
                                          style: GoogleFonts.orbitron(fontSize: 8, fontWeight: FontWeight.bold, color: UgiTheme.amber),
                                        ),
                                      ),
                                    ],
                                  ),
                                if (!isUser && msg.routedAgent != null) const SizedBox(height: 4),
                                Text(
                                  msg.text,
                                  style: const TextStyle(fontSize: 13, height: 1.4, color: UgiTheme.textPrimary),
                                ),
                                if (msg.thoughtStream.isNotEmpty) AgentThoughtStream(steps: msg.thoughtStream),
                              ],
                            ),
                          ),
                        ),
                      );
                    },
                  );
                },
              ),
            ),

            // 3. Push-to-Talk and Input Controls
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              decoration: BoxDecoration(
                color: UgiTheme.surface.withValues(alpha: 0.9),
                border: const Border(top: BorderSide(color: UgiTheme.surfaceBorder, width: 1)),
              ),
              child: Row(
                children: [
                  // Push-to-talk Mic Button
                  GestureDetector(
                    onTap: _toggleListening,
                    child: Container(
                      width: 48,
                      height: 48,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        color: _isListening ? UgiTheme.rose : UgiTheme.cyan,
                        boxShadow: [
                          BoxShadow(
                            color: (_isListening ? UgiTheme.rose : UgiTheme.cyan).withValues(alpha: 0.4),
                            blurRadius: 10,
                            spreadRadius: 1,
                          ),
                        ],
                      ),
                      child: Icon(
                        _isListening ? Icons.stop : Icons.mic,
                        color: Colors.black,
                        size: 24,
                      ),
                    ),
                  ),

                  const SizedBox(width: 12),

                  // Text input field fallback
                  Expanded(
                    child: TextField(
                      controller: _textController,
                      onSubmitted: (_) => _handleTextSubmit(),
                      decoration: InputDecoration(
                        hintText: 'Ask in Gujarati, Hindi or English...',
                        contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                        suffixIcon: IconButton(
                          icon: const Icon(Icons.send, color: UgiTheme.cyan, size: 20),
                          onPressed: _handleTextSubmit,
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}
