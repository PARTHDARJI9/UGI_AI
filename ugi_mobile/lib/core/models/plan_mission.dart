import '../constants/ugi_constants.dart';

enum MissionStatus {
  planning,
  inProgress,
  completed,
  paused,
  failed,
}

class PlanActionStep {
  final String id;
  final String title;
  final String description;
  final SpecialistAgentType assignedAgent;
  final bool isCompleted;
  final bool isVerified;
  final List<String> dependencies;
  final String? executionResult;

  PlanActionStep({
    required this.id,
    required this.title,
    this.description = '',
    required this.assignedAgent,
    this.isCompleted = false,
    this.isVerified = false,
    this.dependencies = const [],
    this.executionResult,
  });

  PlanActionStep copyWith({
    String? id,
    String? title,
    String? description,
    SpecialistAgentType? assignedAgent,
    bool? isCompleted,
    bool? isVerified,
    List<String>? dependencies,
    String? executionResult,
  }) {
    return PlanActionStep(
      id: id ?? this.id,
      title: title ?? this.title,
      description: description ?? this.description,
      assignedAgent: assignedAgent ?? this.assignedAgent,
      isCompleted: isCompleted ?? this.isCompleted,
      isVerified: isVerified ?? this.isVerified,
      dependencies: dependencies ?? this.dependencies,
      executionResult: executionResult ?? this.executionResult,
    );
  }

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'title': title,
      'description': description,
      'assigned_agent': assignedAgent.name,
      'is_completed': isCompleted ? 1 : 0,
      'is_verified': isVerified ? 1 : 0,
      'dependencies': dependencies.join(','),
      'execution_result': executionResult,
    };
  }

  factory PlanActionStep.fromMap(Map<String, dynamic> map) {
    return PlanActionStep(
      id: map['id'] as String,
      title: map['title'] as String,
      description: map['description'] as String? ?? '',
      assignedAgent: SpecialistAgentType.values.firstWhere(
        (a) => a.name == map['assigned_agent'],
        orElse: () => SpecialistAgentType.planner,
      ),
      isCompleted: (map['is_completed'] as int?) == 1,
      isVerified: (map['is_verified'] as int?) == 1,
      dependencies: (map['dependencies'] as String?)?.split(',').where((d) => d.isNotEmpty).toList() ?? [],
      executionResult: map['execution_result'] as String?,
    );
  }
}

class PlanMission {
  final int? id;
  final String goal;
  final String project;
  final MissionStatus status;
  final double progress;
  final List<PlanActionStep> steps;
  final DateTime createdAt;
  final DateTime updatedAt;

  PlanMission({
    this.id,
    required this.goal,
    this.project = 'UGI Mobile Core',
    this.status = MissionStatus.planning,
    this.progress = 0.0,
    this.steps = const [],
    DateTime? createdAt,
    DateTime? updatedAt,
  })  : createdAt = createdAt ?? DateTime.now(),
        updatedAt = updatedAt ?? DateTime.now();

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'goal': goal,
      'project': project,
      'status': status.name,
      'progress': progress,
      'created_at': createdAt.toIso8601String(),
      'updated_at': updatedAt.toIso8601String(),
    };
  }

  factory PlanMission.fromMap(Map<String, dynamic> map, {List<PlanActionStep> steps = const []}) {
    return PlanMission(
      id: map['id'] as int?,
      goal: map['goal'] as String? ?? 'Untitled Goal',
      project: map['project'] as String? ?? 'General',
      status: MissionStatus.values.firstWhere(
        (s) => s.name == map['status'],
        orElse: () => MissionStatus.planning,
      ),
      progress: (map['progress'] as num?)?.toDouble() ?? 0.0,
      steps: steps,
      createdAt: DateTime.tryParse(map['created_at'] ?? '') ?? DateTime.now(),
      updatedAt: DateTime.tryParse(map['updated_at'] ?? '') ?? DateTime.now(),
    );
  }

  PlanMission copyWith({
    int? id,
    String? goal,
    String? project,
    MissionStatus? status,
    double? progress,
    List<PlanActionStep>? steps,
    DateTime? updatedAt,
  }) {
    return PlanMission(
      id: id ?? this.id,
      goal: goal ?? this.goal,
      project: project ?? this.project,
      status: status ?? this.status,
      progress: progress ?? this.progress,
      steps: steps ?? this.steps,
      createdAt: createdAt,
      updatedAt: updatedAt ?? DateTime.now(),
    );
  }
}
