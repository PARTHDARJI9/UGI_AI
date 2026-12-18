enum TaskPriority {
  low('Low', 1),
  medium('Medium', 2),
  high('High', 3),
  urgent('Urgent', 4);

  final String label;
  final int level;
  const TaskPriority(this.label, this.level);
}

enum RecurrencePattern {
  none('None'),
  daily('Daily'),
  weekly('Weekly'),
  monthly('Monthly');

  final String label;
  const RecurrencePattern(this.label);
}

class TaskItem {
  final int? id;
  final String title;
  final String description;
  final bool isCompleted;
  final DateTime? dueDate;
  final TaskPriority priority;
  final RecurrencePattern recurrence;
  final bool hasReminder;
  final DateTime createdAt;
  final String? projectTag;

  TaskItem({
    this.id,
    required this.title,
    this.description = '',
    this.isCompleted = false,
    this.dueDate,
    this.priority = TaskPriority.medium,
    this.recurrence = RecurrencePattern.none,
    this.hasReminder = false,
    DateTime? createdAt,
    this.projectTag,
  }) : createdAt = createdAt ?? DateTime.now();

  Map<String, dynamic> toMap() {
    return {
      'id': id,
      'title': title,
      'description': description,
      'is_completed': isCompleted ? 1 : 0,
      'due_date': dueDate?.toIso8601String(),
      'priority': priority.name,
      'recurrence': recurrence.name,
      'has_reminder': hasReminder ? 1 : 0,
      'created_at': createdAt.toIso8601String(),
      'project_tag': projectTag,
    };
  }

  factory TaskItem.fromMap(Map<String, dynamic> map) {
    return TaskItem(
      id: map['id'] as int?,
      title: map['title'] as String? ?? 'Untitled Task',
      description: map['description'] as String? ?? '',
      isCompleted: (map['is_completed'] as int?) == 1,
      dueDate: map['due_date'] != null ? DateTime.tryParse(map['due_date']) : null,
      priority: TaskPriority.values.firstWhere(
        (p) => p.name == map['priority'],
        orElse: () => TaskPriority.medium,
      ),
      recurrence: RecurrencePattern.values.firstWhere(
        (r) => r.name == map['recurrence'],
        orElse: () => RecurrencePattern.none,
      ),
      hasReminder: (map['has_reminder'] as int?) == 1,
      createdAt: DateTime.tryParse(map['created_at'] ?? '') ?? DateTime.now(),
      projectTag: map['project_tag'] as String?,
    );
  }

  TaskItem copyWith({
    int? id,
    String? title,
    String? description,
    bool? isCompleted,
    DateTime? dueDate,
    TaskPriority? priority,
    RecurrencePattern? recurrence,
    bool? hasReminder,
    String? projectTag,
  }) {
    return TaskItem(
      id: id ?? this.id,
      title: title ?? this.title,
      description: description ?? this.description,
      isCompleted: isCompleted ?? this.isCompleted,
      dueDate: dueDate ?? this.dueDate,
      priority: priority ?? this.priority,
      recurrence: recurrence ?? this.recurrence,
      hasReminder: hasReminder ?? this.hasReminder,
      createdAt: createdAt,
      projectTag: projectTag ?? this.projectTag,
    );
  }
}
