"""
Query Classifier
Analyzes queries to determine routing strategy (static agent vs dynamic swarm)
Uses LLM-based classification (NO keyword matching)
"""
import sys
import os
# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any, List
from services.llm_service import get_llm_service
import json


class QueryClassifier:
    """
    Intelligent query classifier using LLM
    Determines complexity, required tools, and routing strategy
    """
    
    def __init__(self):
        self.llm = get_llm_service()
        
        # Available static agents
        self.static_agents = {
            "direct_chat": "General Q&A, explanations, no tools needed",
            "web_search": "Real-time information, weather, news, current events",
            "code_executor": "Code execution in 10+ languages, calculations",
            "file_operations": "Read/process PDF, DOCX, TXT documents"
        }
    
    def classify(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Classify query to determine routing strategy
        
        Args:
            query: User's input query
            context: Optional context (conversation history, user preferences)
            
        Returns:
            Classification result with routing decision
        """
        # FAST PATH: Deterministic check for simple math before LLM
        simple_math_result = self._check_simple_math(query)
        if simple_math_result:
            return simple_math_result
        
        # Build classification prompt
        classification_prompt = self._build_classification_prompt(query, context)
        
        # Get LLM classification
        try:
            response = self.llm.chat(
                messages=[{"role": "user", "content": classification_prompt}],
                model=self.llm.small_model,  # Use smaller model for speed
                temperature=0.1,  # Low temperature for consistent classification
                json_mode=True
            )
            
            result = json.loads(response)
            
            # Validate and enrich result
            return self._validate_classification(result, query)
            
        except Exception as e:
            # Fallback to safe default
            return self._fallback_classification(query, str(e))
    
    def _check_simple_math(self, query: str) -> Dict[str, Any]:
        """
        Fast deterministic check for simple arithmetic
        Returns classification if it's simple math, None otherwise
        """
        import re
        
        query_lower = query.lower().strip()
        
        # Pattern for simple math: "what is X operator Y" or "X operator Y" or "calculate X operator Y"
        # Operators: +, -, *, /, ×, ÷
        math_pattern = r'(?:what(?:\'s| is)|calculate|compute|solve)?\s*(\d+(?:\.\d+)?)\s*([+\-*/×÷])\s*(\d+(?:\.\d+)?)'
        
        match = re.search(math_pattern, query_lower)
        
        if match:
            return {
                "complexity": "simple",
                "reasoning": "Simple arithmetic detected - direct_chat can handle instantly",
                "requires_tools": [],
                "requires_multi_step": False,
                "route_to": "static_agent",
                "suggested_agent": "direct_chat",
                "confidence": 1.0,
                "query": query,
                "classification_method": "deterministic_math"
            }
        
        return None
    
    def _build_classification_prompt(self, query: str, context: Dict[str, Any] = None) -> str:
        """Build the classification prompt for LLM"""
        
        prompt = f"""Analyze this user query and classify it for routing.

Query: "{query}"

Available Static Agents:
- direct_chat: General Q&A, explanations, brainstorming (no tools)
- web_search: Real-time info, weather, news, current events
- code_executor: Execute code in 10+ languages, calculations
- file_operations: Read/process documents (PDF, DOCX, TXT)

Classification Criteria:

1. SIMPLE queries (use static agent):
   - Single, clear task
   - Can be handled by one agent
   - Straightforward question/answer
   - Examples: "What's the weather?", "Calculate factorial of 5", "Explain Python"

2. COMPLEX queries (use dynamic swarm):
   - Multiple steps required
   - Needs coordination between different capabilities
   - Requires research + analysis + synthesis
   - Examples: "Research X, compare with Y, create report", "Analyze data and visualize trends"

Return JSON with this EXACT structure:
{{
  "complexity": "simple" or "complex",
  "reasoning": "brief explanation of why",
  "requires_tools": ["tool1", "tool2"] or [],
  "requires_multi_step": true or false,
  "route_to": "static_agent" or "dynamic_swarm",
  "suggested_agent": "agent_name" (if static_agent),
  "estimated_steps": number (if dynamic_swarm),
  "confidence": 0.0 to 1.0
}}

Analyze the query and return ONLY the JSON, no other text."""

        return prompt
    
    def _validate_classification(self, result: Dict[str, Any], query: str) -> Dict[str, Any]:
        """Validate and enrich classification result"""
        
        # Ensure required fields
        required_fields = ["complexity", "route_to"]
        for field in required_fields:
            if field not in result:
                return self._fallback_classification(query, f"Missing field: {field}")
        
        # Normalize values
        result["complexity"] = result["complexity"].lower()
        result["route_to"] = result["route_to"].lower()
        
        # Validate complexity
        if result["complexity"] not in ["simple", "complex"]:
            result["complexity"] = "simple"  # Default to simple
        
        # Validate route_to
        if result["route_to"] not in ["static_agent", "dynamic_swarm"]:
            result["route_to"] = "static_agent"  # Default to static
        
        # Ensure suggested_agent for static routing
        if result["route_to"] == "static_agent" and "suggested_agent" not in result:
            result["suggested_agent"] = self._fallback_agent_selection(query)
        
        # Add metadata
        result["query"] = query
        result["classification_method"] = "llm"
        
        return result
    
    def _fallback_classification(self, query: str, error: str = None) -> Dict[str, Any]:
        """
        Fallback classification if LLM fails
        Uses simple heuristics
        """
        query_lower = query.lower()
        
        # Check for code-related keywords
        if any(kw in query_lower for kw in ["code", "execute", "run", "program", "calculate", "factorial", "fibonacci"]):
            return {
                "complexity": "simple",
                "reasoning": "Fallback: Code execution detected",
                "requires_tools": ["code_executor"],
                "requires_multi_step": False,
                "route_to": "static_agent",
                "suggested_agent": "code_executor",
                "confidence": 0.6,
                "query": query,
                "classification_method": "fallback",
                "error": error
            }
        
        # Check for web search keywords
        if any(kw in query_lower for kw in ["weather", "news", "latest", "current", "today", "search", "find"]):
            return {
                "complexity": "simple",
                "reasoning": "Fallback: Web search detected",
                "requires_tools": ["web_search"],
                "requires_multi_step": False,
                "route_to": "static_agent",
                "suggested_agent": "web_search",
                "confidence": 0.6,
                "query": query,
                "classification_method": "fallback",
                "error": error
            }
        
        # Check for file operations
        if any(kw in query_lower for kw in [".pdf", ".docx", ".txt", "document", "file", "read"]):
            return {
                "complexity": "simple",
                "reasoning": "Fallback: File operation detected",
                "requires_tools": ["file_operations"],
                "requires_multi_step": False,
                "route_to": "static_agent",
                "suggested_agent": "file_operations",
                "confidence": 0.6,
                "query": query,
                "classification_method": "fallback",
                "error": error
            }
        
        # Check for complex multi-step patterns
        complex_indicators = ["research", "compare", "analyze", "create report", "then", "and then", "after that"]
        if any(indicator in query_lower for indicator in complex_indicators):
            return {
                "complexity": "complex",
                "reasoning": "Fallback: Multi-step pattern detected",
                "requires_tools": [],
                "requires_multi_step": True,
                "route_to": "dynamic_swarm",
                "estimated_steps": 3,
                "confidence": 0.5,
                "query": query,
                "classification_method": "fallback",
                "error": error
            }
        
        # Default: direct chat
        return {
            "complexity": "simple",
            "reasoning": "Fallback: Default to direct chat",
            "requires_tools": [],
            "requires_multi_step": False,
            "route_to": "static_agent",
            "suggested_agent": "direct_chat",
            "confidence": 0.5,
            "query": query,
            "classification_method": "fallback",
            "error": error
        }
    
    def _fallback_agent_selection(self, query: str) -> str:
        """Simple agent selection based on keywords"""
        query_lower = query.lower()
        
        if any(kw in query_lower for kw in ["weather", "news", "latest", "search"]):
            return "web_search"
        
        if any(kw in query_lower for kw in ["code", "execute", "calculate"]):
            return "code_executor"
        
        if any(kw in query_lower for kw in [".pdf", ".docx", "file", "document"]):
            return "file_operations"
        
        return "direct_chat"


# Test the classifier
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🎯 Testing Query Classifier")
    print("="*60 + "\n")
    
    classifier = QueryClassifier()
    
    test_queries = [
        "What's the weather in NYC?",
        "Calculate the factorial of 5",
        "Explain quantum computing",
        "Research top 5 Python frameworks, compare them, and create a decision matrix",
        "Analyze sales.csv, find trends, create visualizations, and write a report",
        "What's 2+2?",
        "Latest AI news"
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"{i}. Query: \"{query}\"")
        result = classifier.classify(query)
        print(f"   Route: {result['route_to']}")
        if result['route_to'] == 'static_agent':
            print(f"   Agent: {result['suggested_agent']}")
        else:
            print(f"   Steps: {result.get('estimated_steps', 'N/A')}")
        print(f"   Reasoning: {result['reasoning']}")
        print(f"   Confidence: {result.get('confidence', 'N/A')}")
        print()
