import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/models/device_telemetry.dart';
import '../../core/theme/ugi_theme.dart';
import '../../core/ugi_core.dart';
import '../../services/automation_service.dart';
import '../../services/device_control_service.dart';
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
