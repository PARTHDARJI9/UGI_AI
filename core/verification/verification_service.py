import os
import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger("ugi_core.verification.service")

class VerificationService:
    """
    Central Verification Service for UGI AI.
    Handles:
    - Task result validation
    - Agent output verification
    - Action execution status & error detection
    - Automated retry feedback
    - Verification report generation
    """
    def __init__(self, llm_interface=None):
        self.llm = llm_interface
        self.max_retries = 3

    def verify_action(self, action_name: str, intended_goal: str, action_result: str, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Verifies if a specific tool/action executed successfully and met intent.
        Uses heuristics first, then LLM if available.
        """
        # Heuristic error detection
        str_res = str(action_result).lower()
        if "error" in str_res or "failed" in str_res or "exception" in str_res:
            logger.warning(f"[VerificationService] Action '{action_name}' failed based on heuristics.")
            return False

        if not self.llm:
            logger.info(f"[VerificationService] Action '{action_name}' passed heuristic verification.")
            return True

        # LLM Verification
        prompt = f"""You are the Verification System for UGI AI Agentic OS.
An agent just executed a tool to achieve a goal.
Goal: {intended_goal}
Tool Used: {action_name}
Tool Output: {action_result}

Did the tool execution succeed in achieving the goal?
Respond with EXACTLY "SUCCESS" or "FAILURE". Do not provide any other text."""

        try:
            conversation = [{"role": "user", "content": prompt}]
            response = self.llm.generate(conversation).strip().upper()
            if "SUCCESS" in response:
                logger.info(f"[VerificationService] Action '{action_name}' verified successfully via LLM.")
                return True
            else:
                logger.warning(f"[VerificationService] Action '{action_name}' failed verification via LLM.")
                return False
        except Exception as e:
            logger.error(f"[VerificationService] LLM action verification error: {e}")
            # If LLM check fails, fall back to heuristic result
            return "error" not in str_res and "failed" not in str_res

    async def verify_goal(self, goal: str, result: str, context: str = "") -> Dict[str, Any]:
        """
        Asynchronously validates overall task result against original goal.
        Returns structured dictionary:
        {
            "success": bool,
            "reason": str,
            "suggested_retry_prompt": str
        }
        """
        logger.info("[VerificationService] Verifying task outcome against goal...")
        
        try:
            from core.model_router.router import model_router
            
            system_prompt = (
                "You are the Verification System. Analyze the GOAL and actual RESULT.\n"
                "Output ONLY a raw JSON object matching this schema with no markdown formatting:\n"
                '{"success": true or false, "reason": "short explanation", "suggested_retry_prompt": "prompt to fix if failed"}'
            )
            prompt = f"GOAL:\n{goal}\n\nRESULT:\n{result}"
            if context:
                prompt += f"\n\nCONTEXT:\n{context}"
                
            response = await model_router.generate(
                prompt=prompt,
                system_prompt=system_prompt,
                complexity="fast"
            )
            
            clean_resp = response.strip()
            if clean_resp.startswith("```json"):
                clean_resp = clean_resp[7:]
            if clean_resp.startswith("```"):
                clean_resp = clean_resp[3:]
            if clean_resp.endswith("```"):
                clean_resp = clean_resp[:-3]
            clean_resp = clean_resp.strip()
            
            parsed = json.loads(clean_resp)
            return {
                "success": bool(parsed.get("success", False)),
                "reason": str(parsed.get("reason", "")),
                "suggested_retry_prompt": str(parsed.get("suggested_retry_prompt", ""))
            }
        except Exception as e:
            logger.error(f"[VerificationService] Goal verification error: {e}")
            # Fail-safe: check if result has obvious errors
            has_error = "error" in str(result).lower() or "failed" in str(result).lower()
            return {
                "success": not has_error,
                "reason": f"Heuristic check (LLM parse fallback: {e})",
                "suggested_retry_prompt": ""
            }

    def generate_report(self, items: List[Dict[str, Any]], title: str = "UGI Verification Report") -> str:
        """Generates a structured Markdown verification report."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        total = len(items)
        passed = sum(1 for i in items if i.get("success"))
        failed = total - passed

        lines = [
            f"# {title}",
            f"**Generated:** {timestamp}  ",
            f"**Total Checks:** {total} | **Passed:** {passed} | **Failed:** {failed}  ",
            "",
            "---",
            "",
            "| Item / Check | Status | Details |",
            "| :--- | :---: | :--- |"
        ]

        for item in items:
            name = item.get("name", "Unknown")
            status = "✅ PASS" if item.get("success") else "❌ FAIL"
            details = item.get("details") or item.get("reason") or ""
            lines.append(f"| {name} | {status} | {details} |")

        return "\n".join(lines)

verification_service = VerificationService()

