import json
import asyncio
try:
    from duckduckgo_search import DDGS
except ImportError:
    DDGS = None

class AgentOrchestrator:
    def __init__(self, client, websocket_manager):
        self.client = client
        self.manager = websocket_manager
        
    async def _broadcast_state(self, state: str):
        if self.manager:
            try:
                await self.manager.broadcast(json.dumps({"type": "state_change", "state": state}))
            except Exception as e:
                print(f"[Agent Orchestrator] Failed to broadcast state: {e}")

    async def run_goal(self, goal: str, context: str = "") -> str:
        """
        Executes the N.E.K.O Level 4-Stage Agent Loop
        """
        print(f"[Agent Orchestrator] Starting task: {goal}")
        
        # --- STAGE 1: PLANNING AGENT ---
        await self._broadcast_state("Agent: Planning...")
        plan = self._planning_agent(goal, context)
        print(f"[Planning Agent]\n{plan}\n")
        
        # --- STAGE 2: RESEARCH AGENT ---
        await self._broadcast_state("Agent: Researching...")
        research_data = self._research_agent(plan, goal)
        print(f"[Research Agent]\nGathered {len(research_data)} bytes of data.\n")
        
        # --- STAGE 3: EXECUTION AGENT ---
        await self._broadcast_state("Agent: Executing...")
        execution_result = self._execution_agent(goal, plan, research_data, context)
        print(f"[Execution Agent]\nDone executing.\n")
        
        # --- STAGE 4: VERIFICATION AGENT ---
        await self._broadcast_state("Agent: Verifying...")
        verified_result = self._verification_agent(goal, execution_result)
        
        await self._broadcast_state("Agent: Complete")
        return verified_result

    def _planning_agent(self, goal: str, context: str) -> str:
        messages = [
            {"role": "system", "content": "You are an elite Planning Agent. Break the user's goal into a logical, step-by-step plan. Keep it concise. Focus on what needs to be researched and executed. Output plain text."},
            {"role": "user", "content": f"Context:\n{context}\n\nGoal:\n{goal}"}
        ]
        
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=300
        )
        return response.choices[0].message.content

    def _research_agent(self, plan: str, goal: str) -> str:
        # Ask LLM to generate optimal search queries based on the plan
        query_messages = [
            {"role": "system", "content": "Extract exactly 1 or 2 highly specific search engine queries needed to achieve the plan. Format them as a comma-separated list of strings. Do not add quotes or bullet points. If no research is needed, return 'NONE'."},
            {"role": "user", "content": f"Goal: {goal}\nPlan: {plan}"}
        ]
        query_res = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=query_messages,
            max_tokens=100
        )
        
        queries_str = query_res.choices[0].message.content.strip()
        if queries_str == "NONE" or not queries_str:
            return "No external research required."
            
        queries = [q.strip() for q in queries_str.split(",") if q.strip()]
        
        gathered_data = []
        if DDGS is not None:
            ddgs = DDGS()
            for q in queries[:2]: # Max 2 queries to keep it fast
                try:
                    results = ddgs.text(q, max_results=3)
                    for r in results:
                        gathered_data.append(f"Source: {r.get('title')}\nSnippet: {r.get('body')}")
                except Exception as e:
                    print(f"[Research Agent] DuckDuckGo Search failed for '{q}': {e}")
        else:
            gathered_data.append("Search failed: duckduckgo_search not installed.")
                
        if not gathered_data:
            return "Search failed to yield results."
            
        return "\n\n".join(gathered_data)

    def _execution_agent(self, goal: str, plan: str, research: str, context: str) -> str:
        messages = [
            {"role": "system", "content": "You are the Execution Agent. Use the research provided to fulfill the user's goal. Write a highly accurate, structured, and complete response. Do NOT mention that you are an AI or an Execution Agent. Speak directly to the user as UGI."},
            {"role": "user", "content": f"Context:\n{context}\n\nGoal:\n{goal}\n\nPlan:\n{plan}\n\nResearch Data:\n{research}"}
        ]
        
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=800,
            temperature=0.7
        )
        return response.choices[0].message.content

    def _verification_agent(self, goal: str, execution_result: str) -> str:
        messages = [
            {"role": "system", "content": "You are the Verification Agent. Review the execution result against the user's original goal. Fix any hallucinations, ensure it's polite, and output ONLY the final corrected result. If it's already perfect, just output the exact execution result without modifications."},
            {"role": "user", "content": f"Goal:\n{goal}\n\nExecution Result:\n{execution_result}"}
        ]
        
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=800
        )
        return response.choices[0].message.content
