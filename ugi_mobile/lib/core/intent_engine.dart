enum ParsedIntentType {
  createTask,
  saveMemory,
  createNote,
  searchWeb,
  executeRoutine,
  openPcApp,
  generalChat,
  planGoal,
}

class ParsedIntent {
  final ParsedIntentType type;
  final String rawPrompt;
  final String extractedPayload;
  final Map<String, dynamic> metadata;

  ParsedIntent({
    required this.type,
    required this.rawPrompt,
    required this.extractedPayload,
    this.metadata = const {},
  });
}

class IntentEngine {
  static final IntentEngine _instance = IntentEngine._internal();
  factory IntentEngine() => _instance;
  IntentEngine._internal();

  ParsedIntent parse(String input) {
    final clean = input.trim();
    final lower = clean.toLowerCase();

    // 1. Task / Reminder Intent
    if (lower.startsWith('remind me') || lower.startsWith('set task') || lower.startsWith('create task') || lower.contains('મને યાદ અપાવો') || lower.contains('ટાસ્ક બનાવો')) {
      return ParsedIntent(
        type: ParsedIntentType.createTask,
        rawPrompt: clean,
        extractedPayload: clean,
      );
    }

    // 2. Memory Intent
    if (lower.startsWith('remember that') || lower.startsWith('save fact') || lower.contains('યાદ રાખો કે')) {
      String payload = clean;
      for (var p in ['remember that ', 'save fact ', 'યાદ રાખો કે ']) {
        if (lower.startsWith(p)) {
          payload = clean.substring(p.length);
          break;
        }
      }
      return ParsedIntent(
        type: ParsedIntentType.saveMemory,
        rawPrompt: clean,
        extractedPayload: payload,
      );
    }

    // 3. Note Intent
    if (lower.startsWith('take a note') || lower.startsWith('write note') || lower.contains('નોંધ લખો')) {
      return ParsedIntent(
        type: ParsedIntentType.createNote,
        rawPrompt: clean,
        extractedPayload: clean,
      );
    }

    // 4. Planning Intent
    if (lower.startsWith('plan') || lower.startsWith('create plan') || lower.contains('યોજના બનાવો')) {
      return ParsedIntent(
        type: ParsedIntentType.planGoal,
        rawPrompt: clean,
        extractedPayload: clean,
      );
    }

    // 5. Automation / Routine
    if (lower.contains('morning routine') || lower.contains('શુભ પ્રભાત રૂટીન') || lower.contains('focus mode')) {
      return ParsedIntent(
        type: ParsedIntentType.executeRoutine,
        rawPrompt: clean,
        extractedPayload: 'routine_morning',
      );
    }

    // 6. PC App Control
    if (lower.startsWith('open ') && (lower.contains('on pc') || lower.contains('desktop'))) {
      final appName = clean.replaceAll(RegExp(r'(open|on pc|desktop)', caseSensitive: false), '').trim();
      return ParsedIntent(
        type: ParsedIntentType.openPcApp,
        rawPrompt: clean,
        extractedPayload: appName,
      );
    }

    // Default: General AI Chat via Specialist Agent
    return ParsedIntent(
      type: ParsedIntentType.generalChat,
      rawPrompt: clean,
      extractedPayload: clean,
    );
  }
}
