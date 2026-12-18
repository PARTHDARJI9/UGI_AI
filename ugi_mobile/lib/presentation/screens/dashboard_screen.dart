import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/models/device_telemetry.dart';
import '../../core/models/task_item.dart';
import '../../core/theme/ugi_theme.dart';
import '../../core/ugi_core.dart';
import '../../services/device_intelligence_service.dart';
import '../../services/dynamic_island_service.dart';
import '../../services/memory_vault_service.dart';
import '../../services/pc_connection_service.dart';
import '../../services/proactive_assistant_service.dart';
import '../../services/task_reminder_service.dart';
import '../../services/voice_service.dart';
import '../widgets/digital_human_avatar.dart';
import '../widgets/glass_card.dart';
import '../widgets/holographic_orb.dart';
import '../widgets/jarvis_app_bar.dart';
import '../widgets/quick_action_bar.dart';
import 'agent_center_screen.dart';
import 'automation_screen.dart';
import 'developer_diagnostics_screen.dart';
import 'knowledge_hub_screen.dart';
import 'memory_vault_screen.dart';
import 'pc_control_screen.dart';
import 'security_screen.dart';
import 'smart_notes_screen.dart';
import 'smart_planner_screen.dart';
import 'tasks_reminders_screen.dart';
import 'vision_screen.dart';
import 'voice_screen.dart';

class DashboardScreen extends StatefulWidget {
  const DashboardScreen({super.key});

  @override
  State<DashboardScreen> createState() => _DashboardScreenState();
}

class _DashboardScreenState extends State<DashboardScreen> {
  int _bottomNavIndex = 0;
  bool _hasOverlayPerm = true;

  @override
  void initState() {
    super.initState();
    _checkOverlayPermission();
    Future.delayed(const Duration(milliseconds: 600), () {
      VoiceService().speakStartupGreeting();
    });
  }

  Future<void> _checkOverlayPermission() async {
    final granted = await DynamicIslandBridge().hasOverlayPermission();
    if (mounted) {
      setState(() => _hasOverlayPerm = granted);
    }
  }

  Future<void> _confirmPowerOff() async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Power Off PENTHER?'),
        content: const Text(
          'This stops the microphone, background Dynamic Island, and all services to save battery and keep your phone secure.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Cancel'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: UgiTheme.rose),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Power Off'),
          ),
        ],
      ),
    );
    if (confirm == true) {
      await DynamicIslandBridge().powerOffApp();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: JarvisAppBar(
        onLanguageTap: _showLanguageDialog,
        actions: [
          IconButton(
            icon: const Icon(Icons.shield_outlined, size: 19, color: UgiTheme.cyan),
            tooltip: 'Security',
            constraints: const BoxConstraints(minWidth: 34, minHeight: 34),
            padding: const EdgeInsets.all(4),
            onPressed: () {
              Navigator.push(context, MaterialPageRoute(builder: (_) => const SecurityScreen()));
            },
          ),
          IconButton(
            icon: const Icon(Icons.tune_outlined, size: 19, color: UgiTheme.amber),
            tooltip: 'Diagnostics',
            constraints: const BoxConstraints(minWidth: 34, minHeight: 34),
            padding: const EdgeInsets.all(4),
            onPressed: () {
              Navigator.push(context, MaterialPageRoute(builder: (_) => const DeveloperDiagnosticsScreen()));
            },
          ),
          IconButton(
            icon: const Icon(Icons.power_settings_new_rounded, size: 20, color: UgiTheme.rose),
            tooltip: 'Power Off PENTHER',
            constraints: const BoxConstraints(minWidth: 34, minHeight: 34),
            padding: const EdgeInsets.all(4),
            onPressed: _confirmPowerOff,
          ),
        ],
      ),
      body: _buildDashboardContent(),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _bottomNavIndex,
        onTap: (index) {
          setState(() {
            _bottomNavIndex = index;
          });
          if (index == 1) {
            Navigator.push(context, MaterialPageRoute(builder: (_) => const VoiceScreen()));
          } else if (index == 2) {
            Navigator.push(context, MaterialPageRoute(builder: (_) => const VisionScreen()));
          } else if (index == 3) {
            Navigator.push(context, MaterialPageRoute(builder: (_) => const MemoryVaultScreen()));
          } else if (index == 4) {
            Navigator.push(context, MaterialPageRoute(builder: (_) => const AgentCenterScreen()));
          }
        },
        items: const [
          BottomNavigationBarItem(icon: Icon(Icons.dashboard_outlined), activeIcon: Icon(Icons.dashboard), label: 'DASHBOARD'),
          BottomNavigationBarItem(icon: Icon(Icons.mic_none), activeIcon: Icon(Icons.mic), label: 'VOICE AI'),
          BottomNavigationBarItem(icon: Icon(Icons.camera_alt_outlined), activeIcon: Icon(Icons.camera_alt), label: 'VISION'),
          BottomNavigationBarItem(icon: Icon(Icons.inventory_2_outlined), activeIcon: Icon(Icons.inventory_2), label: 'MEMORY'),
          BottomNavigationBarItem(icon: Icon(Icons.hub_outlined), activeIcon: Icon(Icons.hub), label: 'AGENTS'),
        ],
      ),
    );
  }

  Widget _buildDashboardContent() {
    return RefreshIndicator(
      onRefresh: () async {
        await DeviceIntelligenceService().refreshTelemetry();
        await ProactiveAssistantService().evaluateContext();
      },
      child: SingleChildScrollView(
        physics: const BouncingScrollPhysics(),
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            if (!_hasOverlayPerm) ...[
              GlassCard(
                borderColor: UgiTheme.cyan.withValues(alpha: 0.45),
                padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
                child: Row(
                  children: [
                    const Icon(Icons.picture_in_picture_alt_rounded, color: UgiTheme.cyan, size: 20),
                    const SizedBox(width: 10),
                    const Expanded(
                      child: Text(
                        'Enable "Appear on top" for iPhone-style Dynamic Island when minimized.',
                        style: TextStyle(fontSize: 11.5, color: UgiTheme.textPrimary),
                      ),
                    ),
                    const SizedBox(width: 8),
                    ElevatedButton(
                      style: ElevatedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                      ),
                      onPressed: () async {
                        await DynamicIslandBridge().requestOverlayPermission();
                        await Future.delayed(const Duration(seconds: 1));
                        _checkOverlayPermission();
                      },
                      child: const Text('Enable', style: TextStyle(fontSize: 12)),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 12),
            ],
            _buildAvatarStage(),
            const SizedBox(height: 12),
            _buildProactiveCards(),
            const SizedBox(height: 8),
            _buildQuickActions(),
            const SizedBox(height: 12),
            _buildTelemetryGrid(),
            const SizedBox(height: 16),
            _buildLiveTaskAndMemoryCards(),
            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  Widget _buildAvatarStage() {
    return GlassCard(
      padding: const EdgeInsets.all(16),
      borderColor: UgiTheme.cyan.withValues(alpha: 0.3),
      hasGlow: true,
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Row(
                children: [
                  const Icon(Icons.bubble_chart, size: 16, color: UgiTheme.cyan),
                  const SizedBox(width: 6),
                  Text(
                    'AI CORE INTERFACE',
                    style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.cyan),
                  ),
                ],
              ),
              StreamBuilder<AvatarDisplayMode>(
                stream: UgiCore().avatarModeStream,
                initialData: UgiCore().avatarMode,
                builder: (context, snap) {
                  final mode = snap.data ?? AvatarDisplayMode.holographicOrb;
                  return InkWell(
                    onTap: () {
                      final nextMode = mode == AvatarDisplayMode.holographicOrb
                          ? AvatarDisplayMode.digitalHuman3D
                          : AvatarDisplayMode.holographicOrb;
                      UgiCore().setAvatarMode(nextMode);
                    },
                    borderRadius: BorderRadius.circular(8),
                    child: Container(
                      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: UgiTheme.surfaceLight,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: UgiTheme.surfaceBorder),
                      ),
                      child: Row(
                        children: [
                          Icon(
                            mode == AvatarDisplayMode.holographicOrb ? Icons.person_outline : Icons.adjust,
                            size: 13,
                            color: UgiTheme.amber,
                          ),
                          const SizedBox(width: 4),
                          Text(
                            mode == AvatarDisplayMode.holographicOrb ? '3D AVATAR' : 'ORB MODE',
                            style: const TextStyle(fontSize: 9, fontWeight: FontWeight.bold, color: UgiTheme.amber),
                          ),
                        ],
                      ),
                    ),
                  );
                },
              ),
            ],
          ),
          const SizedBox(height: 12),
          StreamBuilder<AvatarDisplayMode>(
            stream: UgiCore().avatarModeStream,
            initialData: UgiCore().avatarMode,
            builder: (context, snap) {
              final mode = snap.data ?? AvatarDisplayMode.holographicOrb;
              return Center(
                child: mode == AvatarDisplayMode.holographicOrb
                    ? HolographicOrb(
                        size: 160,
                        onTap: () {
                          Navigator.push(context, MaterialPageRoute(builder: (_) => const VoiceScreen()));
                        },
                      )
                    : DigitalHumanAvatar(
                        height: 180,
                        onTap: () {
                          Navigator.push(context, MaterialPageRoute(builder: (_) => const VoiceScreen()));
                        },
                      ),
              );
            },
          ),
          const SizedBox(height: 8),
          StreamBuilder<VoiceState>(
            stream: VoiceService().stateStream,
            initialData: VoiceService().state,
            builder: (context, snap) {
              final state = snap.data ?? VoiceState.idle;
              String stateLabel = 'IDLE // STANDBY READY';
              Color stateColor = UgiTheme.textMuted;

              if (state == VoiceState.listening) {
                stateLabel = 'LISTENING // AUDIO RECEPTIVE';
                stateColor = UgiTheme.emerald;
              } else if (state == VoiceState.thinking) {
                stateLabel = 'THINKING // 8-AGENT MULTI-CORE ACTIVE';
                stateColor = UgiTheme.amber;
              } else if (state == VoiceState.speaking) {
                stateLabel = 'SPEAKING // SYNTHESIZING NEURAL AUDIO';
                stateColor = UgiTheme.cyan;
              }

              return Text(
                stateLabel,
                style: GoogleFonts.orbitron(fontSize: 10, fontWeight: FontWeight.bold, color: stateColor, letterSpacing: 1.2),
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _buildProactiveCards() {
    return StreamBuilder<List<ProactiveSuggestion>>(
      stream: ProactiveAssistantService().suggestionsStream,
      initialData: ProactiveAssistantService().currentSuggestions,
      builder: (context, snap) {
        final suggestions = snap.data ?? [];
        if (suggestions.isEmpty) return const SizedBox.shrink();

        final item = suggestions.first;
        return GlassCard(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          borderColor: UgiTheme.amber.withValues(alpha: 0.4),
          backgroundColor: UgiTheme.amber.withValues(alpha: 0.08),
          child: Row(
            children: [
              const Icon(Icons.auto_awesome, color: UgiTheme.amber, size: 20),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      item.title,
                      style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: UgiTheme.amber),
                    ),
                    Text(
                      item.description,
                      maxLines: 2,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 11, color: UgiTheme.textPrimary),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              OutlinedButton(
                style: OutlinedButton.styleFrom(
                  foregroundColor: UgiTheme.amber,
                  side: const BorderSide(color: UgiTheme.amber, width: 1),
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                ),
                onPressed: () {
                  if (item.iconType == 'task') {
                    Navigator.push(context, MaterialPageRoute(builder: (_) => const TasksRemindersScreen()));
                  } else if (item.iconType == 'pc') {
                    Navigator.push(context, MaterialPageRoute(builder: (_) => const PcControlScreen()));
                  }
                },
                child: Text(item.actionLabel, style: const TextStyle(fontSize: 10, fontWeight: FontWeight.bold)),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildQuickActions() {
    final actions = [
      QuickActionItem(
        label: 'Talk AI',
        icon: Icons.mic,
        color: UgiTheme.cyan,
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const VoiceScreen())),
      ),
      QuickActionItem(
        label: 'Vision',
        icon: Icons.camera_alt,
        color: UgiTheme.emerald,
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const VisionScreen())),
      ),
      QuickActionItem(
        label: 'Planner',
        icon: Icons.alt_route,
        color: UgiTheme.amber,
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const SmartPlannerScreen())),
      ),
      QuickActionItem(
        label: 'PC Sync',
        icon: Icons.laptop,
        color: UgiTheme.purple,
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const PcControlScreen())),
      ),
      QuickActionItem(
        label: 'Tasks',
        icon: Icons.check_circle_outline,
        color: UgiTheme.emerald,
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const TasksRemindersScreen())),
      ),
      QuickActionItem(
        label: 'Notes',
        icon: Icons.note_alt_outlined,
        color: UgiTheme.cyan,
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const SmartNotesScreen())),
      ),
      QuickActionItem(
        label: 'Knowledge',
        icon: Icons.menu_book,
        color: UgiTheme.amber,
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const KnowledgeHubScreen())),
      ),
      QuickActionItem(
        label: 'Routines',
        icon: Icons.schedule,
        color: UgiTheme.purple,
        onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const AutomationScreen())),
      ),
    ];

    return QuickActionBar(items: actions);
  }

  Widget _buildTelemetryGrid() {
    return Row(
      children: [
        Expanded(
          child: StreamBuilder<DeviceTelemetry>(
            stream: DeviceIntelligenceService().telemetryStream,
            initialData: DeviceIntelligenceService().currentTelemetry,
            builder: (context, snap) {
              final t = snap.data ?? DeviceTelemetry();
              return GlassCard(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Icon(t.isCharging ? Icons.bolt : Icons.battery_charging_full, size: 16, color: UgiTheme.emerald),
                        Text('${t.batteryLevel}%', style: const TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
                      ],
                    ),
                    const SizedBox(height: 4),
                    const Text('BATTERY', style: TextStyle(fontSize: 9, color: UgiTheme.textMuted, fontWeight: FontWeight.bold)),
                    Text(t.isCharging ? 'Charging' : 'Optimal', style: const TextStyle(fontSize: 10, color: UgiTheme.textSecondary)),
                  ],
                ),
              );
            },
          ),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: StreamBuilder<DeviceTelemetry>(
            stream: DeviceIntelligenceService().telemetryStream,
            initialData: DeviceIntelligenceService().currentTelemetry,
            builder: (context, snap) {
              final t = snap.data ?? DeviceTelemetry();
              return GlassCard(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Icon(Icons.wifi, size: 16, color: UgiTheme.cyan),
                        Text(t.networkType.split(' ').first, style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
                      ],
                    ),
                    const SizedBox(height: 4),
                    const Text('NETWORK', style: TextStyle(fontSize: 9, color: UgiTheme.textMuted, fontWeight: FontWeight.bold)),
                    Text(t.wifiName, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 10, color: UgiTheme.textSecondary)),
                  ],
                ),
              );
            },
          ),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: StreamBuilder<DesktopConnectionStatus>(
            stream: PcConnectionService().statusStream,
            initialData: PcConnectionService().status,
            builder: (context, snap) {
              final s = snap.data ?? DesktopConnectionStatus.disconnected;
              final isOnline = s == DesktopConnectionStatus.authenticated;
              return GlassCard(
                padding: const EdgeInsets.all(12),
                onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const PcControlScreen())),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Icon(Icons.desktop_windows, size: 16, color: isOnline ? UgiTheme.emerald : UgiTheme.rose),
                        Text(isOnline ? 'ON' : 'OFF', style: TextStyle(fontSize: 12, fontWeight: FontWeight.bold, color: isOnline ? UgiTheme.emerald : UgiTheme.rose)),
                      ],
                    ),
                    const SizedBox(height: 4),
                    const Text('PC LINK', style: TextStyle(fontSize: 9, color: UgiTheme.textMuted, fontWeight: FontWeight.bold)),
                    Text(isOnline ? 'Active Bridge' : 'Pair Desktop', style: const TextStyle(fontSize: 10, color: UgiTheme.textSecondary)),
                  ],
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildLiveTaskAndMemoryCards() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'ACTIVE MISSIONS & MEMORY STREAM',
              style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.textSecondary),
            ),
            InkWell(
              onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const MemoryVaultScreen())),
              child: const Text('View All', style: TextStyle(fontSize: 11, color: UgiTheme.cyan)),
            ),
          ],
        ),
        const SizedBox(height: 8),
        GlassCard(
          onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const TasksRemindersScreen())),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.check_circle_outline, size: 16, color: UgiTheme.emerald),
                  const SizedBox(width: 8),
                  Text('Priority Tasks', style: GoogleFonts.orbitron(fontSize: 12, fontWeight: FontWeight.bold)),
                ],
              ),
              const SizedBox(height: 8),
              StreamBuilder(
                stream: TaskReminderService().tasksStream,
                builder: (context, snap) {
                  return FutureBuilder(
                    future: TaskReminderService().getAllTasks(isCompleted: false),
                    builder: (context, taskSnap) {
                      final tasks = taskSnap.data ?? [];
                      if (tasks.isEmpty) {
                        return const Text('All tasks completed! Say "Remind me..." to add one.', style: TextStyle(fontSize: 11, color: UgiTheme.textMuted));
                      }
                      return Column(
                        children: tasks.take(2).map((t) {
                          return Padding(
                            padding: const EdgeInsets.symmetric(vertical: 4),
                            child: Row(
                              children: [
                                Container(
                                  width: 6,
                                  height: 6,
                                  decoration: BoxDecoration(
                                    shape: BoxShape.circle,
                                    color: t.priority == TaskPriority.urgent ? UgiTheme.rose : UgiTheme.amber,
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: Text(t.title, maxLines: 1, overflow: TextOverflow.ellipsis, style: const TextStyle(fontSize: 11)),
                                ),
                                Text(t.priority.label, style: const TextStyle(fontSize: 9, color: UgiTheme.textMuted)),
                              ],
                            ),
                          );
                        }).toList(),
                      );
                    },
                  );
                },
              ),
            ],
          ),
        ),
        const SizedBox(height: 8),
        GlassCard(
          onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const MemoryVaultScreen())),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.lock_outline, size: 16, color: UgiTheme.amber),
                  const SizedBox(width: 8),
                  Text('Encrypted Memory Vault', style: GoogleFonts.orbitron(fontSize: 12, fontWeight: FontWeight.bold)),
                ],
              ),
              const SizedBox(height: 6),
              FutureBuilder(
                future: MemoryVaultService().getAllMemories(),
                builder: (context, snap) {
                  final mems = snap.data ?? [];
                  if (mems.isEmpty) return const Text('No facts recorded yet.', style: TextStyle(fontSize: 11, color: UgiTheme.textMuted));
                  final first = mems.first;
                  return Text(
                    '${first.title}: ${first.content}',
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: const TextStyle(fontSize: 11, color: UgiTheme.textSecondary),
                  );
                },
              ),
            ],
          ),
        ),
      ],
    );
  }

  void _showLanguageDialog() {
    showDialog(
      context: context,
      builder: (context) {
        return AlertDialog(
          backgroundColor: UgiTheme.surface,
          title: Text('Select Assistant Language', style: GoogleFonts.orbitron(fontSize: 14, color: UgiTheme.cyan)),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: AssistantLanguage.values.map((lang) {
              final isSelected = VoiceService().currentLanguage == lang;
              return ListTile(
                title: Text('${lang.nativeLabel} (${lang.englishLabel})', style: TextStyle(color: isSelected ? UgiTheme.cyan : UgiTheme.textPrimary)),
                trailing: isSelected ? const Icon(Icons.check, color: UgiTheme.cyan) : null,
                onTap: () {
                  VoiceService().setLanguage(lang);
                  UgiCore().processUserInput('Language switched to ${lang.englishLabel}');
                  Navigator.pop(context);
                  setState(() {});
                },
              );
            }).toList(),
          ),
        );
      },
    );
  }
}
