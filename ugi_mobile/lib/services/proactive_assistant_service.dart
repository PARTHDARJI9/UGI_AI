import 'dart:async';
import 'dynamic_island_service.dart';
import 'task_reminder_service.dart';
import 'device_intelligence_service.dart';

class ProactiveSuggestion {
  final String id;
  final String title;
  final String description;
  final String actionLabel;
  final String iconType;
  final DateTime timestamp;

  ProactiveSuggestion({
    required this.id,
    required this.title,
    required this.description,
    required this.actionLabel,
    this.iconType = 'task',
    DateTime? timestamp,
  }) : timestamp = timestamp ?? DateTime.now();
}

class ProactiveAssistantService {
  static final ProactiveAssistantService _instance = ProactiveAssistantService._internal();
  factory ProactiveAssistantService() => _instance;
  ProactiveAssistantService._internal();

  final _suggestionsStreamController = StreamController<List<ProactiveSuggestion>>.broadcast();
  Stream<List<ProactiveSuggestion>> get suggestionsStream => _suggestionsStreamController.stream;

  final List<ProactiveSuggestion> _currentSuggestions = [];
  List<ProactiveSuggestion> get currentSuggestions => List.unmodifiable(_currentSuggestions);

  final Set<String> _notifiedKeys = {};
  Timer? _evaluatorTimer;

  Future<void> notifyTaskProgress(String title, String message) async {
    await DynamicIslandBridge().showSmartNotification(
      title: title,
      message: message,
    );
  }

  void initialize() {
    evaluateContext();
    _evaluatorTimer = Timer.periodic(const Duration(seconds: 30), (_) {
      evaluateContext();
    });
  }

  Future<void> evaluateContext() async {
    final suggestions = <ProactiveSuggestion>[];

    // 1. Check pending tasks
    final pendingCount = await TaskReminderService().getPendingTaskCount();
    if (pendingCount > 0) {
      suggestions.add(
        ProactiveSuggestion(
          id: 'sugg_tasks',
          title: 'Pending Tasks Review',
          description: 'તમારી પાસે $pendingCount પેન્ડિંગ કાર્યો છે. શું હું તમને રિમાઇન્ડર આપું?',
          actionLabel: 'View Tasks',
          iconType: 'task',
        ),
      );
      final taskKey = 'tasks_$pendingCount';
      if (_notifiedKeys.add(taskKey)) {
        await DynamicIslandBridge().showSmartNotification(
          title: 'PENTHER • TASKS',
          message: 'તમારી પાસે $pendingCount પેન્ડિંગ કાર્યો બાકી છે.',
        );
      }
    }

    // 2. Check battery telemetry
    final telemetry = DeviceIntelligenceService().currentTelemetry;
    if (telemetry.batteryLevel > 0 && telemetry.batteryLevel < 20 && !telemetry.isCharging) {
      suggestions.add(
        ProactiveSuggestion(
          id: 'sugg_battery',
          title: 'Low Battery Alert',
          description: 'Device battery is at ${telemetry.batteryLevel}%. Connect charger for uninterrupted voice operations.',
          actionLabel: 'Power Saver',
          iconType: 'battery',
        ),
      );
      if (_notifiedKeys.add('battery_low')) {
        await DynamicIslandBridge().showSmartNotification(
          title: 'PENTHER • BATTERY',
          message: 'બેટરી ${telemetry.batteryLevel}% છે — ચાર્જર જોડવાની સલાહ છે.',
        );
      }
    } else if (telemetry.batteryLevel >= 25) {
      _notifiedKeys.remove('battery_low');
    }

    // 3. Proactive Workspace status
    suggestions.add(
      ProactiveSuggestion(
        id: 'sugg_pc',
        title: 'Desktop Sync Ready',
        description: 'Desktop connection channel is available for live file transfers & remote commands.',
        actionLabel: 'Connect PC',
        iconType: 'pc',
      ),
    );

    _currentSuggestions.clear();
    _currentSuggestions.addAll(suggestions);
    _suggestionsStreamController.add(_currentSuggestions);
  }

  void dismissSuggestion(String id) {
    _currentSuggestions.removeWhere((s) => s.id == id);
    _suggestionsStreamController.add(_currentSuggestions);
  }

  void dispose() {
    _evaluatorTimer?.cancel();
    _suggestionsStreamController.close();
  }
}
