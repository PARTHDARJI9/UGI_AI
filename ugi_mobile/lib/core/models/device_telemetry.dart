enum NotificationCategory {
  ai('AI Notification'),
  tasks('Tasks'),
  reminders('Reminders'),
  security('Security Alert'),
  system('System Alert'),
  projects('Project Alert');

  final String label;
  const NotificationCategory(this.label);
}

class NotificationItem {
  final String id;
  final String title;
  final String body;
  final NotificationCategory category;
  final DateTime timestamp;
  final bool isRead;
  final String? deepLinkRoute;

  NotificationItem({
    required this.id,
    required this.title,
    required this.body,
    required this.category,
    DateTime? timestamp,
    this.isRead = false,
    this.deepLinkRoute,
  }) : timestamp = timestamp ?? DateTime.now();

  NotificationItem copyWith({
    String? id,
    String? title,
    String? body,
    NotificationCategory? category,
    DateTime? timestamp,
    bool? isRead,
    String? deepLinkRoute,
  }) {
    return NotificationItem(
      id: id ?? this.id,
      title: title ?? this.title,
      body: body ?? this.body,
      category: category ?? this.category,
      timestamp: timestamp ?? this.timestamp,
      isRead: isRead ?? this.isRead,
      deepLinkRoute: deepLinkRoute ?? this.deepLinkRoute,
    );
  }
}

class DeviceTelemetry {
  final int batteryLevel;
  final bool isCharging;
  final String networkType;
  final String wifiName;
  final double freeStorageGb;
  final double totalStorageGb;
  final String deviceModel;
  final String osVersion;
  final String appUptime;
  final double ramUsageMb;
  final DateTime lastUpdated;

  DeviceTelemetry({
    this.batteryLevel = 85,
    this.isCharging = false,
    this.networkType = 'Wi-Fi (5GHz)',
    this.wifiName = 'UGI_Secure_Net',
    this.freeStorageGb = 42.8,
    this.totalStorageGb = 128.0,
    this.deviceModel = 'Android Device',
    this.osVersion = 'Android 14 (API 34)',
    this.appUptime = '0h 42m',
    this.ramUsageMb = 245.5,
    DateTime? lastUpdated,
  }) : lastUpdated = lastUpdated ?? DateTime.now();
}

class RoutineStep {
  final String id;
  final String title;
  final String actionType;
  final Map<String, dynamic> params;

  RoutineStep({
    required this.id,
    required this.title,
    required this.actionType,
    this.params = const {},
  });
}

class RoutineItem {
  final String id;
  final String name;
  final String description;
  final String iconName;
  final bool isEnabled;
  final String triggerTime;
  final List<RoutineStep> steps;

  RoutineItem({
    required this.id,
    required this.name,
    required this.description,
    required this.iconName,
    this.isEnabled = true,
    required this.triggerTime,
    required this.steps,
  });
}
