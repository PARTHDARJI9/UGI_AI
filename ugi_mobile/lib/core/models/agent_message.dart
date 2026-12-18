import '../constants/ugi_constants.dart';

enum MessageSender {
  user,
  ugi,
  system,
}

class AgentThoughtStep {
  final SpecialistAgentType agent;
  final String action;
  final String details;
  final DateTime timestamp;
  final bool isCompleted;

  AgentThoughtStep({
    required this.agent,
    required this.action,
    required this.details,
    DateTime? timestamp,
    this.isCompleted = true,
  }) : timestamp = timestamp ?? DateTime.now();
}

class AgentMessage {
  final String id;
  final MessageSender sender;
  final String text;
  final DateTime timestamp;
  final AssistantLanguage language;
  final SpecialistAgentType? routedAgent;
  final List<AgentThoughtStep> thoughtStream;
  final Map<String, dynamic>? metadata;
  final bool isAudioPlaying;

  AgentMessage({
    required this.id,
    required this.sender,
    required this.text,
    DateTime? timestamp,
    this.language = AssistantLanguage.english,
    this.routedAgent,
    this.thoughtStream = const [],
    this.metadata,
    this.isAudioPlaying = false,
  }) : timestamp = timestamp ?? DateTime.now();

  AgentMessage copyWith({
    String? id,
    MessageSender? sender,
    String? text,
    DateTime? timestamp,
    AssistantLanguage? language,
    SpecialistAgentType? routedAgent,
    List<AgentThoughtStep>? thoughtStream,
    Map<String, dynamic>? metadata,
    bool? isAudioPlaying,
  }) {
    return AgentMessage(
      id: id ?? this.id,
      sender: sender ?? this.sender,
      text: text ?? this.text,
      timestamp: timestamp ?? this.timestamp,
      language: language ?? this.language,
      routedAgent: routedAgent ?? this.routedAgent,
      thoughtStream: thoughtStream ?? this.thoughtStream,
      metadata: metadata ?? this.metadata,
      isAudioPlaying: isAudioPlaying ?? this.isAudioPlaying,
    );
  }
}
