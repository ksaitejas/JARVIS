"""
Code Executor Agent
Executes code in multiple languages using Docker isolation (Claude-style)
"""
from typing import Dict, Any, Optional
from .base_agent import BaseAgent
from tools.docker_code_executor import DockerCodeExecutor


class CodeExecutorAgent(BaseAgent):
    """
    Specialist agent for code execution tasks
    Executes code in 10+ languages using Docker isolation (production-grade)
    """
    
    def __init__(self):
        system_prompt = """You are a multi-language code execution specialist.

Your capabilities:
- Write and execute code in Python, JavaScript, Go, Rust, Java, C++, C, Ruby, PHP, Bash
- Perform calculations, data analysis, and algorithms
- Run in isolated Docker containers (production-grade security)
- Support for compiled and interpreted languages

When given a task:
1. Determine the best language for the task (default: Python)
2. Write clean, efficient code
3. Execute it in isolated Docker container
4. Return results with explanation

Language selection guidelines:
- Python: Data analysis, ML, general scripting
- JavaScript: Web-related tasks, JSON processing
- Go: Performance-critical tasks, concurrency
- Rust: Memory safety, systems programming
- Java/C++/C: When specifically requested
- Bash: System operations, file manipulation

Always explain what the code does and why you chose that language."""
        
        super().__init__(
            name="CodeExecutorAgent",
            description="Executes code in 10+ languages using Docker isolation",
            system_prompt=system_prompt,
            tools=["docker_code_executor"]
        )
        
        # Initialize Docker executor
        try:
            self.executor = DockerCodeExecutor(
                max_memory="512m",      # 512MB RAM limit
                max_cpu_quota=100000,   # 1 full CPU core
                timeout=15,             # 15 second timeout
                enable_network=False    # No network access by default
            )
            self.docker_available = True
        except Exception as e:
            print(f"⚠️  Docker not available: {e}")
            print("   Code execution will be limited. Install Docker Desktop to enable.")
            self.executor = None
            self.docker_available = False
    
    def run(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Execute code based on query
        
        Args:
            query: User's request (should involve code execution)
            context: Optional context including language preference, data, etc.
            
        Returns:
            Dictionary with 'answer', 'sources', 'metadata'
        """
        if not self.docker_available:
            return {
                "answer": "❌ Docker not available. Code execution requires Docker Desktop.\n\nInstall from: https://www.docker.com/products/docker-desktop",
                "sources": [],
                "metadata": {
                    "agent": self.name,
                    "error": "Docker not available"
                }
            }
        
        try:
            # Extract language preference from context or query
            language = self._detect_language(query, context)
            
            # Check if code should be executed or just generated
            should_execute = self._should_execute_code(query)
            
            # Use LLM to generate code from query
            code_generation_prompt = f"""Generate {language} code to solve this task: {query}

Requirements:
- Write production-quality code
- Include comments explaining the logic
- Make it concise but complete
- For Python: use standard library when possible
- For other languages: use language best practices
- Do NOT use interactive input (no Scanner, input(), etc.)
- Use hardcoded example values if needed

Return ONLY the code, no markdown formatting, no explanation."""
            
            generated_code = self.chat(code_generation_prompt)
            
            # Clean up code (remove markdown code blocks if present)
            code = self._extract_code(generated_code)
            
            # MODE A: Just generate code (no execution)
            if not should_execute:
                return {
                    "answer": f"""```{language}
{code}
```""",
                    "sources": ["code_generation"],
                    "metadata": {
                        "agent": self.name,
                        "language": language,
                        "code": code,
                        "mode": "generation_only",
                        "executed": False
                    }
                }
            
            # MODE B: Generate and execute code
            # Execute code in Docker
            result = self.executor.execute(code, language=language, timeout=20)
            
            # Determine if user wants to see the code or just the result
            show_code = self._should_show_code(query)
            
            # Format response
            if result.success:
                if show_code:
                    # User asked for code - show everything
                    answer = f"""**Code executed successfully** ✓ ({language})

```{language}
{code}
```

**Output:**
```
{result.output.strip()}
```

⏱️ Execution time: {result.execution_time}s"""
                else:
                    # User just wants the answer - show only output
                    answer = result.output.strip()
            else:
                # Try to fix the error
                answer = f"""**Code execution failed** ✗

```{language}
{code}
```

**Error:**
```
{result.error}
```

Let me try to fix this..."""
                
                # Attempt one retry ONLY if it's a simple fixable error (not timeout)
                is_timeout = "timed out" in result.error.lower() or "timeout" in result.error.lower()
                
                if not is_timeout:
                    retry_prompt = f"""The following {language} code failed with an error:

```{language}
{code}
```

Error: {result.error}

Fix the code and return ONLY the corrected code, no explanation."""
                    
                    fixed_code = self.chat(retry_prompt)
                    fixed_code = self._extract_code(fixed_code)
                    
                    retry_result = self.executor.execute(fixed_code, language=language)
                    
                    if retry_result.success:
                        answer = f"""**Fixed and executed successfully** ✓

```{language}
{fixed_code}
```

**Output:**
```
{retry_result.output.strip()}
```

⏱️ Execution time: {retry_result.execution_time}s"""
                        result = retry_result
                        code = fixed_code
                else:
                    # Timeout error - don't retry, it will just timeout again
                    answer += "\n\n⚠️ Timeout error - code took too long to execute. Skipping retry."
            
            return {
                "answer": answer,
                "sources": ["docker_code_execution"],
                "metadata": {
                    "agent": self.name,
                    "language": language,
                    "code": code,
                    "mode": "execution",
                    "execution_success": result.success,
                    "execution_time": result.execution_time,
                    "exit_code": result.exit_code,
                    "executed": True
                }
            }
            
        except Exception as e:
            return {
                "answer": f"Code execution error: {str(e)}",
                "sources": [],
                "metadata": {
                    "agent": self.name,
                    "error": str(e)
                }
            }
    
    def _should_execute_code(self, query: str) -> bool:
        """
        Determine if code should be executed or just generated
        
        Args:
            query: User's query
            
        Returns:
            True if should execute, False if just generate code
        """
        query_lower = query.lower()
        
        # Keywords that indicate user wants CODE GENERATION ONLY (no execution)
        code_only_keywords = [
            "give me code", "show me code", "write code", "create code",
            "code for", "program for", "function for", "script for",
            "implementation for", "how to write", "example code",
            "give me a function", "write a function", "create a function",
            "show me a program", "code to", "write a program"
        ]
        
        # Keywords that indicate user wants CODE EXECUTION
        execute_keywords = [
            "run", "execute", "calculate", "compute", "solve",
            "what is", "find", "get result", "evaluate",
            "test this", "try this", "run this code"
        ]
        
        # Check for code-only keywords first (higher priority)
        for keyword in code_only_keywords:
            if keyword in query_lower:
                return False  # Just generate, don't execute
        
        # Check for execution keywords
        for keyword in execute_keywords:
            if keyword in query_lower:
                return True  # Generate and execute
        
        # Default: If unclear, execute (safer - proves code works)
        return True
    
    def _should_show_code(self, query: str) -> bool:
        """
        Determine if user wants to see the code or just the result
        
        Args:
            query: User's query
            
        Returns:
            True if user wants code, False if just wants result
        """
        query_lower = query.lower()
        
        # Keywords that indicate user wants to see code
        code_keywords = [
            "code", "program", "function", "script", "implementation",
            "write", "create", "build", "develop", "show me code",
            "how to", "algorithm", "example", "snippet"
        ]
        
        # Keywords that indicate user just wants the answer
        result_keywords = [
            "what is", "calculate", "compute", "solve", "result",
            "answer", "output", "value", "equals"
        ]
        
        # Check if user explicitly wants code
        wants_code = any(keyword in query_lower for keyword in code_keywords)
        
        # Check if user just wants result
        wants_result = any(keyword in query_lower for keyword in result_keywords)
        
        # If explicitly wants result, don't show code
        if wants_result and not wants_code:
            return False
        
        # If explicitly wants code, show it
        if wants_code:
            return True
        
        # Default: show code (safe default for code executor)
        return True
    
    def _detect_language(self, query: str, context: Optional[Dict[str, Any]]) -> str:
        """
        Detect which programming language to use
        
        Args:
            query: User's query
            context: Optional context with language hint
            
        Returns:
            Language name
        """
        # Check context first
        if context and "language" in context:
            return context["language"]
        
        # Check query for explicit language mentions
        query_lower = query.lower()
        
        language_keywords = {
            "python": ["python", "py", "pandas", "numpy"],
            "javascript": ["javascript", "js", "node", "nodejs"],
            "typescript": ["typescript", "ts"],
            "go": ["go", "golang"],
            "rust": ["rust", "cargo"],
            "java": ["java"],
            "cpp": ["c++", "cpp"],
            "c": ["c language", "in c"],
            "ruby": ["ruby", "rb"],
            "php": ["php"],
            "bash": ["bash", "shell", "sh"]
        }
        
        for lang, keywords in language_keywords.items():
            if any(kw in query_lower for kw in keywords):
                return lang
        
        # Default to Python
        return "python"
    
    def _extract_code(self, text: str) -> str:
        """
        Extract Python code from LLM response
        Handles markdown code blocks
        
        Args:
            text: Text that may contain code
            
        Returns:
            Cleaned Python code
        """
        # Remove markdown code blocks
        if "```python" in text:
            start = text.find("```python") + len("```python")
            end = text.find("```", start)
            code = text[start:end].strip()
        elif "```" in text:
            start = text.find("```") + 3
            end = text.find("```", start)
            code = text[start:end].strip()
        else:
            code = text.strip()
        
        return code
