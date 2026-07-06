"""
Swarm Builder Wrapper
Wraps Swarms AutoSwarmBuilder for dynamic agent creation
Integrates with JARVIS tools and Groq LLM
"""
import sys
import os
# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any, List, Optional
from services.llm_service import get_llm_service
from services.tool_registry import get_tool_registry
import time


class SwarmBuilderWrapper:
    """
    Wrapper for Swarms AutoSwarmBuilder
    Creates dynamic agent teams for complex multi-step tasks
    """
    
    def __init__(self):
        """Initialize swarm builder"""
        self.llm = get_llm_service()
        self.tool_registry = get_tool_registry()
        
        # Import swarms - will raise ImportError if not available
        from swarms import Agent
        from swarm_models import OpenAIChat
        self.Agent = Agent
        print("✓ Swarms framework available")
    
    def build_and_run(
        self,
        query: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Build dynamic swarm and execute task
        
        Args:
            query: User's complex query
            context: Optional context
            
        Returns:
            Aggregated result from swarm execution
        """
        start_time = time.time()
        
        # STEP 1: Analyze task and create agent plan
        print("🔍 [SWARM] Analyzing task and creating agent plan...")
        agent_plan = self._create_agent_plan(query)
        print(f"🤖 [SWARM] Created plan with {len(agent_plan)} agents:")
        for i, agent_spec in enumerate(agent_plan, 1):
            caps = ", ".join(agent_spec.get('capabilities', []))
            print(f"   {i}. {agent_spec['name']} - {agent_spec['role']}")
            print(f"      Capabilities: {caps}")
        
        # STEP 2: Create agents based on plan
        agents = self._create_agents(agent_plan)
        
        # STEP 3: Execute agents in sequence or parallel
        print(f"⚡ [SWARM] Executing {len(agents)} agents...")
        results = self._execute_agents(agents, query, context)
        
        # STEP 4: Aggregate results
        print("🔗 [SWARM] Aggregating results...")
        final_answer = self._aggregate_results(query, results)
        
        execution_time = time.time() - start_time
        print(f"✅ [SWARM] Complete | {len(agents)} agents | {execution_time:.2f}s")
        
        return {
            "answer": final_answer,
            "sources": self._extract_sources(results),
            "metadata": {
                "routing": "dynamic_swarm",
                "num_agents": len(agents),
                "agent_names": [a["name"] for a in agent_plan],
                "execution_time": round(execution_time, 3),
                "swarm_results": results
            }
        }
    
    def _create_agent_plan(self, query: str) -> List[Dict[str, Any]]:
        """
        Use LLM to create plan for agent team
        
        Returns:
            List of agent specifications
        """
        planning_prompt = f"""You are an expert at decomposing complex tasks into agent teams.

Task: {query}

Available capabilities:
- web_search: Search the web for CURRENT information (prices, specs, news, data)
- direct_reasoning: Use LLM reasoning and knowledge (analysis, synthesis, explanations)
- code_execution: Execute code for complex calculations ONLY
- file_operations: Read/write documents ONLY if explicitly requested

IMPORTANT RULES:
1. ALWAYS use web_search for: prices, specifications, current events, real-time data
2. Prefer direct_reasoning over code_execution for simple analysis
3. ONLY use code_execution if complex math/algorithms are needed
4. ONLY use file_operations if user explicitly asks to read/write files
5. Keep teams small: 2-3 agents is usually enough

Design a team of 2-3 specialized agents to complete this task.

For each agent, specify:
1. Name (e.g., "ResearchAgent", "AnalysisAgent")
2. Role (what they do)
3. Capabilities (which tools they need - be minimal!)
4. Dependencies (which agents they depend on, if any)

Return JSON array:
[
  {{
    "name": "Agent1Name",
    "role": "What this agent does",
    "capabilities": ["tool1", "tool2"],
    "dependencies": []
  }},
  ...
]

Return ONLY the JSON array, no explanation."""

        try:
            response = self.llm.chat(
                messages=[{"role": "user", "content": planning_prompt}],
                json_mode=True
            )
            
            import json
            parsed = json.loads(response)
            
            # Handle both formats: [...] or {"agents": [...]}
            if isinstance(parsed, dict) and "agents" in parsed:
                agent_plan = parsed["agents"]
            elif isinstance(parsed, list):
                agent_plan = parsed
            else:
                raise ValueError("Invalid agent plan format")
            
            # Validate plan
            if not isinstance(agent_plan, list) or len(agent_plan) == 0:
                raise ValueError("Agent plan is empty")
            
            return agent_plan
            
        except Exception as e:
            print(f"⚠️  [SWARM] Agent plan failed: {e}, using fallback")
            
            # Fallback: create simple 2-agent plan
            return [
                {
                    "name": "ResearchAgent",
                    "role": "Research and gather information",
                    "capabilities": ["web_search", "direct_reasoning"],
                    "dependencies": []
                },
                {
                    "name": "SynthesisAgent",
                    "role": "Synthesize information and create final answer",
                    "capabilities": ["direct_reasoning"],
                    "dependencies": ["ResearchAgent"]
                }
            ]
    
    def _create_agents(self, agent_plan: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Create agent instances from plan
        
        Returns:
            List of agent configurations
        """
        agents = []
        
        for spec in agent_plan:
            # Create system prompt for agent
            system_prompt = f"""You are {spec['name']}.

Your role: {spec['role']}

Your capabilities: {', '.join(spec['capabilities'])}

Work collaboratively with other agents to complete the overall task.
Focus only on your specific role.
Be concise and precise."""

            agent_config = {
                "name": spec["name"],
                "role": spec["role"],
                "capabilities": spec["capabilities"],
                "dependencies": spec.get("dependencies", []),
                "system_prompt": system_prompt
            }
            
            agents.append(agent_config)
        
        return agents
    
    def _execute_agents(
        self,
        agents: List[Dict[str, Any]],
        query: str,
        context: Optional[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Execute agents in order, passing results between them
        
        Returns:
            List of agent results
        """
        results = []
        agent_outputs = {}  # Store outputs for dependencies
        
        for agent_config in agents:
            # Check if dependencies are met
            deps = agent_config.get("dependencies", [])
            dep_outputs = {dep: agent_outputs.get(dep, "") for dep in deps}
            
            # Build agent-specific query
            agent_query = self._build_agent_query(
                query,
                agent_config,
                dep_outputs,
                context
            )
            
            # Execute agent
            agent_result = self._execute_single_agent(agent_config, agent_query)
            
            # Store result
            agent_outputs[agent_config["name"]] = agent_result["output"]
            results.append({
                "agent_name": agent_config["name"],
                "role": agent_config["role"],
                "output": agent_result["output"],
                "sources": agent_result.get("sources", [])
            })
        
        return results
    
    def _build_agent_query(
        self,
        original_query: str,
        agent_config: Dict[str, Any],
        dependency_outputs: Dict[str, str],
        context: Optional[Dict[str, Any]]
    ) -> str:
        """Build query specific to this agent"""
        
        query_parts = [f"Original task: {original_query}"]
        query_parts.append(f"\nYour role: {agent_config['role']}")
        
        if dependency_outputs:
            query_parts.append("\nPrevious agents' outputs:")
            for agent_name, output in dependency_outputs.items():
                query_parts.append(f"\n{agent_name}: {output[:500]}...")
        
        query_parts.append(f"\nYour task: Complete your role ({agent_config['role']}) based on the original task and previous outputs.")
        
        return "\n".join(query_parts)
    
    def _execute_single_agent(
        self,
        agent_config: Dict[str, Any],
        query: str
    ) -> Dict[str, Any]:
        """Execute a single agent with its capabilities"""
        
        capabilities = agent_config.get("capabilities", [])
        
        # Determine if agent needs tools
        if "web_search" in capabilities:
            # Use web search agent
            from agents import WebSearchAgent
            agent = WebSearchAgent()
            result = agent.run(query)
            return {
                "output": result["answer"],
                "sources": result.get("sources", [])
            }
        
        elif "code_execution" in capabilities:
            # Use code executor agent
            from agents import CodeExecutorAgent
            agent = CodeExecutorAgent()
            result = agent.run(query)
            return {
                "output": result["answer"],
                "sources": result.get("sources", [])
            }
        
        elif "file_operations" in capabilities:
            # Use file operations agent
            from agents import FileOperationsAgent
            agent = FileOperationsAgent()
            result = agent.run(query)
            return {
                "output": result["answer"],
                "sources": result.get("sources", [])
            }
        
        else:
            # Use direct reasoning (LLM only)
            response = self.llm.chat_with_system(
                user_message=query,
                system_prompt=agent_config["system_prompt"]
            )
            return {
                "output": response,
                "sources": ["llm_reasoning"]
            }
    
    def _aggregate_results(
        self,
        query: str,
        results: List[Dict[str, Any]]
    ) -> str:
        """Aggregate all agent results into final answer"""
        
        # Build aggregation prompt
        agent_outputs = "\n\n".join([
            f"**{r['agent_name']}** ({r['role']}):\n{r['output']}"
            for r in results
        ])
        
        aggregation_prompt = f"""You are synthesizing outputs from multiple specialized agents.

Original query: {query}

Agent outputs:
{agent_outputs}

Create a cohesive final answer that:
1. Directly answers the original query
2. Integrates insights from all agents
3. Is well-structured and clear
4. Cites which agent provided which information

Final answer:"""

        final_answer = self.llm.chat_with_system(
            user_message=aggregation_prompt,
            system_prompt="You are a synthesis agent. Combine multiple agent outputs into a coherent final answer."
        )
        
        return final_answer
    
    def _extract_sources(self, results: List[Dict[str, Any]]) -> List[str]:
        """Extract all sources from agent results"""
        sources = []
        for result in results:
            sources.extend(result.get("sources", []))
        return list(set(sources))  # Deduplicate


# Test the swarm builder
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🌀 Testing Swarm Builder")
    print("="*60 + "\n")
    
    builder = SwarmBuilderWrapper()
    
    # Test complex query
    query = "Research the top 3 programming languages for web development and explain why each is popular"
    
    print(f"Query: {query}\n")
    result = builder.build_and_run(query)
    
    print(f"\nAgents used: {result['metadata'].get('num_agents', 0)}")
    print(f"Agent names: {result['metadata'].get('agent_names', [])}")
    print(f"\nFinal answer:\n{result['answer'][:500]}...")
    print(f"\nExecution time: {result['metadata'].get('execution_time', 0)}s")
    
    print("\n" + "="*60)
    print("✅ Swarm Builder test complete")
    print("="*60)
