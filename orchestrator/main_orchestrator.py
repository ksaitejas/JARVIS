"""
Main Orchestrator
Central hub that routes queries to static agents or dynamic swarms
Integrates: Classification → Memory → Routing → Execution → Critic → Response
"""
import sys
import os
# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any, Optional
from orchestrator.query_classifier import QueryClassifier
from agents import DirectChatAgent, WebSearchAgent, CodeExecutorAgent, FileOperationsAgent
from services.llm_service import get_llm_service
from utils.logger import orchestrator_logger
import time


class MainOrchestrator:
    """
    Main orchestrator for JARVIS
    Routes queries to appropriate agents or swarms based on classification
    """
    
    def __init__(self):
        """Initialize orchestrator with all components"""
        print("\n" + "="*60)
        print("🎯 Initializing Main Orchestrator")
        print("="*60 + "\n")
        
        # Initialize classifier
        self.classifier = QueryClassifier()
        print("✓ Query Classifier initialized")
        
        # Initialize static agents
        self.agents = {
            "direct_chat": DirectChatAgent(),
            "web_search": WebSearchAgent(),
            "code_executor": CodeExecutorAgent(),
            "file_operations": FileOperationsAgent()
        }
        print(f"✓ Static Agents initialized ({len(self.agents)})")
        
        # Memory manager (will be initialized in Phase 5)
        self.memory_manager = None
        
        # Swarm builder (will be initialized in Phase 4)
        self.swarm_builder = None
        
        # Critic agent (will be initialized in Phase 6)
        self.critic = None
        
        # LLM service
        self.llm = get_llm_service()
        
        print("="*60)
        print("✅ Main Orchestrator Ready")
        print("="*60 + "\n")
    
    def run(
        self,
        query: str,
        user_id: str = "default",
        session_id: str = "default",
        context: Optional[Dict[str, Any]] = None,
        save_to_memory: bool = False,  # Changed default to False
        use_cache: bool = True  # Enable query caching by default
    ) -> Dict[str, Any]:
        """
        Process user query through the full pipeline
        
        Args:
            query: User's input query
            user_id: User identifier
            session_id: Session identifier
            context: Optional additional context
            save_to_memory: Whether to save conversation to memory (default: False, handled by API)
            use_cache: Whether to use query caching (default: True)
            
        Returns:
            Response dictionary with answer, sources, metadata
        """
        start_time = time.time()
        
        orchestrator_logger.info("🎯 Processing query", user=user_id, session=session_id)
        
        try:
            # STEP 0: Check query cache (if enabled)
            if use_cache and self.memory_manager:
                orchestrator_logger.debug("🔍 Checking query cache...")
                cached_response = self.memory_manager.get_cached_query(query, user_id)
                
                if cached_response:
                    orchestrator_logger.info("⚡ Cache HIT - returning cached response")
                    # Add cache metadata
                    if "metadata" not in cached_response:
                        cached_response["metadata"] = {}
                    cached_response["metadata"]["from_cache"] = True
                    cached_response["metadata"]["cache_hit_time"] = round(time.time() - start_time, 3)
                    return cached_response
                
                orchestrator_logger.debug("Cache MISS - processing query...")
            
            # STEP 1: Retrieve memory context (if memory enabled)
            orchestrator_logger.debug("📖 Retrieving memory context...")
            memory_context = self._retrieve_memory(query, user_id, session_id)
            
            # Merge with provided context
            full_context = {**(context or {}), **memory_context}
            
            # STEP 2: Classify query
            orchestrator_logger.debug("🔍 Classifying query...")
            classification = self.classifier.classify(query, full_context)
            orchestrator_logger.info(f"Route: {classification['route_to']}", agent=classification.get('suggested_agent', 'N/A'))
            
            # STEP 3: Route to appropriate handler
            if classification["route_to"] == "static_agent":
                result = self._handle_static_agent(query, classification, full_context)
            else:
                result = self._handle_dynamic_swarm(query, classification, full_context)
            
            # STEP 4: Validate with critic (if enabled)
            if self.critic:
                orchestrator_logger.debug("🎯 Validating with critic...")
                result = self._validate_with_critic(query, result)
            
            # STEP 5: Store to memory (only if explicitly requested)
            if save_to_memory:
                orchestrator_logger.debug("💾 Storing to memory...")
                self._store_to_memory(query, result, user_id, session_id)
            
            # STEP 6: Cache the response (ONLY if successful and caching enabled)
            if use_cache and self.memory_manager:
                # Check if response is successful (no errors, critic approved if enabled)
                is_successful = (
                    not result.get("metadata", {}).get("has_error", False) and
                    "error" not in result.get("metadata", {}) and
                    result.get("answer") and
                    not result.get("answer", "").startswith("I encountered an error") and
                    not result.get("answer", "").startswith("**Code execution failed**")
                )
                
                # Also check critic validation if critic is enabled
                if self.critic and "critic_validation" in result.get("metadata", {}):
                    is_successful = is_successful and result["metadata"]["critic_validation"].get("approved", False)
                
                if is_successful:
                    orchestrator_logger.debug("💾 Caching successful query response...")
                    self.memory_manager.cache_query(query, result, user_id)
                else:
                    orchestrator_logger.debug("⚠️  Not caching - response contains errors")
            
            # Add orchestrator metadata
            execution_time = round(time.time() - start_time, 3)
            result["metadata"]["orchestrator"] = {
                "classification": classification,
                "execution_time": execution_time,
                "user_id": user_id,
                "session_id": session_id,
                "memory_enabled": self.memory_manager is not None,
                "critic_enabled": self.critic is not None,
                "from_cache": False
            }
            
            orchestrator_logger.info(f"✅ Query completed", time=f"{execution_time}s")
            
            return result
            
        except Exception as e:
            orchestrator_logger.error(f"Query processing failed", error=e)
            return self._handle_error(query, str(e), time.time() - start_time)
    
    def _handle_static_agent(
        self,
        query: str,
        classification: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Route query to appropriate static agent"""
        
        agent_name = classification.get("suggested_agent", "direct_chat")
        
        # Get agent
        agent = self.agents.get(agent_name)
        if not agent:
            # Fallback to direct chat
            orchestrator_logger.warning(f"Agent '{agent_name}' not found, using direct_chat")
            agent = self.agents["direct_chat"]
            agent_name = "direct_chat"
        
        orchestrator_logger.info(f"→ Executing agent: {agent_name}")
        
        # Execute agent
        result = agent.run(query, context)
        
        # Ensure metadata exists
        if "metadata" not in result:
            result["metadata"] = {}
        
        result["metadata"]["routing"] = "static_agent"
        result["metadata"]["agent_name"] = agent_name
        
        return result
    
    def _handle_dynamic_swarm(
        self,
        query: str,
        classification: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Route query to dynamic swarm"""
        
        if not self.swarm_builder:
            # Swarm not initialized yet - fallback to static agent
            orchestrator_logger.warning("Dynamic swarm not available, falling back to direct chat")
            return self.agents["direct_chat"].run(query, context)
        
        orchestrator_logger.info("→ Building dynamic swarm...")
        
        # Execute swarm
        result = self.swarm_builder.build_and_run(query, context)
        
        # Ensure metadata exists
        if "metadata" not in result:
            result["metadata"] = {}
        
        result["metadata"]["routing"] = "dynamic_swarm"
        
        return result
    
    def _retrieve_memory(
        self,
        query: str,
        user_id: str,
        session_id: str
    ) -> Dict[str, Any]:
        """Retrieve relevant context from memory"""
        
        if not self.memory_manager:
            return {}
        
        try:
            # Get conversation history (short-term)
            conversation_history = self.memory_manager.get_conversation_history(session_id)
            
            # Get relevant facts (long-term)
            relevant_facts = self.memory_manager.search_memories(query, user_id)
            
            return {
                "conversation_history": conversation_history,
                "relevant_facts": relevant_facts
            }
        except Exception as e:
            print(f"⚠️  Memory retrieval error: {e}")
            return {}
    
    def _store_to_memory(
        self,
        query: str,
        result: Dict[str, Any],
        user_id: str,
        session_id: str
    ):
        """Store query and response to memory"""
        
        if not self.memory_manager:
            return
        
        try:
            # Store to conversation history (short-term)
            self.memory_manager.add_to_conversation(
                session_id=session_id,
                user_message=query,
                assistant_message=result.get("answer", "")
            )
            
            # Extract and store important facts (long-term)
            self.memory_manager.extract_and_store_facts(
                query=query,
                response=result.get("answer", ""),
                user_id=user_id
            )
        except Exception as e:
            print(f"⚠️  Memory storage error: {e}")
    
    def _validate_with_critic(
        self,
        query: str,
        result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Validate response with critic agent"""
        
        try:
            validation = self.critic.validate(query, result)
            
            if not validation["approved"]:
                # Check if it's a timeout error - don't retry timeouts
                is_timeout = "timeout" in validation["reason"].lower() or "timed out" in validation["reason"].lower()
                
                if not is_timeout:
                    # Retry with feedback (max 1 retry for non-timeout errors)
                    orchestrator_logger.warning(f"Critic rejected: {validation['reason']}")
                    orchestrator_logger.info("Retrying with feedback...")
                    
                    # Get the agent that produced the result
                    agent_name = result.get("metadata", {}).get("agent_name", "direct_chat")
                    agent = self.agents.get(agent_name)
                    
                    if agent:
                        # Retry with critic feedback
                        retry_context = {
                            "critic_feedback": validation["reason"]
                        }
                        result = agent.run(query, retry_context)
                else:
                    orchestrator_logger.warning(f"Critic rejected due to timeout - skipping retry: {validation['reason']}")
            
            # Add critic validation to metadata
            result["metadata"]["critic_validation"] = validation
            
            return result
            
        except Exception as e:
            print(f"⚠️  Critic validation error: {e}")
            return result
    
    def _handle_error(
        self,
        query: str,
        error: str,
        execution_time: float
    ) -> Dict[str, Any]:
        """Handle orchestrator errors gracefully"""
        
        return {
            "query": query,
            "answer": f"I encountered an error processing your request: {error}",
            "sources": [],
            "metadata": {
                "error": error,
                "has_error": True,  # Marker for error responses
                "execution_time": round(execution_time, 3),
                "routing": "error"
            }
        }
    
    def set_memory_manager(self, memory_manager):
        """Set memory manager (called after Phase 5)"""
        self.memory_manager = memory_manager
        print("✓ Memory Manager connected to orchestrator")
    
    def set_swarm_builder(self, swarm_builder):
        """Set swarm builder (called after Phase 4)"""
        self.swarm_builder = swarm_builder
        print("✓ Swarm Builder connected to orchestrator")
    
    def set_critic(self, critic):
        """Set critic agent (called after Phase 6)"""
        self.critic = critic
        print("✓ Critic Agent connected to orchestrator")
    
    def get_status(self) -> Dict[str, Any]:
        """Get orchestrator status"""
        return {
            "static_agents": list(self.agents.keys()),
            "memory_enabled": self.memory_manager is not None,
            "swarm_enabled": self.swarm_builder is not None,
            "critic_enabled": self.critic is not None
        }


# Test the orchestrator
if __name__ == "__main__":
    from services.initialize_tools import initialize_all_tools
    
    print("\n" + "="*60)
    print("🧪 Testing Main Orchestrator")
    print("="*60 + "\n")
    
    # Initialize tools
    initialize_all_tools()
    
    # Create orchestrator
    orchestrator = MainOrchestrator()
    
    # Test queries
    test_queries = [
        "What is 2+2?",
        "What's the weather in Mumbai?",
        "Calculate factorial of 5 in Python"
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n{i}. Testing: \"{query}\"")
        print("-" * 60)
        
        result = orchestrator.run(query)
        
        print(f"Route: {result['metadata']['routing']}")
        print(f"Agent: {result['metadata'].get('agent_name', 'N/A')}")
        print(f"Answer: {result['answer'][:200]}...")
        print(f"Time: {result['metadata']['orchestrator']['execution_time']}s")
    
    print("\n" + "="*60)
    print("✅ Orchestrator tests complete")
    print("="*60)
