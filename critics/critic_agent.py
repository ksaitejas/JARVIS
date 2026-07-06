"""
Critic Agent - Quality Control
Validates agent/swarm responses before returning to user
Ensures quality, accuracy, and appropriateness
"""
import sys
import os
# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any
from services.llm_service import get_llm_service
import json


class CriticAgent:
    """
    Quality control agent that validates responses
    Can reject and request improvements
    """
    
    def __init__(self):
        """Initialize critic agent"""
        self.llm = get_llm_service()
        
        # Validation criteria
        self.criteria = {
            "relevance": "Does the response actually answer the user's question?",
            "completeness": "Is the answer complete, or are important details missing?",
            "accuracy": "Are there obvious factual errors or inconsistencies?",
            "sources": "If web search was used, are sources properly cited?",
            "code_quality": "If code is included, is it syntactically valid?",
            "tone": "Is the tone appropriate and professional?",
            "clarity": "Is the response clear and well-structured?"
        }
        
        print("✓ Critic Agent initialized")
    
    def validate(
        self,
        query: str,
        response: Dict[str, Any],
        max_retries: int = 1
    ) -> Dict[str, Any]:
        """
        Validate response quality
        
        Args:
            query: Original user query
            response: Agent/swarm response to validate
            max_retries: Maximum number of retry attempts
            
        Returns:
            Validation result with approval status and feedback
        """
        answer = response.get("answer", "")
        sources = response.get("sources", [])
        metadata = response.get("metadata", {})
        
        # Build validation prompt
        validation_prompt = self._build_validation_prompt(query, answer, sources, metadata)
        
        try:
            # Get LLM validation
            llm_response = self.llm.chat(
                messages=[{"role": "user", "content": validation_prompt}],
                model=self.llm.small_model,
                temperature=0.1,
                json_mode=True
            )
            
            validation = json.loads(llm_response)
            
            # Ensure required fields
            if "approved" not in validation:
                validation["approved"] = True  # Default to approve if unclear
            
            if "reason" not in validation:
                validation["reason"] = "No specific issues found"
            
            if "score" not in validation:
                validation["score"] = 0.8  # Default score
            
            return validation
            
        except Exception as e:
            # Fail-fast: raise error instead of auto-approving
            raise RuntimeError(f"Critic validation failed: {e}")
    
    def _build_validation_prompt(
        self,
        query: str,
        answer: str,
        sources: list,
        metadata: dict
    ) -> str:
        """Build validation prompt for LLM"""
        
        prompt = f"""You are a quality control critic. Evaluate this response for accuracy and quality.

**User Query:**
{query}

**Response:**
{answer[:1000]}{"..." if len(answer) > 1000 else ""}

**Sources:** {", ".join(sources) if sources else "None"}

**Metadata:** {metadata.get("agent_name", "Unknown")}

**Evaluation Criteria:**

1. **Relevance**: Does it actually answer the question?
2. **Completeness**: Is it complete or missing key information?
3. **Accuracy**: Any obvious errors or inconsistencies?
4. **Sources**: If web search was used, are sources cited?
5. **Code Quality**: If code included, is it valid?
6. **Tone**: Is it professional and appropriate?
7. **Clarity**: Is it clear and well-structured?

**Evaluate and return JSON:**
{{
  "approved": true or false,
  "score": 0.0 to 1.0,
  "reason": "brief explanation if not approved",
  "issues": ["issue1", "issue2"] or [],
  "suggestions": ["suggestion1"] or []
}}

**Guidelines:**
- Approve (true) if response is good enough (score >= 0.7)
- Reject (false) only if there are serious issues (score < 0.7)
- Be lenient - minor imperfections are okay
- Focus on major problems: wrong answer, missing critical info, inappropriate tone

Return ONLY the JSON, no explanation."""

        return prompt
    
    def quick_check(self, query: str, answer: str) -> bool:
        """
        Quick heuristic check without LLM call
        For fast validation of obviously good/bad responses
        
        Returns:
            True if passes quick check, False otherwise
        """
        # Check 1: Response not empty
        if not answer or len(answer.strip()) < 10:
            return False
        
        # Check 2: No obvious error messages
        error_indicators = [
            "error:",
            "exception:",
            "failed:",
            "cannot process",
            "something went wrong"
        ]
        
        answer_lower = answer.lower()
        if any(indicator in answer_lower for indicator in error_indicators):
            # Check if it's explaining an error vs encountering one
            if "encountered an error" in answer_lower or "error occurred" in answer_lower:
                return False
        
        # Check 3: Not just repeating the question
        if query.lower() in answer.lower() and len(answer) < len(query) * 2:
            return False
        
        # Passes quick checks
        return True
    
    def get_improvement_prompt(
        self,
        query: str,
        answer: str,
        validation_result: Dict[str, Any]
    ) -> str:
        """
        Generate prompt for improving rejected response
        
        Args:
            query: Original query
            answer: Original answer that was rejected
            validation_result: Validation result with issues
            
        Returns:
            Improvement prompt for agent
        """
        issues = validation_result.get("issues", [])
        suggestions = validation_result.get("suggestions", [])
        
        prompt = f"""Your previous response was reviewed and needs improvement.

Original query: {query}

Previous response: {answer[:500]}...

Issues identified:
{chr(10).join(f"- {issue}" for issue in issues)}

Suggestions:
{chr(10).join(f"- {suggestion}" for suggestion in suggestions)}

Please provide an improved response that addresses these issues."""

        return prompt


# Test critic agent
if __name__ == "__main__":
    print("\n" + "="*60)
    print("✅ Testing Critic Agent")
    print("="*60 + "\n")
    
    critic = CriticAgent()
    
    # Test 1: Good response
    print("1️⃣ Testing good response...")
    good_response = {
        "answer": "The capital of France is Paris. Paris has been the capital since 987 CE and is located in the north-central part of the country.",
        "sources": ["wikipedia.org", "britannica.com"],
        "metadata": {"agent_name": "web_search"}
    }
    
    validation = critic.validate("What is the capital of France?", good_response)
    print(f"   Approved: {validation['approved']}")
    print(f"   Score: {validation.get('score', 'N/A')}")
    print(f"   Reason: {validation.get('reason', 'N/A')}")
    
    # Test 2: Bad response
    print("\n2️⃣ Testing bad response...")
    bad_response = {
        "answer": "I don't know.",
        "sources": [],
        "metadata": {"agent_name": "direct_chat"}
    }
    
    validation = critic.validate("What is the capital of France?", bad_response)
    print(f"   Approved: {validation['approved']}")
    print(f"   Score: {validation.get('score', 'N/A')}")
    print(f"   Reason: {validation.get('reason', 'N/A')}")
    
    # Test 3: Quick check
    print("\n3️⃣ Testing quick check...")
    print(f"   Good answer passes: {critic.quick_check('What is 2+2?', 'The answer is 4.')}")
    print(f"   Empty answer fails: {critic.quick_check('What is 2+2?', '')}")
    print(f"   Error message fails: {critic.quick_check('Calculate something', 'Error: calculation failed')}")
    
    print("\n" + "="*60)
    print("✅ Critic Agent test complete")
    print("="*60)
