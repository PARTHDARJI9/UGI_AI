import 'dart:async';
import '../core/models/device_telemetry.dart';
import 'task_reminder_service.dart';
import 'voice_service.dart';

class AutomationService {
  static final AutomationService _instance = AutomationService._internal();
  factory AutomationService() => _instance;
  AutomationService._internal();

  final List<RoutineItem> _routines = [];
  List<RoutineItem> get routines => List.unmodifiable(_routines);

  final _routineStreamController = StreamController<List<RoutineItem>>.broadcast();
  Stream<List<RoutineItem>> get routineStream => _routineStreamController.stream;

  void initialize() {
    if (_routines.isEmpty) {
      _routines.addAll([
        RoutineItem(
          id: 'routine_morning',
          name: 'Morning Power Briefing',
          description: 'Reads today’s unfinished tasks, reminders, and system status.',
          iconName: 'sunny',
          isEnabled: true,
          triggerTime: '07:30 AM',
          steps: [
            RoutineStep(id: 's1', title: 'Fetch Unfinished Tasks', actionType: 'get_tasks'),
            RoutineStep(id: 's2', title: 'Voice Briefing (Gujarati/English)', actionType: 'speak_summary'),
            RoutineStep(id: 's3', title: 'Sync with Desktop', actionType: 'ping_pc'),
          ],
        ),
        RoutineItem(
          id: 'routine_work',
          name: 'Work Focus Mode',
          description: 'Silences low-priority alerts and opens the project workspace.',
          iconName: 'work',
          isEnabled: true,
          triggerTime: '09:00 AM',
          steps: [
            RoutineStep(id: 's1', title: 'Set Sentry Shield', actionType: 'enable_shield'),
            RoutineStep(id: 's2', title: 'Load Active Project Memories', actionType: 'fetch_memory'),
          ],
        ),
        RoutineItem(
          id: 'routine_night',
          name: 'Evening Recap & Backup',
          description: 'Summarizes completed tasks, locks session, and prepares memory digest.',
          iconName: 'night',
          isEnabled: true,
          triggerTime: '10:30 PM',
          steps: [
            RoutineStep(id: 's1', title: 'Task Completion Audit', actionType: 'audit_tasks'),
            RoutineStep(id: 's2', title: 'Lock Security Vault', actionType: 'lock_vault'),
          ],
        ),
      ]);
      _routineStreamController.add(_routines);
    }
  }

  Future<String> executeRoutine(String routineId) async {
    final routine = _routines.firstWhere(
      (r) => r.id == routineId,
      orElse: () => _routines.first,
    );

    if (routine.id == 'routine_morning') {
      final tasks = await TaskReminderService().getAllTasks(isCompleted: false);
      final count = tasks.length;
      final speechText = 'શુભ પ્રભાત! આજે તમારી પાસે $count પેન્ડિંગ કાર્યો છે. UGI સિસ્ટમ તમારા આદેશ માટે તૈયાર છે.';
      await VoiceService().speak(speechText);
      return 'Morning routine executed successfully ($count pending tasks announced).';
    }

    return '${routine.name} executed successfully.';
  }

  void toggleRoutine(String id) {
    final index = _routines.indexWhere((r) => r.id == id);
    if (index != -1) {
      final current = _routines[index];
      _routines[index] = RoutineItem(
        id: current.id,
        name: current.name,
        description: current.description,
        iconName: current.iconName,
        isEnabled: !current.isEnabled,
        triggerTime: current.triggerTime,
        steps: current.steps,
      );
      _routineStreamController.add(_routines);
    }
  }

  void dispose() {
    _routineStreamController.close();
  }
}
