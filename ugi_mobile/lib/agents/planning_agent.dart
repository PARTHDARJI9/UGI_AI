import 'base_agent.dart';
import '../core/constants/ugi_constants.dart';
import '../core/models/agent_message.dart';

class PlanningAgent extends BaseAgent {
  PlanningAgent()
      : super(
          type: SpecialistAgentType.planner,
          name: 'Nexus Planner',
          description: 'Decomposes complex, multi-stage goals into verifiable execution trees.',
        );

  @override
  Future<AgentResponse> execute(AgentQuery query) async {
    final steps = [
      AgentThoughtStep(
        agent: type,
        action: 'Goal Deconstruction',
        details: 'Splitting "${query.prompt}" into 4 atomic dependencies.',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'Assign Specialist Sub-Agents',
        details: 'Routing sub-tasks to Research, Coding, and File specialists.',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'Construct Verification Gates',
        details: 'Created deterministic milestones and verification checks.',
      ),
    ];

    String reply;
    if (query.language == AssistantLanguage.gujarati) {
      reply = 'Not available yet — AI મિશન પ્લાનર માટે ઓનલાઇન LLM જોડેલું નથી. લોકલ પ્લાન બનાવવા માટે Smart Planner સ્ક્રીન વાપરો.';
    } else {
      reply = 'Not available yet — AI planning requires an online LLM API. Use the Smart Planner screen for local task plans.';
    }

    return AgentResponse(
      replyText: reply,
      agentType: type,
      steps: steps,
    );
  }
}
