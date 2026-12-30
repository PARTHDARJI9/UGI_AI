import 'dart:async';
import 'constants/ugi_constants.dart';
import 'models/agent_message.dart';
import 'models/memory_item.dart';
import 'models/note_item.dart';
import 'models/device_telemetry.dart';
import '../agents/agent_router.dart';
import '../agents/base_agent.dart';
import 'context_engine.dart';
import 'intent_engine.dart';
import 'planner_engine.dart';
import '../services/voice_service.dart';
import '../services/memory_vault_service.dart';
import '../services/task_reminder_service.dart';
import '../services/notes_service.dart';
import '../services/knowledge_service.dart';
import '../services/device_intelligence_service.dart';
import '../services/pc_connection_service.dart';
import '../services/security_service.dart';
import '../services/automation_service.dart';
import '../services/dynamic_island_service.dart';
import '../services/device_control_service.dart';
import '../services/proactive_assistant_service.dart';

class UgiCore {
  static final UgiCore _instance = UgiCore._internal();
  factory UgiCore() => _instance;
  UgiCore._internal();

  final List<AgentMessage> _conversationHistory = [];
  List<AgentMessage> get conversationHistory => List.unmodifiable(_conversationHistory);

  final _conversationStreamController = StreamController<List<AgentMessage>>.broadcast();
  Stream<List<AgentMessage>> get conversationStream => _conversationStreamController.stream;

  final List<NotificationItem> _notifications = [];
  List<NotificationItem> get notifications => List.unmodifiable(_notifications);

  final _notificationsStreamController = StreamController<List<NotificationItem>>.broadcast();
  Stream<List<NotificationItem>> get notificationsStream => _notificationsStreamController.stream;

  AvatarDisplayMode _avatarMode = AvatarDisplayMode.holographicOrb;
  AvatarDisplayMode get avatarMode => _avatarMode;

  final _avatarModeController = StreamController<AvatarDisplayMode>.broadcast();
  Stream<AvatarDisplayMode> get avatarModeStream => _avatarModeController.stream;

  bool _isInitialized = false;
  bool get isInitialized => _isInitialized;

  Future<void> initialize() async {
    if (_isInitialized) return;

    await MemoryVaultService().getAllMemories();
    await TaskReminderService().getAllTasks();
    await NotesService().getAllNotes();
    await DeviceIntelligenceService().initialize();
    await VoiceService().initialize();
    await SecurityService().initialize();
    
    KnowledgeService().initialize();
    AutomationService().initialize();
    PlannerEngine().initialize();
    ProactiveAssistantService().initialize();

    _addInitialGreeting();
    _seedNotifications();

    _isInitialized = true;
  }

  void _addInitialGreeting() {
    final msg = AgentMessage(
      id: 'init_greet',
      sender: MessageSender.ugi,
      text: 'નમસ્તે! હું PENTHER (તમારો પર્સનલ AI આસિસ્ટન્ટ) છું.\n\n'
          'હું વોઇસ, મેમરી, વિઝન, એજન્ટ્સ અને ડેસ્કટોપ કનેક્ટિવિટી સાથે સજ્જ છું. મને ગુજરાતી, હિન્દી કે English માં કંઈ પણ પૂછો અથવા આદેશ આપો!',
      language: AssistantLanguage.gujarati,
      routedAgent: SpecialistAgentType.executive,
      thoughtStream: [
        AgentThoughtStep(
          agent: SpecialistAgentType.executive,
          action: 'System Boot & Telemetry Check',
          details: 'All 8 specialist agents, memory vault, and neural voice engines are online.',
        ),
      ],
    );
    _conversationHistory.add(msg);
    _conversationStreamController.add(_conversationHistory);
  }

  void _seedNotifications() {
    _notifications.addAll([
      NotificationItem(
        id: 'notif_1',
        title: 'UGI Core Initialized',
        body: '8 Specialist Agents & Encrypted Memory Vault are fully operational.',
        category: NotificationCategory.ai,
      ),
      NotificationItem(
        id: 'notif_2',
        title: 'Daily Task Briefing',
        body: 'You have pending tasks ready for review.',
        category: NotificationCategory.tasks,
      ),
    ]);
    _notificationsStreamController.add(_notifications);
  }

  void setAvatarMode(AvatarDisplayMode mode) {
    _avatarMode = mode;
    _avatarModeController.add(mode);
  }

  Future<AgentMessage> processUserInput(String input, {AssistantLanguage? forcedLanguage}) async {
    if (input.trim().isEmpty) {
      return _conversationHistory.last;
    }

    final userLang = forcedLanguage ?? VoiceService().detectLanguage(input);
    VoiceService().setLanguage(userLang);

    final userMsg = AgentMessage(
      id: 'usr_${DateTime.now().millisecondsSinceEpoch}',
      sender: MessageSender.user,
      text: input,
      language: userLang,
    );
    _conversationHistory.add(userMsg);
    _conversationStreamController.add(_conversationHistory);

    VoiceService().setThinking();

    final lowerInput = input.toLowerCase();
    final isScreenQuery = (lowerInput.contains('screen') || lowerInput.contains('સ્ક્રીન')) &&
        (lowerInput.contains('samj') ||
            lowerInput.contains('what') ||
            lowerInput.contains('explain') ||
            lowerInput.contains('guide') ||
            lowerInput.contains('read') ||
            lowerInput.contains('su che') ||
            lowerInput.contains('સમજ') ||
            lowerInput.contains('શું છે') ||
            lowerInput.contains('વાંચ'));
    if (isScreenQuery) {
      final ctx = await DynamicIslandBridge().getCurrentScreenContext();
      final enabled = ctx['enabled'] == true;
      final reply = enabled
          ? (ctx['guidance'] as String? ?? 'હાલની સ્ક્રીન પર માહિતી મળી.')
          : 'Screen Understanding ચાલુ કરવા માટે ડેશબોર્ડ પર "SCREEN AI" બટન દબાવી Accessibility માં PENTHER Screen Understanding ચાલુ કરો.';
      if (!enabled) {
        await DynamicIslandBridge().openScreenReaderSettings();
      }
      final assistantMsg = AgentMessage(
        id: 'ugi_${DateTime.now().millisecondsSinceEpoch}',
        sender: MessageSender.ugi,
        text: reply,
        language: userLang,
        routedAgent: SpecialistAgentType.vision,
        thoughtStream: [
          AgentThoughtStep(
            agent: SpecialistAgentType.vision,
            action: 'Screen Understanding',
            details: enabled ? 'Analyzed active screen context' : 'Accessibility permission required',
          ),
        ],
      );
      _conversationHistory.add(assistantMsg);
      _conversationStreamController.add(_conversationHistory);
      await VoiceService().speak(reply, lang: userLang);
      return assistantMsg;
    }

    final langCode = userLang == AssistantLanguage.gujarati
        ? 'gu'
        : userLang == AssistantLanguage.hindi
            ? 'hi'
            : 'en';
    final deviceReply = await DeviceControlService().tryExecuteDeviceCommand(input, langCode);
    if (deviceReply != null) {
      final assistantMsg = AgentMessage(
        id: 'ugi_${DateTime.now().millisecondsSinceEpoch}',
        sender: MessageSender.ugi,
        text: deviceReply,
        language: userLang,
        routedAgent: SpecialistAgentType.automation,
        thoughtStream: [
          AgentThoughtStep(
            agent: SpecialistAgentType.automation,
            action: 'Native Android Device Control',
            details: 'Executed hardware/OS action for: "$input"',
          ),
        ],
      );
      _conversationHistory.add(assistantMsg);
      _conversationStreamController.add(_conversationHistory);
      await VoiceService().speak(deviceReply, lang: userLang);
      return assistantMsg;
    }

    final context = await ContextEngine().buildContext(input);
    final parsedIntent = IntentEngine().parse(input);

    String replyText = '';
    SpecialistAgentType routedAgent = SpecialistAgentType.executive;
    List<AgentThoughtStep> thoughts = [];

    switch (parsedIntent.type) {
      case ParsedIntentType.createTask:
        final task = TaskReminderService().parseNaturalLanguageTask(parsedIntent.extractedPayload);
        await TaskReminderService().addTask(task);
        routedAgent = SpecialistAgentType.planner;
        thoughts.add(AgentThoughtStep(
          agent: routedAgent,
          action: 'Create Task in Local Database',
          details: 'Scheduled task: "${task.title}" with priority ${task.priority.label}.',
        ));
        replyText = userLang == AssistantLanguage.gujarati
            ? 'મેં તમારો ટાસ્ક ઉમેરી દીધો છે: "${task.title}".'
            : 'Task created successfully: "${task.title}".';
        break;

      case ParsedIntentType.saveMemory:
        final mem = MemoryItem(
          title: 'User Learned Fact',
          content: parsedIntent.extractedPayload,
          category: MemoryCategory.fact,
          importance: ImportanceLevel.high,
          tags: ['voice_learned', 'user_fact'],
        );
        await MemoryVaultService().addMemory(mem);
        routedAgent = SpecialistAgentType.memory;
        thoughts.add(AgentThoughtStep(
          agent: routedAgent,
          action: 'Commit to Encrypted SQLite Vault',
          details: 'Indexed fact: "${mem.content}" under category ${mem.category.label}.',
        ));
        replyText = userLang == AssistantLanguage.gujarati
            ? 'મેં આ માહિતી મેમરી વૉલ્ટમાં સુરક્ષિત રીતે સેવ કરી લીધી છે.'
            : 'Fact securely saved to your Personal Memory Vault.';
        break;

      case ParsedIntentType.createNote:
        final note = NoteItem(
          title: 'Quick Voice Note',
          content: parsedIntent.extractedPayload,
          category: 'Voice',
          isVoiceNote: true,
        );
        await NotesService().addNote(note);
        routedAgent = SpecialistAgentType.executive;
        thoughts.add(AgentThoughtStep(
          agent: routedAgent,
          action: 'Persist Smart Note',
          details: 'Stored note content and indexed for search.',
        ));
        replyText = userLang == AssistantLanguage.gujarati
            ? 'નોંધ સેવ કરવામાં આવી છે: "${note.title}".'
            : 'Note created successfully: "${note.title}".';
        break;

      case ParsedIntentType.planGoal:
        final mission = await PlannerEngine().createPlan(parsedIntent.extractedPayload);
        routedAgent = SpecialistAgentType.planner;
        thoughts.add(AgentThoughtStep(
          agent: routedAgent,
          action: 'Deconstruct Goal via Smart Planner',
          details: 'Created mission with ${mission.steps.length} atomic verification steps.',
        ));
        replyText = userLang == AssistantLanguage.gujarati
            ? 'તમારા ગોલ "${mission.goal}" માટે નવો પ્લાન તૈયાર કર્યો છે. પ્લાનર સેન્ટરમાં સ્ટેપ્સ જોઈ શકો છો.'
            : 'Synthesized execution plan for "${mission.goal}" with ${mission.steps.length} verification steps.';
        break;

      case ParsedIntentType.executeRoutine:
        final res = await AutomationService().executeRoutine(parsedIntent.extractedPayload);
        routedAgent = SpecialistAgentType.automation;
        thoughts.add(AgentThoughtStep(
          agent: routedAgent,
          action: 'Trigger Safe Mobile Automation',
          details: res,
        ));
        replyText = res;
        break;

      case ParsedIntentType.openPcApp:
        await PcConnectionService().openDesktopApp(parsedIntent.extractedPayload);
        routedAgent = SpecialistAgentType.file;
        thoughts.add(AgentThoughtStep(
          agent: routedAgent,
          action: 'Transmit Authorized PC Command',
          details: 'Sent launch signal for "${parsedIntent.extractedPayload}" via secure WebSocket.',
        ));
        replyText = userLang == AssistantLanguage.gujarati
            ? 'ડેસ્કટોપ પર "${parsedIntent.extractedPayload}" ખોલવાનો કમાન્ડ મોકલી દીધો છે.'
            : 'Transmitted command to open "${parsedIntent.extractedPayload}" on paired PC.';
        break;

      case ParsedIntentType.generalChat:
      case ParsedIntentType.searchWeb:
        final agentQuery = AgentQuery(
          prompt: input,
          language: userLang,
          context: {
            'telemetry': context.telemetry,
            'memories': context.relevantMemories,
            'tasks': context.activeTasks,
          },
        );
        final agentResponse = await AgentRouter().route(agentQuery);
        routedAgent = agentResponse.agentType;
        thoughts = agentResponse.steps;
        replyText = agentResponse.replyText;
        break;
    }

    final assistantMsg = AgentMessage(
      id: 'ugi_${DateTime.now().millisecondsSinceEpoch}',
      sender: MessageSender.ugi,
      text: replyText,
      language: userLang,
      routedAgent: routedAgent,
      thoughtStream: thoughts,
    );

    _conversationHistory.add(assistantMsg);
    _conversationStreamController.add(_conversationHistory);

    await VoiceService().speak(replyText, lang: userLang);

    return assistantMsg;
  }

  void clearConversation() {
    _conversationHistory.clear();
    _addInitialGreeting();
  }

  void markNotificationRead(String id) {
    final index = _notifications.indexWhere((n) => n.id == id);
    if (index != -1) {
      _notifications[index] = _notifications[index].copyWith(isRead: true);
      _notificationsStreamController.add(_notifications);
    }
  }

  void clearAllNotifications() {
    _notifications.clear();
    _notificationsStreamController.add(_notifications);
  }

  void dispose() {
    _conversationStreamController.close();
    _notificationsStreamController.close();
    _avatarModeController.close();
  }
}
