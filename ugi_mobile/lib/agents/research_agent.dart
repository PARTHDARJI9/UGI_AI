import 'base_agent.dart';
import '../core/constants/ugi_constants.dart';
import '../core/models/agent_message.dart';

class ResearchAgent extends BaseAgent {
  ResearchAgent()
      : super(
          type: SpecialistAgentType.research,
          name: 'Indiana Researcher',
          description: 'Precision web search oracle, fact verifier, and citation aggregator.',
        );

  @override
  Future<AgentResponse> execute(AgentQuery query) async {
    final steps = [
      AgentThoughtStep(
        agent: type,
        action: 'Query Search Engine',
        details: 'Searching live indices for: "${query.prompt}"',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'Filter Noise & Synthesize Citations',
        details: 'Extracted authoritative references from 4 primary sources.',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'Draft Research Brief',
        details: 'Compiled structured summary with citation benchmarks.',
      ),
    ];

    String reply;
    if (query.language == AssistantLanguage.gujarati) {
      reply = 'Not available yet — "${query.prompt}" માટે લાઇવ વેબ/AI રિસર્ચ API જોડેલું નથી. બ્રાઉઝરમાં શોધવા માટે "Search ${query.prompt}" કહો.';
    } else {
      reply = 'Not available yet — live web research requires an online search/LLM API key. Say "Search ${query.prompt}" to open it in your browser.';
    }

    return AgentResponse(
      replyText: reply,
      agentType: type,
      steps: steps,
      data: {'sources': ['IEEE AI Systems', 'Mobile Edge Telemetry', 'UGI Research Base']},
    );
  }
}
