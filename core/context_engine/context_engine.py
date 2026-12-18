from memory.db_manager import db
from memory.knowledge_manager import knowledge_manager

class ContextEngine:
    """
    Builds the optimal context window for the AI by aggregating conversation history, 
    active mission state, relevant memory, and system context.
    """
    def __init__(self, state_manager=None):
        self.state_manager = state_manager

    def build_context(self, user_input: str, persona_prompt: str) -> str:
        """
        Combines various context sources into a single optimized prompt block.
        """
        context_parts = [persona_prompt]
        
        # 1. User Long-Term Memory (Facts)
        top_facts = db.get_top_facts(10)
        if top_facts:
            facts_str = "\n".join([f"- {fact}" for fact in top_facts])
            context_parts.append(f"\n[USER FACTS]\n{facts_str}")

        # 2. Smart Context (RAG from Vector DB)
        from memory.memory_engine import memory_engine
        smart_context = memory_engine.fetch_context(user_input)
        if smart_context:
            context_parts.append(f"\n[SMART RECALL]\n{smart_context}")
            
        # 3. Knowledge Base Context (Document RAG)
        kb_context = knowledge_manager.build_context(user_input)
        if kb_context:
            context_parts.append(f"\n[KNOWLEDGE BASE]\n{kb_context}")
            
        # 4. System / Mission State Context (To be expanded in Phase 4)
        if self.state_manager:
            if hasattr(self.state_manager, 'active_mission'):
                mission = self.state_manager.active_mission
                if mission:
                    context_parts.append(f"\n[ACTIVE MISSION]\n{mission}")
                    
        return "\n".join(context_parts)

context_engine = ContextEngine()
