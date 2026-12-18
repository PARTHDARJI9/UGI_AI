import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/models/device_telemetry.dart';
import '../../core/theme/ugi_theme.dart';
import '../../services/automation_service.dart';
import '../widgets/glass_card.dart';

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
      body: ListView(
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
    );
  }
}
