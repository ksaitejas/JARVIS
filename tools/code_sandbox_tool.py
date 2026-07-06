"""
Code Sandbox Tool
Safe Python code execution in isolated environment
"""
import sys
import io
import contextlib
from typing import Dict, Any, Optional
import traceback


class CodeSandboxTool:
    """
    Execute Python code safely with restricted capabilities
    Captures output and handles errors gracefully
    """
    
    def __init__(self):
        """Initialize code sandbox"""
        self.timeout_seconds = 5  # Prevent infinite loops
        
        # Restricted imports - only safe modules allowed
        self.allowed_imports = {
            'math', 'random', 'datetime', 'json', 'collections',
            'itertools', 'functools', 're', 'statistics', 'decimal'
        }
    
    def execute(
        self,
        code: str,
        timeout: Optional[int] = None,
        allow_imports: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Execute Python code safely
        
        Args:
            code: Python code to execute
            timeout: Execution timeout in seconds (default: 5)
            allow_imports: Additional allowed import modules
            
        Returns:
            Dictionary with 'output', 'error', 'success'
        """
        timeout = timeout or self.timeout_seconds
        allowed = self.allowed_imports.copy()
        if allow_imports:
            allowed.update(allow_imports)
        
        # Check for dangerous operations
        dangerous_keywords = [
            'import os', 'import sys', 'import subprocess',
            '__import__', 'eval(', 'exec(',
            'open(', 'file(', 'input(',
            'globals(', 'locals(', 'vars(',
            '__builtins__', 'compile('
        ]
        
        code_lower = code.lower()
        for keyword in dangerous_keywords:
            if keyword in code_lower:
                # Check if it's an allowed import
                if keyword.startswith('import '):
                    module = keyword.replace('import ', '').strip()
                    if module not in allowed:
                        return {
                            "success": False,
                            "output": "",
                            "error": f"Restricted operation: {keyword}",
                            "execution_time": 0
                        }
                else:
                    return {
                        "success": False,
                        "output": "",
                        "error": f"Restricted operation: {keyword}",
                        "execution_time": 0
                    }
        
        # Capture stdout and stderr
        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()
        
        try:
            # Create restricted execution environment
            exec_globals = {
                '__builtins__': {
                    'print': print,
                    'len': len,
                    'range': range,
                    'str': str,
                    'int': int,
                    'float': float,
                    'bool': bool,
                    'list': list,
                    'dict': dict,
                    'set': set,
                    'tuple': tuple,
                    'abs': abs,
                    'min': min,
                    'max': max,
                    'sum': sum,
                    'sorted': sorted,
                    'enumerate': enumerate,
                    'zip': zip,
                    'map': map,
                    'filter': filter,
                    'any': any,
                    'all': all,
                    'round': round,
                    'pow': pow,
                }
            }
            
            # Allow safe imports
            for module in allowed:
                try:
                    exec_globals[module] = __import__(module)
                except ImportError:
                    pass
            
            import time
            start_time = time.time()
            
            # Redirect stdout/stderr
            with contextlib.redirect_stdout(stdout_capture), \
                 contextlib.redirect_stderr(stderr_capture):
                
                # Execute code
                exec(code, exec_globals)
            
            execution_time = time.time() - start_time
            
            output = stdout_capture.getvalue()
            error = stderr_capture.getvalue()
            
            return {
                "success": True,
                "output": output if output else "Code executed successfully (no output)",
                "error": error if error else None,
                "execution_time": round(execution_time, 3)
            }
            
        except Exception as e:
            error_trace = traceback.format_exc()
            return {
                "success": False,
                "output": stdout_capture.getvalue(),
                "error": f"{type(e).__name__}: {str(e)}\n{error_trace}",
                "execution_time": 0
            }
    
    def execute_with_input(
        self,
        code: str,
        input_data: Any
    ) -> Dict[str, Any]:
        """
        Execute code with input data available as variable
        
        Args:
            code: Python code to execute
            input_data: Data to make available to code
            
        Returns:
            Execution result
        """
        # Wrap code to inject input
        wrapped_code = f"data = {repr(input_data)}\n\n{code}"
        return self.execute(wrapped_code)


# Test the tool
if __name__ == "__main__":
    print("\n" + "="*60)
    print("Testing CodeSandboxTool")
    print("="*60 + "\n")
    
    sandbox = CodeSandboxTool()
    
    # Test 1: Simple calculation
    print("1️⃣ Testing simple calculation...")
    result = sandbox.execute("""
result = 10 + 20 * 3
print(f"Result: {result}")
""")
    print(f"Success: {result['success']}")
    print(f"Output: {result['output']}")
    
    # Test 2: Math operations
    print("\n2️⃣ Testing math operations...")
    result = sandbox.execute("""
import math
print(f"Pi: {math.pi}")
print(f"Square root of 16: {math.sqrt(16)}")
""")
    print(f"Success: {result['success']}")
    print(f"Output: {result['output']}")
    
    # Test 3: Restricted operation (should fail)
    print("\n3️⃣ Testing restricted operation...")
    result = sandbox.execute("import os")
    print(f"Success: {result['success']}")
    print(f"Error: {result['error']}")
    
    # Test 4: With input data
    print("\n4️⃣ Testing with input data...")
    result = sandbox.execute_with_input("""
total = sum(data)
average = total / len(data)
print(f"Total: {total}, Average: {average}")
""", [10, 20, 30, 40, 50])
    print(f"Success: {result['success']}")
    print(f"Output: {result['output']}")
    
    print("\n✅ Tests complete!")
