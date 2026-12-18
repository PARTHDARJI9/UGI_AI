import 'base_agent.dart';
import 'executive_agent.dart';
import 'research_agent.dart';
import 'coding_agent.dart';
import 'vision_agent.dart';
import 'memory_agent.dart';
import 'planning_agent.dart';
import 'automation_agent.dart';
import 'file_agent.dart';
import '../core/constants/ugi_constants.dart';

class AgentRouter {
  static final AgentRouter _instance = AgentRouter._internal();
  factory AgentRouter() => _instance;
  AgentRouter._internal();

  final Map<SpecialistAgentType, BaseAgent> _agents = {
    SpecialistAgentType.executive: ExecutiveAgent(),
    SpecialistAgentType.research: ResearchAgent(),
    SpecialistAgentType.coding: CodingAgent(),
    SpecialistAgentType.vision: VisionAgent(),
    SpecialistAgentType.memory: MemoryAgent(),
    SpecialistAgentType.planner: PlanningAgent(),
    SpecialistAgentType.automation: AutomationAgent(),
    SpecialistAgentType.file: FileAgent(),
  };

  BaseAgent getAgent(SpecialistAgentType type) {
    return _agents[type] ?? _agents[SpecialistAgentType.executive]!;
  }

  List<BaseAgent> get allAgents => _agents.values.toList();

  SpecialistAgentType routeIntent(String prompt) {
    final lower = prompt.toLowerCase();

    if (lower.contains('research') || lower.contains('search') || lower.contains('who is') || lower.contains('what is') || lower.contains('શોધો') || lower.contains('સંશોધન')) {
      return SpecialistAgentType.research;
    }
    if (lower.contains('code') || lower.contains('function') || lower.contains('bug') || lower.contains('flutter') || lower.contains('python') || lower.contains('કોડ')) {
      return SpecialistAgentType.coding;
    }
    if (lower.contains('see') || lower.contains('look') || lower.contains('camera') || lower.contains('ocr') || lower.contains('read this') || lower.contains('જુઓ') || lower.contains('વાંચો')) {
      return SpecialistAgentType.vision;
    }
    if (lower.contains('remember') || lower.contains('memory') || lower.contains('fact') || lower.contains('recall') || lower.contains('યાદ') || lower.contains('મેમરી')) {
      return SpecialistAgentType.memory;
    }
    if (lower.contains('plan') || lower.contains('goal') || lower.contains('roadmap') || lower.contains('mission') || lower.contains('યોજના')) {
      return SpecialistAgentType.planner;
    }
    if (lower.contains('routine') || lower.contains('morning') || lower.contains('automate') || lower.contains('ઓટોમેશન')) {
      return SpecialistAgentType.automation;
    }
    if (lower.contains('file') || lower.contains('transfer') || lower.contains('folder') || lower.contains('share') || lower.contains('ફાઇલ')) {
      return SpecialistAgentType.file;
    }

    return SpecialistAgentType.executive;
  }

  Future<AgentResponse> route(AgentQuery query) async {
    final agentType = routeIntent(query.prompt);
    final agent = getAgent(agentType);
    return await agent.execute(query);
  }
}
