import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:http/http.dart' as http;
import '../../main.dart';
import '../widgets/siri_live_overlay.dart';
import '../../core/constants/ugi_constants.dart';
import '../../core/models/device_telemetry.dart';
import '../../core/theme/ugi_theme.dart';
import '../../core/ugi_core.dart';
import '../../services/device_control_service.dart';
import '../../services/device_intelligence_service.dart';
import '../../services/dynamic_island_service.dart';
import '../../services/notes_service.dart';
import '../../services/pc_connection_service.dart';
import '../../services/proactive_assistant_service.dart';
import '../../services/task_reminder_service.dart';
import '../../services/voice_service.dart';
import '../widgets/holographic_orb.dart';
import '../widgets/hud_widgets.dart';
import '../widgets/jarvis_app_bar.dart';
import 'agent_center_screen.dart';
import 'automation_screen.dart';
import 'developer_diagnostics_screen.dart';
import 'knowledge_hub_screen.dart';
import 'pc_control_screen.dart';
import 'security_screen.dart';
import 'smart_notes_screen.dart';
import 'smart_planner_screen.dart';
import 'tasks_reminders_screen.dart';
import 'vault_lock_screen.dart';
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
  bool _hasScreenReaderPerm = false;
  bool _holdListening = false;
  String _holdTranscript = '';
  StreamSubscription<void>? _shakeSub;
  bool _voiceModalOpen = false;
  String _weatherSummary = 'GPS / Offline';
  bool _loadingWeather = false;
  int _pendingTasksCount = 0;
  int _expenseNotesCount = 0;

  @override
  void initState() {
    super.initState();
    _checkOverlayPermission();
    _refreshWeather();
    _refreshBriefingCounts();
    Future.delayed(const Duration(milliseconds: 600), () {
      VoiceService().speakStartupGreeting();
    });
    _shakeSub = DeviceControlService().shakeStream.listen((_) {
      if (!mounted || _voiceModalOpen) return;
      _voiceModalOpen = true;
      Navigator.push(
        context,
        MaterialPageRoute(builder: (_) => const VoiceScreen(autoStartListening: true)),
      ).then((_) => _voiceModalOpen = false);
    });
    VoiceService().onWakeWordDetected = () async {
      final ctx = pentherNavigatorKey.currentContext;
      if (ctx == null || _voiceModalOpen) return;
      _voiceModalOpen = true;
      await SiriLiveOverlay.show(ctx);
      _voiceModalOpen = false;
    };
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      final hadPending = await DynamicIslandBridge().consumePendingWake();
      if (hadPending && mounted) {
        VoiceService().onWakeWordDetected?.call();
      }
    });
  }

  @override
  void dispose() {
    _shakeSub?.cancel();
    super.dispose();
  }

  Future<void> _checkOverlayPermission() async {
    final granted = await DynamicIslandBridge().hasOverlayPermission();
    final screenGranted = await DynamicIslandBridge().isScreenReaderEnabled();
    if (mounted) {
      setState(() {
        _hasOverlayPerm = granted;
        _hasScreenReaderPerm = screenGranted;
      });
    }
  }

  Future<void> _refreshBriefingCounts() async {
    try {
      final tasks = await TaskReminderService().getAllTasks();
      final notes = await NotesService().getAllNotes();
      if (mounted) {
        setState(() {
          _pendingTasksCount = tasks.where((t) => !t.isCompleted).length;
          _expenseNotesCount = notes.where((n) => n.category == 'Expense').length;
        });
      }
    } catch (_) {}
  }

  Future<void> _refreshWeather() async {
    if (_loadingWeather) return;
    if (mounted) setState(() => _loadingWeather = true);
    try {
      if (DeviceIntelligenceService().currentTelemetry.networkType == 'Offline') {
        if (mounted) setState(() => _weatherSummary = 'Offline');
        return;
      }
      final loc = await DeviceControlService().getCurrentLocation();
      if (loc['ok'] == true && loc['lat'] != null && loc['lon'] != null) {
        final uri = Uri.https('api.open-meteo.com', '/v1/forecast', {
          'latitude': '${loc['lat']}',
          'longitude': '${loc['lon']}',
          'current_weather': 'true',
        });
        final resp = await http.get(uri).timeout(const Duration(seconds: 4));
        if (resp.statusCode == 200) {
          final data = jsonDecode(resp.body) as Map<String, dynamic>;
          final cw = data['current_weather'] as Map<String, dynamic>?;
          final temp = cw?['temperature'];
          final wind = cw?['windspeed'];
          if (temp != null && mounted) {
            setState(() => _weatherSummary = '$temp°C • Wind ${wind ?? '--'} km/h');
            return;
          }
        }
      }
      if (mounted) setState(() => _weatherSummary = 'GPS / Unavailable');
    } catch (_) {
      if (mounted) setState(() => _weatherSummary = 'Unavailable');
    } finally {
      if (mounted) setState(() => _loadingWeather = false);
    }
  }

  Future<void> _speakDailyBriefing() async {
    final bat = DeviceIntelligenceService().currentTelemetry.batteryLevel;
    final tasks = await TaskReminderService().getAllTasks();
    final pendingCount = tasks.where((t) => !t.isCompleted).length;
    final notes = await NotesService().getAllNotes();
    final expCount = notes.where((n) => n.category == 'Expense').length;
    final briefing = 'નમસ્તે પાર્થ! આજનું બ્રીફિંગ: ફોનની બેટરી $bat% છે, '
        'હવામાન $_weatherSummary છે, $pendingCount પેન્ડિંગ ટાસ્ક બાકી છે '
        'અને $expCount ખર્ચની નોટ સેવ છે.';
    await VoiceService().speak(briefing, lang: AssistantLanguage.gujarati);
  }

  void _showThemeAndVoiceSheet() {
    showModalBottomSheet(
      context: context,
      backgroundColor: UgiTheme.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(12)),
      ),
      builder: (ctx) {
        return StatefulBuilder(
          builder: (ctx, setSheetState) {
            return Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const HudHeader(title: 'HUD THEME & VOICE TUNER', code: 'CUSTOMIZE'),
                  const SizedBox(height: 14),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: UgiTheme.accentPresets.map((preset) {
                      final color = preset['color'] as Color;
                      final name = preset['name'] as String;
                      final selected = UgiTheme.accentNotifier.value == color;
                      return ChoiceChip(
                        label: Text(name, style: UgiTheme.monoStyle(size: 10.5, color: selected ? Colors.black : UgiTheme.textPrimary)),
                        selected: selected,
                        selectedColor: color,
                        backgroundColor: UgiTheme.surfaceLight,
                        onSelected: (_) {
                          UgiTheme.accentNotifier.value = color;
                          setSheetState(() {});
                          setState(() {});
                        },
                      );
                    }).toList(),
                  ),
                  const SizedBox(height: 16),
                  Text('Voice Speed: ${VoiceService().speechRate.toStringAsFixed(2)}', style: UgiTheme.monoStyle(size: 11, color: UgiTheme.textSecondary)),
                  Slider(
                    value: VoiceService().speechRate,
                    min: 0.3,
                    max: 0.85,
                    activeColor: UgiTheme.accentNotifier.value,
                    onChanged: (v) async {
                      await VoiceService().setVoiceTuning(rate: v);
                      setSheetState(() {});
                    },
                  ),
                  Text('Voice Pitch: ${VoiceService().pitch.toStringAsFixed(2)}', style: UgiTheme.monoStyle(size: 11, color: UgiTheme.textSecondary)),
                  Slider(
                    value: VoiceService().pitch,
                    min: 0.7,
                    max: 1.4,
                    activeColor: UgiTheme.accentNotifier.value,
                    onChanged: (v) async {
                      await VoiceService().setVoiceTuning(pitch: v);
                      setSheetState(() {});
                    },
                  ),
                ],
              ),
            );
          },
        );
      },
    );
  }

  Future<void> _confirmPowerOff() async {
    final choice = await showDialog<String>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: UgiTheme.surface,
        title: Text('POWER OFF PENTHER?', style: UgiTheme.headingStyle(size: 14, color: UgiTheme.rose)),
        content: Text(
          '• Standby Mode: એપ બંધ થશે, પણ "Hey Panther" બોલવાથી તરત જાગશે.\n'
          '• Full Power Off: માઇક્રોફોન અને બધી સેવાઓ 100% બંધ થશે.',
          style: UgiTheme.monoStyle(size: 11.5, color: UgiTheme.textSecondary),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, 'cancel'),
            child: const Text('CANCEL'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: UgiTheme.cyan.withValues(alpha: 0.2),
              foregroundColor: UgiTheme.cyan,
              side: const BorderSide(color: UgiTheme.cyan),
            ),
            onPressed: () => Navigator.pop(ctx, 'standby'),
            child: const Text('STANDBY (HEY PENTHER)'),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: UgiTheme.rose.withValues(alpha: 0.2),
              foregroundColor: UgiTheme.rose,
              side: const BorderSide(color: UgiTheme.rose),
            ),
            onPressed: () => Navigator.pop(ctx, 'full'),
            child: const Text('FULL OFF'),
          ),
        ],
      ),
    );
    if (choice == 'standby') {
      await DynamicIslandBridge().powerOffApp(keepWake: true);
    } else if (choice == 'full') {
      await DynamicIslandBridge().powerOffApp(keepWake: false);
    }
  }

  void _showLanguageSelector() {
    showModalBottomSheet(
      context: context,
      backgroundColor: UgiTheme.surface,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(8)),
      ),
      builder: (ctx) {
        return Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const HudHeader(title: 'VOICE & AI LANGUAGE', code: 'LOCALE'),
              const SizedBox(height: 12),
              ...AssistantLanguage.values.map((lang) {
                final isSelected = VoiceService().currentLanguage == lang;
                return ListTile(
                  leading: Icon(
                    Icons.record_voice_over,
                    color: isSelected ? UgiTheme.cyan : UgiTheme.textMuted,
                  ),
                  title: Text(
                    '${lang.nativeLabel} (${lang.englishLabel})',
                    style: UgiTheme.monoStyle(
                      size: 13,
                      color: isSelected ? UgiTheme.cyan : UgiTheme.textPrimary,
                      weight: isSelected ? FontWeight.bold : FontWeight.normal,
                    ),
                  ),
                  trailing: isSelected ? const Icon(Icons.check_circle, color: UgiTheme.cyan) : null,
                  onTap: () {
                    VoiceService().setLanguage(lang);
                    Navigator.pop(ctx);
                    setState(() {});
                  },
                );
              }),
            ],
          ),
        );
      },
    );
  }

  void _push(Widget screen) {
    Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
  }

  Future<void> _startHoldToTalk() async {
    HapticFeedback.mediumImpact();
    setState(() {
      _holdListening = true;
      _holdTranscript = '';
    });
    await VoiceService().startListening(
      onResult: (text, isFinal) {
        if (mounted) {
          setState(() => _holdTranscript = text);
        }
      },
    );
  }

  Future<void> _endHoldToTalk() async {
    if (!_holdListening) return;
    HapticFeedback.lightImpact();
    await VoiceService().stopListening();
    final cmd = _holdTranscript.trim();
    if (mounted) {
      setState(() {
        _holdListening = false;
        _holdTranscript = '';
      });
    }
    if (cmd.isNotEmpty) {
      await UgiCore().processUserInput(cmd);
    }
  }

  String _timeGreeting() {
    final h = DateTime.now().hour;
    if (h >= 5 && h < 12) return 'શુભ સવાર // GOOD MORNING';
    if (h >= 12 && h < 17) return 'શુભ બપોર // GOOD AFTERNOON';
    if (h >= 17 && h < 21) return 'શુભ સાંજ // GOOD EVENING';
    return 'શુભ રાત્રિ // GOOD NIGHT';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: JarvisAppBar(
        onLanguageTap: _showLanguageSelector,
        actions: [
          IconButton(
            tooltip: 'Theme & Voice',
            icon: Icon(Icons.palette_outlined, size: 20, color: UgiTheme.accentNotifier.value),
            onPressed: _showThemeAndVoiceSheet,
          ),
          IconButton(
            tooltip: 'Security',
            icon: const Icon(Icons.shield_outlined, size: 20, color: UgiTheme.cyan),
            onPressed: () => _push(const SecurityScreen()),
          ),
          IconButton(
            tooltip: 'Diagnostics',
            icon: const Icon(Icons.tune, size: 20, color: UgiTheme.amber),
            onPressed: () => _push(const DeveloperDiagnosticsScreen()),
          ),
          IconButton(
            tooltip: 'Power Off PENTHER',
            icon: const Icon(Icons.power_settings_new_rounded, size: 20, color: UgiTheme.rose),
            onPressed: _confirmPowerOff,
          ),
        ],
      ),
      body: HudBackground(
        child: Stack(
          children: [
            Positioned.fill(
              child: Padding(
                padding: const EdgeInsets.only(bottom: 78),
                child: IndexedStack(
                  index: _bottomNavIndex,
                  children: [
                    _buildHomeHud(),
                    const AgentCenterScreen(),
                  ],
                ),
              ),
            ),

            if (_holdListening)
              Positioned(
                left: 20,
                right: 20,
                bottom: 96,
                child: HudPanel(
                  borderColor: UgiTheme.rose,
                  hasGlow: true,
                  child: Row(
                    children: [
                      const Icon(Icons.graphic_eq, color: UgiTheme.rose, size: 20),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          _holdTranscript.isEmpty ? 'LISTENING... RELEASE TO SEND' : _holdTranscript,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: UgiTheme.monoStyle(size: 11.5, color: UgiTheme.textPrimary),
                        ),
                      ),
                    ],
                  ),
                ),
              ),

            // Bottom Curved Arc Dock
            Positioned(
              left: 0,
              right: 0,
              bottom: 0,
              child: _buildCurvedArcDock(),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildHomeHud() {
    final screenW = MediaQuery.of(context).size.width;
    final dialSize = (screenW - 24).clamp(270.0, 340.0);

    return RefreshIndicator(
      color: UgiTheme.cyan,
      backgroundColor: UgiTheme.surface,
      onRefresh: () async {
        await DeviceIntelligenceService().refreshTelemetry();
        await ProactiveAssistantService().evaluateContext();
      },
      child: SingleChildScrollView(
        physics: const BouncingScrollPhysics(parent: AlwaysScrollableScrollPhysics()),
        padding: const EdgeInsets.fromLTRB(14, 10, 14, 18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (!_hasOverlayPerm) ...[
              HudPanel(
                borderColor: UgiTheme.cyan,
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
                child: Row(
                  children: [
                    const Icon(Icons.picture_in_picture_alt_rounded, color: UgiTheme.cyan, size: 18),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        'Enable "Appear on top" for Dynamic Island when minimized.',
                        style: UgiTheme.monoStyle(size: 10.5, color: UgiTheme.textSecondary),
                      ),
                    ),
                    const SizedBox(width: 8),
                    HudButton(
                      label: 'ENABLE',
                      height: 32,
                      onPressed: () async {
                        await DynamicIslandBridge().requestOverlayPermission();
                        await Future.delayed(const Duration(seconds: 1));
                        _checkOverlayPermission();
                      },
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 10),
            ],

            // TOP: Wake-Word Toggle + Floating AI Avatar Toggle + Avatar Mode Toggle
            Wrap(
              alignment: WrapAlignment.spaceBetween,
              runSpacing: 6,
              spacing: 6,
              children: [
                InkWell(
                  onTap: () async {
                    HapticFeedback.selectionClick();
                    final next = !VoiceService().wakeWordEnabled;
                    await VoiceService().setWakeWordEnabled(next);
                    if (mounted) setState(() {});
                    if (mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(
                          content: Text(
                            next
                                ? 'Hey PENTHER Wake Mode ON — "Hey PENTHER" બોલો!'
                                : 'Hey PENTHER Wake Mode OFF',
                          ),
                          duration: const Duration(seconds: 2),
                        ),
                      );
                    }
                  },
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(
                      color: UgiTheme.surface,
                      borderRadius: BorderRadius.circular(4),
                      border: Border.all(
                        color: VoiceService().wakeWordEnabled ? UgiTheme.emerald : UgiTheme.surfaceBorder,
                      ),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          Icons.hearing_rounded,
                          size: 13,
                          color: VoiceService().wakeWordEnabled ? UgiTheme.emerald : UgiTheme.textMuted,
                        ),
                        const SizedBox(width: 5),
                        Text(
                          VoiceService().wakeWordEnabled ? 'HEY PENTHER: ON' : 'HEY PENTHER: OFF',
                          style: UgiTheme.monoStyle(
                            size: 10,
                            color: VoiceService().wakeWordEnabled ? UgiTheme.emerald : UgiTheme.textMuted,
                            weight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                InkWell(
                  onTap: () async {
                    HapticFeedback.selectionClick();
                    final next = !DynamicIslandBridge().floatingAvatarEnabled;
                    final ok = await DynamicIslandBridge().setFloatingAvatarEnabled(next);
                    if (mounted) setState(() {});
                    if (mounted) {
                      ScaffoldMessenger.of(context).showSnackBar(
                        SnackBar(
                          content: Text(
                            !ok && next
                                ? 'પેહલા "Appear on top" પરમિશન ચાલુ કરો!'
                                : (DynamicIslandBridge().floatingAvatarEnabled
                                    ? 'Floating AI Avatar ON — દરેક એપ ઉપર દેખાશે (Tap = Voice, Hold = Menu)'
                                    : 'Floating AI Avatar OFF'),
                          ),
                          duration: const Duration(seconds: 2),
                        ),
                      );
                    }
                  },
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(
                      color: UgiTheme.surface,
                      borderRadius: BorderRadius.circular(4),
                      border: Border.all(
                        color: DynamicIslandBridge().floatingAvatarEnabled
                            ? UgiTheme.cyan
                            : UgiTheme.surfaceBorder,
                      ),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          Icons.face_retouching_natural_rounded,
                          size: 13,
                          color: DynamicIslandBridge().floatingAvatarEnabled
                              ? UgiTheme.cyan
                              : UgiTheme.textMuted,
                        ),
                        const SizedBox(width: 5),
                        Text(
                          DynamicIslandBridge().floatingAvatarEnabled
                              ? 'AI AVATAR: ON'
                              : 'AI AVATAR: OFF',
                          style: UgiTheme.monoStyle(
                            size: 10,
                            color: DynamicIslandBridge().floatingAvatarEnabled
                                ? UgiTheme.cyan
                                : UgiTheme.textMuted,
                            weight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                InkWell(
                  onTap: () async {
                    HapticFeedback.selectionClick();
                    await DynamicIslandBridge().openScreenReaderSettings();
                    await Future.delayed(const Duration(seconds: 1));
                    _checkOverlayPermission();
                  },
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(
                      color: UgiTheme.surface,
                      borderRadius: BorderRadius.circular(4),
                      border: Border.all(
                        color: _hasScreenReaderPerm ? UgiTheme.emerald : UgiTheme.surfaceBorder,
                      ),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          Icons.visibility_outlined,
                          size: 13,
                          color: _hasScreenReaderPerm ? UgiTheme.emerald : UgiTheme.textMuted,
                        ),
                        const SizedBox(width: 5),
                        Text(
                          _hasScreenReaderPerm ? 'SCREEN AI: ON' : 'SCREEN AI: OFF',
                          style: UgiTheme.monoStyle(
                            size: 10,
                            color: _hasScreenReaderPerm ? UgiTheme.emerald : UgiTheme.textMuted,
                            weight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                InkWell(
                  onTap: () async {
                    HapticFeedback.selectionClick();
                    final next = !DynamicIslandBridge().smartNotificationsEnabled;
                    await DynamicIslandBridge().setSmartNotificationsEnabled(next);
                    if (mounted) setState(() {});
                    if (next) {
                      await DynamicIslandBridge().showSmartNotification(
                        title: 'PENTHER • SMART NOTIFY',
                        message: 'કામ દરમિયાન નાની AI માહિતી હવે સ્ક્રીન પર મળશે.',
                      );
                    }
                  },
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                    decoration: BoxDecoration(
                      color: UgiTheme.surface,
                      borderRadius: BorderRadius.circular(4),
                      border: Border.all(
                        color: DynamicIslandBridge().smartNotificationsEnabled
                            ? UgiTheme.cyan
                            : UgiTheme.surfaceBorder,
                      ),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          Icons.notifications_active_outlined,
                          size: 13,
                          color: DynamicIslandBridge().smartNotificationsEnabled
                              ? UgiTheme.cyan
                              : UgiTheme.textMuted,
                        ),
                        const SizedBox(width: 5),
                        Text(
                          DynamicIslandBridge().smartNotificationsEnabled
                              ? 'SMART NOTIFY: ON'
                              : 'SMART NOTIFY: OFF',
                          style: UgiTheme.monoStyle(
                            size: 10,
                            color: DynamicIslandBridge().smartNotificationsEnabled
                                ? UgiTheme.cyan
                                : UgiTheme.textMuted,
                            weight: FontWeight.bold,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
                StreamBuilder<AvatarDisplayMode>(
                  stream: UgiCore().avatarModeStream,
                  initialData: UgiCore().avatarMode,
                  builder: (context, snap) {
                    final isRobot = snap.data == AvatarDisplayMode.digitalHuman3D;
                    return InkWell(
                      onTap: () {
                        HapticFeedback.selectionClick();
                        UgiCore().setAvatarMode(
                          isRobot ? AvatarDisplayMode.holographicOrb : AvatarDisplayMode.digitalHuman3D,
                        );
                      },
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
                        decoration: BoxDecoration(
                          color: UgiTheme.surface,
                          borderRadius: BorderRadius.circular(4),
                          border: Border.all(
                            color: isRobot ? UgiTheme.cyan : UgiTheme.surfaceBorder,
                          ),
                        ),
                        child: Row(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(
                              isRobot ? Icons.smart_toy_outlined : Icons.blur_circular_rounded,
                              size: 13,
                              color: UgiTheme.cyan,
                            ),
                            const SizedBox(width: 5),
                            Text(
                              isRobot ? '3D ROBOT' : 'SUN ORB',
                              style: UgiTheme.monoStyle(size: 10, color: UgiTheme.cyan, weight: FontWeight.bold),
                            ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
              ],
            ),
            const SizedBox(height: 4),
            Center(
              child: RadialDial(
                size: dialSize,
                isActive: _bottomNavIndex == 0,
                centerChild: HolographicOrb(
                  size: dialSize * 0.42,
                  onTap: () => _push(const VoiceScreen()),
                ),
                segments: [
                  RadialSegment(
                    label: 'AGENTS',
                    icon: Icons.hub_outlined,
                    color: UgiTheme.purple,
                    onTap: () => setState(() => _bottomNavIndex = 1),
                  ),
                  RadialSegment(
                    label: 'VISION',
                    icon: Icons.camera_alt_outlined,
                    color: UgiTheme.cyan,
                    onTap: () => _push(const VisionScreen()),
                  ),
                  RadialSegment(
                    label: 'VOICE',
                    icon: Icons.mic_none_rounded,
                    color: UgiTheme.emerald,
                    onTap: () => _push(const VoiceScreen()),
                  ),
                  RadialSegment(
                    label: 'PLANNER',
                    icon: Icons.alt_route_rounded,
                    color: UgiTheme.amber,
                    onTap: () => _push(const SmartPlannerScreen()),
                  ),
                  RadialSegment(
                    label: 'NOTES',
                    icon: Icons.note_alt_outlined,
                    color: UgiTheme.cyan,
                    onTap: () => _push(const SmartNotesScreen()),
                  ),
                  RadialSegment(
                    label: 'AUTO',
                    icon: Icons.bolt_rounded,
                    color: UgiTheme.rose,
                    onTap: () => _push(const AutomationScreen()),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 10),

            // JARVIS DAILY BRIEFING CARD
            ValueListenableBuilder<Color>(
              valueListenable: UgiTheme.accentNotifier,
              builder: (context, accent, _) {
                return HudPanel(
                  borderColor: accent,
                  hasGlow: true,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          const Expanded(child: HudHeader(title: 'JARVIS DAILY BRIEFING', code: 'LIVE')),
                          IconButton(
                            tooltip: 'Refresh Weather',
                            icon: Icon(Icons.refresh_rounded, size: 17, color: accent),
                            onPressed: _refreshWeather,
                          ),
                          HudButton(
                            label: 'READ',
                            height: 28,
                            onPressed: _speakDailyBriefing,
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        'Weather: $_weatherSummary',
                        style: UgiTheme.monoStyle(size: 11.5, color: UgiTheme.textPrimary),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Tasks: $_pendingTasksCount pending  •  Expenses: $_expenseNotesCount notes',
                        style: UgiTheme.monoStyle(size: 10.5, color: UgiTheme.textSecondary),
                      ),
                    ],
                  ),
                );
              },
            ),

            const SizedBox(height: 10),

            // MIDDLE: Time-of-day Greeting + Real Telemetry Readouts (No Fake Numbers)
            HudPanel(
              borderColor: UgiTheme.cyan,
              hasGlow: true,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  HudHeader(
                    title: _timeGreeting(),
                    code: 'LIVE TELEMETRY',
                  ),
                  const SizedBox(height: 10),
                  StreamBuilder<DeviceTelemetry>(
                    stream: DeviceIntelligenceService().telemetryStream,
                    initialData: DeviceIntelligenceService().currentTelemetry,
                    builder: (context, devSnap) {
                      final t = devSnap.data ?? DeviceTelemetry();
                      return StreamBuilder<DesktopConnectionStatus>(
                        stream: PcConnectionService().statusStream,
                        initialData: PcConnectionService().status,
                        builder: (context, pcConnSnap) {
                          final pcOnline = pcConnSnap.data == DesktopConnectionStatus.authenticated;
                          return StreamBuilder<DesktopSystemStatus>(
                            stream: PcConnectionService().pcStatusStream,
                            initialData: PcConnectionService().pcStatus,
                            builder: (context, pcSnap) {
                              final pc = pcSnap.data;
                              final ramLabel = (pcOnline && pc != null) ? '${pc.ramUsage.toStringAsFixed(0)}%' : 'N/A';
                              final cpuLabel = (pcOnline && pc != null) ? '${pc.cpuUsage.toStringAsFixed(0)}%' : 'N/A';

                              return Row(
                                children: [
                                  Expanded(
                                    child: _telemetryCell(
                                      'BATTERY',
                                      '${t.batteryLevel}%',
                                      t.isCharging ? 'CHARGING' : 'DISCHARGING',
                                      t.batteryLevel > 20 ? UgiTheme.emerald : UgiTheme.rose,
                                    ),
                                  ),
                                  const SizedBox(width: 6),
                                  Expanded(
                                    child: _telemetryCell(
                                      'NETWORK',
                                      t.networkType.split(' ').first.toUpperCase(),
                                      t.wifiName,
                                      UgiTheme.cyan,
                                    ),
                                  ),
                                  const SizedBox(width: 6),
                                  Expanded(
                                    child: _telemetryCell(
                                      'RAM',
                                      ramLabel,
                                      pcOnline ? 'PC LINK' : 'NO LINK',
                                      pcOnline ? UgiTheme.purple : UgiTheme.textMuted,
                                    ),
                                  ),
                                  const SizedBox(width: 6),
                                  Expanded(
                                    child: _telemetryCell(
                                      'CPU',
                                      cpuLabel,
                                      pcOnline ? 'PC LINK' : 'NO LINK',
                                      pcOnline ? UgiTheme.amber : UgiTheme.textMuted,
                                    ),
                                  ),
                                ],
                              );
                            },
                          );
                        },
                      );
                    },
                  ),
                ],
              ),
            ),

            const SizedBox(height: 12),

            // BELOW: Compact Module Shortcuts Grid
            const HudHeader(title: 'SYSTEM MODULES', code: '8 UNITS'),
            const SizedBox(height: 8),
            GridView.count(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              crossAxisCount: 4,
              crossAxisSpacing: 8,
              mainAxisSpacing: 8,
              childAspectRatio: 1.05,
              children: [
                _moduleTile('VISION', Icons.camera_alt_outlined, UgiTheme.cyan, () => _push(const VisionScreen())),
                _moduleTile('PLANNER', Icons.alt_route_rounded, UgiTheme.amber, () => _push(const SmartPlannerScreen())),
                _moduleTile('NOTES', Icons.note_alt_outlined, UgiTheme.cyan, () => _push(const SmartNotesScreen())),
                _moduleTile('TASKS', Icons.task_alt_rounded, UgiTheme.emerald, () => _push(const TasksRemindersScreen())),
                _moduleTile('AUTO', Icons.bolt_rounded, UgiTheme.rose, () => _push(const AutomationScreen())),
                _moduleTile('KNOW', Icons.hub_outlined, UgiTheme.purple, () => _push(const KnowledgeHubScreen())),
                _moduleTile('PC SYNC', Icons.laptop_mac_rounded, UgiTheme.cyan, () => _push(const PcControlScreen())),
                _moduleTile('SECURITY', Icons.shield_outlined, UgiTheme.rose, () => _push(const SecurityScreen())),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _telemetryCell(String label, String value, String sub, Color accent) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 7),
      decoration: BoxDecoration(
        color: UgiTheme.surfaceLight.withValues(alpha: 0.7),
        border: Border.all(color: accent.withValues(alpha: 0.3), width: 0.8),
        borderRadius: BorderRadius.circular(3),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: UgiTheme.monoStyle(size: 8.5, color: UgiTheme.textMuted)),
          const SizedBox(height: 2),
          Text(
            value,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: UgiTheme.monoStyle(size: 13, weight: FontWeight.w700, color: accent),
          ),
          Text(
            sub,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: UgiTheme.monoStyle(size: 8, color: UgiTheme.textMuted),
          ),
        ],
      ),
    );
  }

  Widget _moduleTile(String label, IconData icon, Color accent, VoidCallback onTap) {
    return HudPanel(
      padding: const EdgeInsets.all(6),
      borderColor: accent,
      onTap: onTap,
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(icon, size: 20, color: accent),
          const SizedBox(height: 4),
          Text(
            label,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: UgiTheme.monoStyle(size: 9.5, weight: FontWeight.w700, color: UgiTheme.textPrimary),
          ),
        ],
      ),
    );
  }

  Widget _buildCurvedArcDock() {
    return SizedBox(
      height: 78,
      child: Stack(
        alignment: Alignment.bottomCenter,
        children: [
          const Positioned.fill(
            child: RepaintBoundary(
              child: CustomPaint(painter: _ArcDockPainter()),
            ),
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(14, 0, 14, 10),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              crossAxisAlignment: CrossAxisAlignment.end,
              children: [
                _dockAction(
                  icon: Icons.home_outlined,
                  label: 'HUD',
                  active: _bottomNavIndex == 0,
                  onTap: () => setState(() => _bottomNavIndex = 0),
                ),
                _dockAction(
                  icon: Icons.hub_outlined,
                  label: 'AGENTS',
                  active: _bottomNavIndex == 1,
                  onTap: () => setState(() => _bottomNavIndex = 1),
                ),
                // Center Hold-to-Talk Mic
                GestureDetector(
                  onTap: () {
                    HapticFeedback.lightImpact();
                    _push(const VoiceScreen());
                  },
                  onLongPressStart: (_) => _startHoldToTalk(),
                  onLongPressEnd: (_) => _endHoldToTalk(),
                  child: Container(
                    width: 60,
                    height: 60,
                    decoration: BoxDecoration(
                      shape: BoxShape.circle,
                      color: _holdListening
                          ? UgiTheme.rose.withValues(alpha: 0.25)
                          : UgiTheme.cyan.withValues(alpha: 0.16),
                      border: Border.all(
                        color: _holdListening ? UgiTheme.rose : UgiTheme.cyan,
                        width: 1.8,
                      ),
                      boxShadow: [
                        BoxShadow(
                          color: (_holdListening ? UgiTheme.rose : UgiTheme.cyan).withValues(alpha: 0.35),
                          blurRadius: 16,
                        ),
                      ],
                    ),
                    child: Icon(
                      _holdListening ? Icons.graphic_eq : Icons.mic_rounded,
                      color: _holdListening ? UgiTheme.rose : UgiTheme.cyan,
                      size: 26,
                    ),
                  ),
                ),
                // Vault beside Hold-to-Talk
                _dockAction(
                  icon: Icons.lock_outline_rounded,
                  label: 'VAULT',
                  active: false,
                  accent: UgiTheme.rose,
                  onTap: () => _push(const VaultLockScreen()),
                ),
                _dockAction(
                  icon: Icons.laptop_mac_rounded,
                  label: 'PC',
                  active: false,
                  onTap: () => _push(const PcControlScreen()),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _dockAction({
    required IconData icon,
    required String label,
    required bool active,
    required VoidCallback onTap,
    Color accent = UgiTheme.cyan,
  }) {
    final c = active ? accent : UgiTheme.textMuted;
    return GestureDetector(
      onTap: () {
        HapticFeedback.selectionClick();
        onTap();
      },
      child: SizedBox(
        width: 54,
        height: 46,
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(icon, size: 20, color: c),
            const SizedBox(height: 2),
            Text(
              label,
              style: UgiTheme.monoStyle(size: 8.5, weight: FontWeight.w700, color: c),
            ),
          ],
        ),
      ),
    );
  }
}

class _ArcDockPainter extends CustomPainter {
  const _ArcDockPainter();

  @override
  void paint(Canvas canvas, Size size) {
    final path = Path()
      ..moveTo(0, 26)
      ..quadraticBezierTo(size.width * 0.5, -14, size.width, 26)
      ..lineTo(size.width, size.height)
      ..lineTo(0, size.height)
      ..close();

    canvas.drawPath(
      path,
      Paint()..color = UgiTheme.surface.withValues(alpha: 0.96),
    );

    final line = Path()
      ..moveTo(0, 26)
      ..quadraticBezierTo(size.width * 0.5, -14, size.width, 26);

    canvas.drawPath(
      line,
      Paint()
        ..color = UgiTheme.cyan.withValues(alpha: 0.45)
        ..style = PaintingStyle.stroke
        ..strokeWidth = 1.2,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
