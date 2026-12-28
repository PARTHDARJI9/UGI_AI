import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/models/plan_mission.dart';
import '../../core/planner_engine.dart';
import '../../core/theme/ugi_theme.dart';
import '../widgets/glass_card.dart';
import '../widgets/hud_widgets.dart';

class SmartPlannerScreen extends StatefulWidget {
  const SmartPlannerScreen({super.key});

  @override
  State<SmartPlannerScreen> createState() => _SmartPlannerScreenState();
}

class _SmartPlannerScreenState extends State<SmartPlannerScreen> {
  final TextEditingController _goalController = TextEditingController();

  void _handleCreateGoal() async {
    final goal = _goalController.text.trim();
    if (goal.isEmpty) return;
    _goalController.clear();
    await PlannerEngine().createPlan(goal);
    setState(() {});
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: UgiTheme.background,
      appBar: AppBar(
        title: Text('SMART PLANNER', style: GoogleFonts.orbitron(fontSize: 16, fontWeight: FontWeight.bold)),
      ),
      body: HudBackground(
        child: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // 1. Goal Input Box
            GlassCard(
              borderColor: UgiTheme.amber.withValues(alpha: 0.4),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      const Icon(Icons.alt_route, color: UgiTheme.amber, size: 18),
                      const SizedBox(width: 8),
                      Text('ENTER COMPLEX OBJECTIVE', style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.amber)),
                    ],
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _goalController,
                    decoration: const InputDecoration(
                      hintText: 'e.g. "Build multi-tier encrypted backup system"',
                    ),
                  ),
                  const SizedBox(height: 12),
                  SizedBox(
                    width: double.infinity,
                    child: ElevatedButton(
                      style: ElevatedButton.styleFrom(backgroundColor: UgiTheme.amber, foregroundColor: Colors.black),
                      onPressed: _handleCreateGoal,
                      child: const Text('DECONSTRUCT & SYNTHESIZE PLAN'),
                    ),
                  ),
                ],
              ),
            ),

            const SizedBox(height: 20),

            // 2. Active Missions List
            Text(
              'ACTIVE MISSIONS & EXECUTION TREES',
              style: GoogleFonts.orbitron(fontSize: 11, fontWeight: FontWeight.bold, color: UgiTheme.textSecondary),
            ),
            const SizedBox(height: 12),

            StreamBuilder<List<PlanMission>>(
              stream: PlannerEngine().missionsStream,
              initialData: PlannerEngine().activeMissions,
              builder: (context, snap) {
                final missions = snap.data ?? [];
                if (missions.isEmpty) {
                  return const Center(
                    child: Padding(
                      padding: EdgeInsets.all(32),
                      child: Text('No active missions. Enter a goal above.', style: TextStyle(color: UgiTheme.textMuted)),
                    ),
                  );
                }

                return Column(
                  children: missions.map((mission) {
                    return GlassCard(
                      margin: const EdgeInsets.only(bottom: 16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(
                                  mission.goal,
                                  style: const TextStyle(fontSize: 14, fontWeight: FontWeight.bold, color: UgiTheme.textPrimary),
                                ),
                              ),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                decoration: BoxDecoration(
                                  color: mission.status == MissionStatus.completed ? UgiTheme.emerald.withValues(alpha: 0.15) : UgiTheme.cyan.withValues(alpha: 0.15),
                                  borderRadius: BorderRadius.circular(6),
                                ),
                                child: Text(
                                  mission.status.name.toUpperCase(),
                                  style: TextStyle(
                                    fontSize: 9,
                                    fontWeight: FontWeight.bold,
                                    color: mission.status == MissionStatus.completed ? UgiTheme.emerald : UgiTheme.cyan,
                                  ),
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),

                          // Progress Bar
                          LinearProgressIndicator(
                            value: mission.progress,
                            backgroundColor: UgiTheme.surfaceBorder,
                            valueColor: AlwaysStoppedAnimation<Color>(
                              mission.progress >= 1.0 ? UgiTheme.emerald : UgiTheme.cyan,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Align(
                            alignment: Alignment.centerRight,
                            child: Text(
                              '${(mission.progress * 100).toInt()}% Verified',
                              style: const TextStyle(fontSize: 10, color: UgiTheme.textMuted),
                            ),
                          ),

                          const Divider(color: UgiTheme.surfaceBorder, height: 16),

                          // Action Steps
                          Column(
                            children: mission.steps.map((step) {
                              return Padding(
                                padding: const EdgeInsets.symmetric(vertical: 4),
                                child: Row(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    InkWell(
                                      onTap: () {
                                        if (mission.id != null) {
                                          PlannerEngine().toggleStepCompletion(mission.id!, step.id);
                                        }
                                      },
                                      child: Icon(
                                        step.isCompleted ? Icons.check_box : Icons.check_box_outline_blank,
                                        size: 18,
                                        color: step.isCompleted ? UgiTheme.emerald : UgiTheme.textMuted,
                                      ),
                                    ),
                                    const SizedBox(width: 8),
                                    Expanded(
                                      child: Column(
                                        crossAxisAlignment: CrossAxisAlignment.start,
                                        children: [
                                          Text(
                                            step.title,
                                            style: TextStyle(
                                              fontSize: 12,
                                              fontWeight: FontWeight.w600,
                                              decoration: step.isCompleted ? TextDecoration.lineThrough : null,
                                              color: step.isCompleted ? UgiTheme.textMuted : UgiTheme.textPrimary,
                                            ),
                                          ),
                                          Row(
                                            children: [
                                              Container(
                                                padding: const EdgeInsets.symmetric(horizontal: 4, vertical: 1),
                                                decoration: BoxDecoration(
                                                  color: UgiTheme.surfaceLight,
                                                  borderRadius: BorderRadius.circular(4),
                                                ),
                                                child: Text(
                                                  step.assignedAgent.title,
                                                  style: const TextStyle(fontSize: 9, color: UgiTheme.cyan),
                                                ),
                                              ),
                                              if (step.isVerified) ...[
                                                const SizedBox(width: 6),
                                                const Icon(Icons.verified, size: 10, color: UgiTheme.emerald),
                                                const SizedBox(width: 2),
                                                const Text('Verified', style: TextStyle(fontSize: 9, color: UgiTheme.emerald)),
                                              ],
                                            ],
                                          ),
                                        ],
                                      ),
                                    ),
                                  ],
                                ),
                              );
                            }).toList(),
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
    ),
    );
  }
}
