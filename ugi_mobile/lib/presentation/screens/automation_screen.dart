import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/models/device_telemetry.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/automation_service.dart';
import '../../services/device_control_service.dart';
import '../../services/dynamic_island_service.dart';
import '../../services/proactive_assistant_service.dart';
import '../../services/voice_service.dart';
import '../widgets/glass_card.dart';
import '../widgets/hud_widgets.dart';

class AutomationScreen extends StatefulWidget {
  const AutomationScreen({super.key});

  @override
  State<AutomationScreen> createState() => _AutomationScreenState();
}

class _AutomationScreenState extends State<AutomationScreen> {
  String? _lastExecutionResult;
  final _appCtrl = TextEditingController();
  final _fieldHintCtrl = TextEditingController();
  final _fieldValueCtrl = TextEditingController();
  final _buttonCtrl = TextEditingController();

  @override
  void dispose() {
    _appCtrl.dispose();
    _fieldHintCtrl.dispose();
    _fieldValueCtrl.dispose();
    _buttonCtrl.dispose();
    super.dispose();
  }

  Future<void> _previewAndRunApprovedTask() async {
    final appName = _appCtrl.text.trim();
    final fieldHint = _fieldHintCtrl.text.trim();
    final fieldValue = _fieldValueCtrl.text.trim();
    final buttonText = _buttonCtrl.text.trim();

    if (appName.isEmpty && fieldValue.isEmpty && buttonText.isEmpty) {
      setState(() => _lastExecutionResult = 'ઓછામાં ઓછું એક કામ લખો (એપ નામ, ફોર્મ ટેક્સ્ટ, અથવા બટન).');
      return;
    }

    if ((fieldValue.isNotEmpty || buttonText.isNotEmpty) &&
        !(await DynamicIslandBridge().isScreenReaderEnabled())) {
      if (!mounted) return;
      setState(() => _lastExecutionResult = 'ફોર્મ ભરવા માટે Accessibility માં PENTHER Screen Understanding ચાલુ કરો.');
      await DynamicIslandBridge().openScreenReaderSettings();
      return;
    }

    final steps = <String>[];
    if (appName.isNotEmpty) steps.add('1. એપ ખોલવી: "$appName"');
    if (fieldValue.isNotEmpty) {
      steps.add('${steps.length + 1}. ફોર્મમાં લખવું (${fieldHint.isEmpty ? "પ્રથમ ખાનું" : fieldHint}): "$fieldValue"');
    }
    if (buttonText.isNotEmpty) steps.add('${steps.length + 1}. બટન દબાવવું: "$buttonText"');

    if (!mounted) return;
    final approved = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: UgiTheme.surface,
        title: Text(
          'તમારી મંજૂરી જોઈએ છે',
          style: GoogleFonts.orbitron(fontSize: 13, fontWeight: FontWeight.bold, color: UgiTheme.cyan),
        ),
        content: Text(
          'PENTHER નીચેના પગલાં ભરશે:\n\n${steps.join('\n')}\n\nશું તમે મંજૂરી આપો છો?',
          style: const TextStyle(fontSize: 12.5, color: UgiTheme.textPrimary),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('CANCEL', style: TextStyle(color: UgiTheme.rose)),
          ),
          ElevatedButton(
            style: ElevatedButton.styleFrom(backgroundColor: UgiTheme.emerald, foregroundColor: Colors.black),
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('APPROVE & RUN'),
          ),
        ],
      ),
    );

    if (approved != true) {
      if (mounted) setState(() => _lastExecutionResult = 'ટાસ્ક રદ કરવામાં આવ્યો (મંજૂરી ન મળી).');
      return;
    }

    final logs = <String>[];
    if (appName.isNotEmpty) {
      final launched = await DeviceControlService().openApp(appName);
      if (launched == null) {
        if (mounted) setState(() => _lastExecutionResult = 'એપ "$appName" ફોનમાં મળી નથી.');
        return;
      }
      logs.add('$launched ખોલ્યું');
      if (fieldValue.isNotEmpty || buttonText.isNotEmpty) {
        await Future.delayed(const Duration(milliseconds: 1400));
      }
    }
    if (fieldValue.isNotEmpty) {
      final ok = await DynamicIslandBridge().fillFormField(
        fieldHint: fieldHint.isEmpty ? null : fieldHint,
        value: fieldValue,
      );
      logs.add(ok ? 'ફોર્મમાં "$fieldValue" ભર્યું' : 'ફોર્મ ફિલ્ડ મળ્યું નહીં');
      if (buttonText.isNotEmpty) {
        await Future.delayed(const Duration(milliseconds: 450));
      }
    }
    if (buttonText.isNotEmpty) {
      final ok = await DynamicIslandBridge().clickScreenButton(buttonText);
      logs.add(ok ? '"$buttonText" બટન દબાવ્યું' : '"$buttonText" બટન મળ્યું નહીં');
    }

    final summary = logs.join(' • ');
    if (mounted) setState(() => _lastExecutionResult = summary);
    await ProactiveAssistantService().notifyTaskProgress('AI TASK DONE', summary);
    await VoiceService().speak(summary);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('AUTOMATION CENTER', style: GoogleFonts.orbitron(fontSize: 16, fontWeight: FontWeight.bold)),
      ),
      body: HudBackground(
        child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          GlassCard(
            padding: const EdgeInsets.all(14),
            borderColor: UgiTheme.emerald.withValues(alpha: 0.3),
            child: Row(
              children: [
                const Icon(Icons.schedule_send, size: 28, color: UgiTheme.emerald),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'MOBILE ROUTINE ENGINE',
                        style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.emerald),
                      ),
                      const SizedBox(height: 2),
                      const Text(
                        'Executes safe Android routines without root, bypassing no security rules.',
                        style: TextStyle(fontSize: 11, color: UgiTheme.textSecondary),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          if (_lastExecutionResult != null) ...[
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: UgiTheme.emerald.withValues(alpha: 0.15),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: UgiTheme.emerald.withValues(alpha: 0.4)),
              ),
              child: Row(
                children: [
                  const Icon(Icons.check_circle, color: UgiTheme.emerald, size: 18),
                  const SizedBox(width: 8),
                  Expanded(
                    child: Text(_lastExecutionResult!, style: const TextStyle(fontSize: 12, color: UgiTheme.emerald)),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
          ],
          const SizedBox(height: 16),
          Text(
            'AI TASK AUTOMATION (APPROVAL-BASED)',
            style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.cyan),
          ),
          const SizedBox(height: 8),
          GlassCard(
            borderColor: UgiTheme.cyan.withValues(alpha: 0.35),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                TextField(
                  controller: _appCtrl,
                  style: const TextStyle(fontSize: 13),
                  decoration: const InputDecoration(
                    labelText: 'App Name (દા.ત. Chrome, WhatsApp, Settings)',
                    isDense: true,
                  ),
                ),
                const SizedBox(height: 8),
                Row(
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _fieldHintCtrl,
                        style: const TextStyle(fontSize: 13),
                        decoration: const InputDecoration(
                          labelText: 'Field Hint (Optional)',
                          isDense: true,
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: TextField(
                        controller: _fieldValueCtrl,
                        style: const TextStyle(fontSize: 13),
                        decoration: const InputDecoration(
                          labelText: 'Form Text to Fill',
                          isDense: true,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 8),
                TextField(
                  controller: _buttonCtrl,
                  style: const TextStyle(fontSize: 13),
                  decoration: const InputDecoration(
                    labelText: 'Button to Tap (Optional, દા.ત. Search, Next)',
                    isDense: true,
                  ),
                ),
                const SizedBox(height: 12),
                HudButton(
                  label: 'PREVIEW & APPROVE TASK',
                  icon: Icons.verified_user_outlined,
                  filled: true,
                  onPressed: _previewAndRunApprovedTask,
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Text('SMART PHONE MODES', style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.textSecondary)),
          const SizedBox(height: 8),
          StreamBuilder<SmartPhoneMode>(
            stream: DeviceControlService().modeStream,
            initialData: DeviceControlService().activeMode,
            builder: (context, snap) {
              final active = snap.data ?? SmartPhoneMode.normal;
              return GlassCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Wrap(
                      spacing: 8,
                      runSpacing: 8,
                      children: [
                        _modeChip(SmartPhoneMode.normal, 'Normal', Icons.smartphone_rounded, UgiTheme.cyan, active),
                        _modeChip(SmartPhoneMode.driving, 'Driving', Icons.directions_car_rounded, UgiTheme.emerald, active),
                        _modeChip(SmartPhoneMode.sleep, 'Sleep', Icons.bedtime_rounded, UgiTheme.purple, active),
                        _modeChip(SmartPhoneMode.meeting, 'Meeting', Icons.groups_rounded, UgiTheme.amber, active),
                      ],
                    ),
                    const Divider(height: 22),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Expanded(
                          child: Text('Flashlight (Torch)', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
                        ),
                        Switch(
                          value: DeviceControlService().flashlightOn,
                          activeThumbColor: UgiTheme.amber,
                          onChanged: (val) async {
                            await DeviceControlService().toggleFlashlight(on: val);
                            if (mounted) setState(() {});
                          },
                        ),
                      ],
                    ),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Expanded(
                          child: Text('Shake to Activate Voice', style: TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
                        ),
                        Switch(
                          value: DeviceControlService().shakeEnabled,
                          activeThumbColor: UgiTheme.cyan,
                          onChanged: (val) async {
                            await DeviceControlService().setShakeEnabled(val);
                            if (mounted) setState(() {});
                          },
                        ),
                      ],
                    ),
                    const SizedBox(height: 8),
                    SizedBox(
                      width: double.infinity,
                      child: OutlinedButton.icon(
                        icon: const Icon(Icons.notifications_active_rounded, size: 16),
                        label: const Text('Read Notification Summary (Gujarati)'),
                        onPressed: () async {
                          final summary = await DeviceControlService().buildNotificationSummary(lang: 'gu');
                          if (!mounted) return;
                          setState(() => _lastExecutionResult = summary);
                          await VoiceService().speak(summary);
                        },
                      ),
                    ),
                  ],
                ),
              );
            },
          ),
          const SizedBox(height: 16),
          Text('SYSTEM ROUTINES', style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.textSecondary)),
          const SizedBox(height: 8),
          StreamBuilder<List<RoutineItem>>(
            stream: AutomationService().routineStream,
            initialData: AutomationService().routines,
            builder: (context, snap) {
              final routines = snap.data ?? [];

              return Column(
                children: routines.map((r) {
                  return GlassCard(
                    margin: const EdgeInsets.only(bottom: 12),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Row(
                              children: [
                                const Icon(Icons.flash_on, size: 18, color: UgiTheme.amber),
                                const SizedBox(width: 8),
                                Text(r.name, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
                              ],
                            ),
                            Switch(
                              value: r.isEnabled,
                              activeThumbColor: UgiTheme.emerald,
                              onChanged: (_) {
                                AutomationService().toggleRoutine(r.id);
                              },
                            ),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(r.description, style: const TextStyle(fontSize: 11, color: UgiTheme.textSecondary)),
                        const SizedBox(height: 8),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Row(
                              children: [
                                const Icon(Icons.alarm, size: 12, color: UgiTheme.cyan),
                                const SizedBox(width: 4),
                                Text(r.triggerTime, style: const TextStyle(fontSize: 10, color: UgiTheme.cyan, fontWeight: FontWeight.bold)),
                                const SizedBox(width: 8),
                                Text('${r.steps.length} Steps', style: const TextStyle(fontSize: 10, color: UgiTheme.textMuted)),
                              ],
                            ),
                            ElevatedButton(
                              style: ElevatedButton.styleFrom(
                                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                              ),
                              onPressed: () async {
                                final res = await AutomationService().executeRoutine(r.id);
                                setState(() {
                                  _lastExecutionResult = res;
                                });
                              },
                              child: const Text('RUN NOW', style: TextStyle(fontSize: 10)),
                            ),
                          ],
                        ),
                      ],
                    ),
                  );
                }).toList(),
              );
            },
          ),
        ],
      ),
    ),
    );
  }

  Widget _modeChip(
    SmartPhoneMode mode,
    String label,
    IconData icon,
    Color color,
    SmartPhoneMode active,
  ) {
    final isSelected = mode == active;
    return ChoiceChip(
      avatar: Icon(icon, size: 15, color: isSelected ? Colors.black : color),
      label: Text(
        label,
        style: TextStyle(
          fontSize: 12,
          fontWeight: FontWeight.w600,
          color: isSelected ? Colors.black : UgiTheme.textPrimary,
        ),
      ),
      selected: isSelected,
      selectedColor: color,
      backgroundColor: UgiTheme.surfaceLight,
      onSelected: (_) async {
        final msg = await DeviceControlService().applySmartMode(mode, lang: 'gu');
        if (!mounted) return;
        setState(() => _lastExecutionResult = msg);
        await VoiceService().speak(msg);
      },
    );
  }
}
