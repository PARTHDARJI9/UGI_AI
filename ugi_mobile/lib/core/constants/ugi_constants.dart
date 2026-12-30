enum AssistantLanguage {
  gujarati('gu-IN', 'ગુજરાતી', 'Gujarati'),
  hindi('hi-IN', 'हिन्दी', 'Hindi'),
  english('en-US', 'English', 'English');

  final String code;
  final String nativeLabel;
  final String englishLabel;
  const AssistantLanguage(this.code, this.nativeLabel, this.englishLabel);
}

enum VoiceState {
  idle,
  listening,
  thinking,
  speaking,
  error,
}

enum MemoryCategory {
  preference('Preferences', 'વ્યક્તિગત પસંદ'),
  conversation('Conversations', 'વાતચીત'),
  project('Projects', 'પ્રોજેક્ટ્સ'),
  task('Tasks', 'કાર્યો'),
  note('Notes', 'નોંધ'),
  fact('Important Facts', 'મહત્વપૂર્ણ તથ્યો'),
  command('Commands', 'કમાન્ડ્સ'),
  context('Context', 'સંદર્ભ');

  final String label;
  final String gujaratiLabel;
  const MemoryCategory(this.label, this.gujaratiLabel);
}

enum ImportanceLevel {
  low('Low', 1),
  medium('Medium', 2),
  high('High', 3),
  critical('Critical', 4);

  final String label;
  final int value;
  const ImportanceLevel(this.label, this.value);
}

enum SpecialistAgentType {
  executive('Executive Agent', 'Orchestrates system priorities & high-level queries'),
  research('Research Agent', 'Gathers, filters and cites multi-source web intelligence'),
  coding('Coding Agent', 'Architects, tests, and refactors clean software snippets'),
  vision('Vision Agent', 'Extracts visual semantics, OCR, and document insights'),
  memory('Memory Agent', 'Recalls contextual history & indexes user knowledge'),
  planner('Planning Agent', 'Breaks complex objectives into verifiable mission steps'),
  automation('Automation Agent', 'Executes mobile routines and system workflows'),
  file('File Agent', 'Inspects, organizes, and verifies safe storage and transfers');

  final String title;
  final String description;
  const SpecialistAgentType(this.title, this.description);
}

enum AvatarDisplayMode {
  holographicOrb,
  avatar2D,
  digitalHuman3D,
}

class UgiConstants {
  static const String appName = 'UGI Mobile';
  static const String appVersion = '2.0.0-PRO';
  static const String defaultDesktopWsUrl = 'ws://192.168.1.100:8000/ws';
  static const String defaultDesktopHttpUrl = 'http://192.168.1.100:8000';
  static const int minPinLength = 4;
  static const int maxPinAttempts = 5;
}
