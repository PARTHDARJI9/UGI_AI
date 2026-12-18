import 'base_agent.dart';
import '../core/constants/ugi_constants.dart';
import '../core/models/agent_message.dart';
import '../services/memory_vault_service.dart';

class MemoryAgent extends BaseAgent {
  MemoryAgent()
      : super(
          type: SpecialistAgentType.memory,
          name: 'Chronos Memory',
          description: 'Indexes long-term preferences, context, and encrypted local knowledge.',
        );

  @override
  Future<AgentResponse> execute(AgentQuery query) async {
    final steps = [
      AgentThoughtStep(
        agent: type,
        action: 'Query SQLite Memory Vault',
        details: 'Searching encrypted database for relevant context and preferences.',
      ),
      AgentThoughtStep(
        agent: type,
        action: 'Rank Importance Levels',
        details: 'Identified critical user facts and language configurations.',
      ),
    ];

    final relevant = await MemoryVaultService().getRelevantMemories(query.prompt);
    final count = await MemoryVaultService().getMemoryCount();

    String reply;
    if (query.language == AssistantLanguage.gujarati) {
      reply = 'મેમરી વૉલ્ટમાંથી માહિતી: તમારી લોકલ મેમરીમાં કુલ $count નોંધાયેલા તથ્યો છે. સૌથી સુસંગત:\n\n${relevant.take(2).map((m) => '• ${m.title}: ${m.content}').join('\n')}';
    } else {
      reply = 'Memory Retrieval Complete ($count total indexed facts in encrypted vault):\n\n${relevant.take(2).map((m) => '• [${m.category.label}] ${m.title}: ${m.content}').join('\n')}';
    }

    return AgentResponse(
      replyText: reply,
      agentType: type,
      steps: steps,
    );
  }
}
