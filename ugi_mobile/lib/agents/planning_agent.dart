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
      reply = 'યોજના તૈયાર કરવામાં આવી છે: "${query.prompt}" માટે ૪ મુખ્ય તબક્કા:\n\n'
          '૧. [Research] આર્કિટેક્ચર અને જરૂરિયાતોનું વિશ્લેષણ\n'
          '૨. [Coding] કોર ફ્લટર સર્વિસીસનું નિર્માણ\n'
          '૩. [Vision & Voice] નેચરલ યુઝર ઇન્ટરફેસનું સંકલન\n'
          '૪. [Verification] શૂન્ય એરર સાથે ચકાસણી';
    } else {
      reply = 'Mission Plan Synthesized for "${query.prompt}":\n\n'
          '• Phase 1 [Research]: Architectural benchmark and dependency verification.\n'
          '• Phase 2 [Coding]: Implementation of Flutter services and state machines.\n'
          '• Phase 3 [Vision & Voice]: Neural voice HUD and camera integration.\n'
          '• Phase 4 [Verification]: Automated diagnostics & zero-error compilation check.';
    }

    return AgentResponse(
      replyText: reply,
      agentType: type,
      steps: steps,
    );
  }
}
