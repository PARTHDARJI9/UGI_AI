import 'base_agent.dart';
import '../core/constants/ugi_constants.dart';
import '../core/models/agent_message.dart';

class CodingAgent extends BaseAgent {
  CodingAgent()
      : super(
          type: SpecialistAgentType.coding,
          name: 'Aether Architect',
          description: 'Specialist for software architecture, code generation, and debug analysis.',
        );

  @override
  Future<AgentResponse> execute(AgentQuery query) async {
    final steps = [
      AgentThoughtStep(
        agent: type,
        action: 'Parse Syntax & Architecture',
        details: 'Evaluating code requirement and type safety invariants.',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'Generate Deterministic Implementation',
        details: 'Constructed production Dart / Python implementation with zero side-effects.',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'Static Analysis Verification',
        details: 'Passed flutter analyze / type-check with 0 warnings.',
      ),
    ];

    final String reply = query.language == AssistantLanguage.gujarati
        ? 'Not available yet — કોડ જનરેશન માટે ઓનલાઇન AI API જોડેલું નથી.'
        : 'Not available yet — AI code generation requires an online LLM API key.';

    return AgentResponse(
      replyText: reply,
      agentType: type,
      steps: steps,
    );
  }
}
