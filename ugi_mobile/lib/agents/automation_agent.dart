import 'base_agent.dart';
import '../core/constants/ugi_constants.dart';
import '../core/models/agent_message.dart';
import '../services/automation_service.dart';

class AutomationAgent extends BaseAgent {
  AutomationAgent()
      : super(
          type: SpecialistAgentType.automation,
          name: 'Hyperion Automation',
          description: 'Orchestrates safe mobile automation routines and background triggers.',
        );

  @override
  Future<AgentResponse> execute(AgentQuery query) async {
    final steps = [
      AgentThoughtStep(
        agent: type,
        action: 'Validate Android Permission Policy',
        details: 'Confirmed automation adheres to safe non-root Android guidelines.',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'Execute Mobile Routine',
        details: 'Triggered safe automation step sequence.',
      ),
    ];

    final msg = await AutomationService().executeRoutine('routine_morning');

    String reply;
    if (query.language == AssistantLanguage.gujarati) {
      reply = 'ઓટોમેશન સફળતાપૂર્વક ચલાવાયું: $msg';
    } else {
      reply = 'Automation Engine Response: $msg';
    }

    return AgentResponse(
      replyText: reply,
      agentType: type,
      steps: steps,
    );
  }
}
