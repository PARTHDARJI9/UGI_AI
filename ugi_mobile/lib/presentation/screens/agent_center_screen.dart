import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../agents/agent_router.dart';
import '../../agents/base_agent.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/voice_service.dart';
import '../widgets/glass_card.dart';
import '../widgets/hud_widgets.dart';

class AgentCenterScreen extends StatefulWidget {
  const AgentCenterScreen({super.key});

  @override
  State<AgentCenterScreen> createState() => _AgentCenterScreenState();
}

class _AgentCenterScreenState extends State<AgentCenterScreen> {
  @override
  Widget build(BuildContext context) {
    final allAgents = AgentRouter().allAgents;

    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('8-AGENT TEAM CENTER', style: GoogleFonts.orbitron(fontSize: 16, fontWeight: FontWeight.bold)),
      ),
      body: HudBackground(
        child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          GlassCard(
            padding: const EdgeInsets.all(14),
            borderColor: UgiTheme.cyan.withValues(alpha: 0.3),
            child: Row(
              children: [
                const Icon(Icons.hub, size: 28, color: UgiTheme.cyan),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'AUTONOMOUS SPECIALIST NETWORK',
                        style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.cyan),
                      ),
                      const SizedBox(height: 2),
                      const Text(
                        '8 Core specialists running concurrently behind a unified UGI Jarvis conversational front.',
                        style: TextStyle(fontSize: 11, color: UgiTheme.textSecondary),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Text(
            'ACTIVE SPECIALIST AGENTS',
            style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.textSecondary),
          ),
          const SizedBox(height: 10),
          ...allAgents.map((agent) {
            Color agentColor = UgiTheme.cyan;
            IconData agentIcon = Icons.psychology;

            switch (agent.type) {
              case SpecialistAgentType.executive:
                agentColor = UgiTheme.cyan;
                agentIcon = Icons.admin_panel_settings;
                break;
              case SpecialistAgentType.research:
                agentColor = UgiTheme.amber;
                agentIcon = Icons.search;
                break;
              case SpecialistAgentType.coding:
                agentColor = UgiTheme.purple;
                agentIcon = Icons.code;
                break;
              case SpecialistAgentType.vision:
                agentColor = UgiTheme.emerald;
                agentIcon = Icons.camera_alt;
                break;
              case SpecialistAgentType.memory:
                agentColor = UgiTheme.amber;
                agentIcon = Icons.lock;
                break;
              case SpecialistAgentType.planner:
                agentColor = UgiTheme.cyan;
                agentIcon = Icons.alt_route;
                break;
              case SpecialistAgentType.automation:
                agentColor = UgiTheme.emerald;
                agentIcon = Icons.autorenew;
                break;
              case SpecialistAgentType.file:
                agentColor = UgiTheme.purple;
                agentIcon = Icons.folder_open;
                break;
            }

            return GlassCard(
              margin: const EdgeInsets.only(bottom: 12),
              borderColor: agentColor.withValues(alpha: 0.3),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Row(
                        children: [
                          Container(
                            padding: const EdgeInsets.all(6),
                            decoration: BoxDecoration(
                              color: agentColor.withValues(alpha: 0.15),
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Icon(agentIcon, size: 18, color: agentColor),
                          ),
                          const SizedBox(width: 10),
                          Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(agent.name, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
                              Text(agent.type.title.toUpperCase(), style: GoogleFonts.orbitron(fontSize: 8, color: UgiTheme.textMuted)),
                            ],
                          ),
                        ],
                      ),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        decoration: BoxDecoration(
                          color: UgiTheme.emerald.withValues(alpha: 0.15),
                          borderRadius: BorderRadius.circular(4),
                          border: Border.all(color: UgiTheme.emerald.withValues(alpha: 0.4), width: 0.8),
                        ),
                        child: const Text('ONLINE', style: TextStyle(fontSize: 9, fontWeight: FontWeight.bold, color: UgiTheme.emerald)),
                      ),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(agent.description, style: const TextStyle(fontSize: 11, color: UgiTheme.textSecondary)),
                  const SizedBox(height: 10),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.end,
                    children: [
                      OutlinedButton.icon(
                        icon: const Icon(Icons.bolt, size: 14),
                        label: const Text('Direct Query', style: TextStyle(fontSize: 10)),
                        style: OutlinedButton.styleFrom(
                          foregroundColor: agentColor,
                          side: BorderSide(color: agentColor, width: 0.8),
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                        ),
                        onPressed: () {
                          _showDirectQueryModal(agent);
                        },
                      ),
                    ],
                  ),
                ],
              ),
            );
          }),
        ],
      ),
    ),
    );
  }

  void _showDirectQueryModal(BaseAgent agent) {
    final queryCtrl = TextEditingController();
    String? responseText;
    bool isQuerying = false;

    showDialog(
      context: context,
      builder: (context) {
        return StatefulBuilder(
          builder: (context, setDlgState) {
            return AlertDialog(
              backgroundColor: UgiTheme.surface,
              title: Text('Query ${agent.name}', style: GoogleFonts.orbitron(fontSize: 14, color: UgiTheme.cyan)),
              content: SingleChildScrollView(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    TextField(
                      controller: queryCtrl,
                      decoration: const InputDecoration(hintText: 'Enter direct prompt...'),
                    ),
                    const SizedBox(height: 12),
                    if (isQuerying)
                      const Center(child: CircularProgressIndicator(color: UgiTheme.cyan))
                    else if (responseText != null)
                      Container(
                        padding: const EdgeInsets.all(10),
                        decoration: BoxDecoration(
                          color: UgiTheme.surfaceLight,
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: Text(responseText!, style: const TextStyle(fontSize: 11, height: 1.4)),
                      ),
                  ],
                ),
              ),
              actions: [
                TextButton(onPressed: () => Navigator.pop(context), child: const Text('Close')),
                ElevatedButton(
                  onPressed: () async {
                    if (queryCtrl.text.isNotEmpty) {
                      setDlgState(() => isQuerying = true);
                      final q = AgentQuery(
                        prompt: queryCtrl.text,
                        language: VoiceService().currentLanguage,
                      );
                      final res = await agent.execute(q);
                      setDlgState(() {
                        isQuerying = false;
                        responseText = res.replyText;
                      });
                    }
                  },
                  child: const Text('Dispatch'),
                ),
              ],
            );
          },
        );
      },
    );
  }
}
