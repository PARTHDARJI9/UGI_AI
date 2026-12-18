import 'constants/ugi_constants.dart';
import 'models/device_telemetry.dart';
import 'models/memory_item.dart';
import 'models/task_item.dart';
import '../services/device_intelligence_service.dart';
import '../services/memory_vault_service.dart';
import '../services/task_reminder_service.dart';
import '../services/voice_service.dart';

class UgiContextSnapshot {
  final AssistantLanguage language;
  final DeviceTelemetry telemetry;
  final String timestamp;
  final List<MemoryItem> relevantMemories;
  final List<TaskItem> activeTasks;

  UgiContextSnapshot({
    required this.language,
    required this.telemetry,
    required this.timestamp,
    required this.relevantMemories,
    required this.activeTasks,
  });
}

class ContextEngine {
  static final ContextEngine _instance = ContextEngine._internal();
  factory ContextEngine() => _instance;
  ContextEngine._internal();

  AssistantLanguage _activeLanguage = AssistantLanguage.english;
  AssistantLanguage get activeLanguage => _activeLanguage;

  void setLanguage(AssistantLanguage lang) {
    _activeLanguage = lang;
  }

  Future<UgiContextSnapshot> buildContext(String userQuery) async {
    final telemetry = DeviceIntelligenceService().currentTelemetry;
    final memories = await MemoryVaultService().getRelevantMemories(userQuery, limit: 3);
    final tasks = await TaskReminderService().getAllTasks(isCompleted: false);
    final lang = VoiceService().currentLanguage;

    return UgiContextSnapshot(
      language: lang,
      telemetry: telemetry,
      timestamp: DateTime.now().toIso8601String(),
      relevantMemories: memories,
      activeTasks: tasks.take(3).toList(),
    );
  }
}
