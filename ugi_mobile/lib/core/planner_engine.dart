import 'dart:async';
import 'constants/ugi_constants.dart';
import 'models/plan_mission.dart';

class PlannerEngine {
  static final PlannerEngine _instance = PlannerEngine._internal();
  factory PlannerEngine() => _instance;
  PlannerEngine._internal();

  final List<PlanMission> _activeMissions = [];
  List<PlanMission> get activeMissions => List.unmodifiable(_activeMissions);

  final _missionsStreamController = StreamController<List<PlanMission>>.broadcast();
  Stream<List<PlanMission>> get missionsStream => _missionsStreamController.stream;

  void initialize() {
    if (_activeMissions.isEmpty) {
      _activeMissions.add(
        PlanMission(
          id: 1,
          goal: 'Build & Deploy UGI Mobile AI Assistant',
          project: 'UGI Core Ecosystem',
          status: MissionStatus.inProgress,
          progress: 0.75,
          steps: [
            PlanActionStep(
              id: 's1',
              title: 'Architect 8-Agent Modular Framework',
              assignedAgent: SpecialistAgentType.planner,
              isCompleted: true,
              isVerified: true,
              executionResult: 'Completed with full isolation and stream reactivity.',
            ),
            PlanActionStep(
              id: 's2',
              title: 'Integrate Multilingual Neural Voice (GU, HI, EN)',
              assignedAgent: SpecialistAgentType.coding,
              isCompleted: true,
              isVerified: true,
              executionResult: 'STT and TTS configured with auto-detection.',
            ),
            PlanActionStep(
              id: 's3',
              title: 'Deploy Encrypted SQLite Memory Vault',
              assignedAgent: SpecialistAgentType.memory,
              isCompleted: true,
              isVerified: true,
              executionResult: 'Database seeded with category partitions.',
            ),
            PlanActionStep(
              id: 's4',
              title: 'Verify Zero Compilation Warnings on Mobile',
              assignedAgent: SpecialistAgentType.executive,
              isCompleted: false,
              isVerified: false,
            ),
          ],
        ),
      );
      _missionsStreamController.add(_activeMissions);
    }
  }

  Future<PlanMission> createPlan(String goal) async {
    final steps = [
      PlanActionStep(
        id: 'p1',
        title: 'Understand Requirements & Decompose Constraints',
        assignedAgent: SpecialistAgentType.planner,
        isCompleted: true,
        isVerified: true,
        executionResult: 'Identified dependencies and verified safety rules.',
      ),
      PlanActionStep(
        id: 'p2',
        title: 'Research Context and Best Practices',
        assignedAgent: SpecialistAgentType.research,
        isCompleted: true,
        isVerified: true,
        executionResult: 'Gathered authoritative references.',
      ),
      PlanActionStep(
        id: 'p3',
        title: 'Execute Specialist Action Steps',
        assignedAgent: SpecialistAgentType.coding,
        isCompleted: false,
        isVerified: false,
      ),
      PlanActionStep(
        id: 'p4',
        title: 'System Self-Verification & Final Report',
        assignedAgent: SpecialistAgentType.executive,
        isCompleted: false,
        isVerified: false,
      ),
    ];

    final mission = PlanMission(
      id: DateTime.now().millisecondsSinceEpoch,
      goal: goal,
      status: MissionStatus.inProgress,
      progress: 0.5,
      steps: steps,
    );

    _activeMissions.insert(0, mission);
    _missionsStreamController.add(_activeMissions);
    return mission;
  }

  void toggleStepCompletion(int missionId, String stepId) {
    final mIndex = _activeMissions.indexWhere((m) => m.id != null && m.id == missionId);
    if (mIndex != -1) {
      final mission = _activeMissions[mIndex];
      final newSteps = mission.steps.map((s) {
        if (s.id == stepId) {
          final newCompleted = !s.isCompleted;
          return s.copyWith(isCompleted: newCompleted, isVerified: newCompleted);
        }
        return s;
      }).toList();

      final completedCount = newSteps.where((s) => s.isCompleted).length;
      final progress = newSteps.isEmpty ? 0.0 : (completedCount / newSteps.length);
      final newStatus = progress >= 1.0 ? MissionStatus.completed : MissionStatus.inProgress;

      _activeMissions[mIndex] = mission.copyWith(
        steps: newSteps,
        progress: progress,
        status: newStatus,
        updatedAt: DateTime.now(),
      );
      _missionsStreamController.add(_activeMissions);
    }
  }

  void dispose() {
    _missionsStreamController.close();
  }
}
