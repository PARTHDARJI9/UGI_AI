import '../core/constants/ugi_constants.dart';
import '../core/models/agent_message.dart';

abstract class BaseAgent {
  final SpecialistAgentType type;
  final String name;
  final String description;

  BaseAgent({
    required this.type,
    required this.name,
    required this.description,
  });

  Future<AgentResponse> execute(AgentQuery query);
}

class AgentQuery {
  final String prompt;
  final AssistantLanguage language;
  final Map<String, dynamic> context;

  AgentQuery({
    required this.prompt,
    this.language = AssistantLanguage.english,
    this.context = const {},
  });
}

class AgentResponse {
  final String replyText;
  final SpecialistAgentType agentType;
  final List<AgentThoughtStep> steps;
  final Map<String, dynamic>? data;

  AgentResponse({
    required this.replyText,
    required this.agentType,
    this.steps = const [],
    this.data,
  });
}
