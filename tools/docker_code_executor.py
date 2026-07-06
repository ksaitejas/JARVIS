"""
Docker Code Executor - Production Grade
Multi-language code execution in isolated Docker containers
Implements Claude-style security model
"""
import docker
import json
import re
import time
from typing import Dict, Any, Optional, List
from dataclasses import dataclass


@dataclass
class ExecutionResult:
    """Result of code execution"""
    success: bool
    output: str
    error: Optional[str]
    execution_time: float
    language: str
    exit_code: int
    memory_used: Optional[int] = None


class DockerCodeExecutor:
    """
    Production-grade code executor using Docker
    Implements multi-layered security like Claude/ChatGPT
    """
    
    # Supported languages and their Docker images
    LANGUAGE_CONFIGS = {
        "python": {
            "image": "python:3.11-slim",
            "command_template": "python -c '{code}'",
            "file_extension": ".py"
        },
        "javascript": {
            "image": "node:20-alpine",
            "command_template": "node -e '{code}'",
            "file_extension": ".js"
        },
        "typescript": {
            "image": "node:20-alpine",
            "command_template": "npx ts-node -e '{code}'",
            "file_extension": ".ts"
        },
        "go": {
            "image": "golang:1.21-alpine",
            "command_template": "go run /tmp/main.go",
            "file_extension": ".go",
            "needs_file": True
        },
        "rust": {
            "image": "rust:1.75-alpine",
            "command_template": "rustc /tmp/main.rs -o /tmp/main && /tmp/main",
            "file_extension": ".rs",
            "needs_file": True
        },
        "java": {
            "image": "eclipse-temurin:17-alpine",
            "command_template": "javac /tmp/Main.java && java -cp /tmp Main",
            "file_extension": ".java",
            "needs_file": True
        },
        "cpp": {
            "image": "gcc:13-alpine",
            "command_template": "g++ /tmp/main.cpp -o /tmp/main && /tmp/main",
            "file_extension": ".cpp",
            "needs_file": True
        },
        "c": {
            "image": "gcc:13-alpine",
            "command_template": "gcc /tmp/main.c -o /tmp/main && /tmp/main",
            "file_extension": ".c",
            "needs_file": True
        },
        "ruby": {
            "image": "ruby:3.2-alpine",
            "command_template": "ruby -e '{code}'",
            "file_extension": ".rb"
        },
        "php": {
            "image": "php:8.2-cli-alpine",
            "command_template": "php -r '{code}'",
            "file_extension": ".php"
        },
        "bash": {
            "image": "bash:5.2-alpine3.19",
            "command_template": "bash -c '{code}'",
            "file_extension": ".sh"
        }
    }
    
    def __init__(
        self,
        max_memory: str = "256m",
        max_cpu_quota: int = 50000,  # 50% of 1 core
        timeout: int = 10,
        enable_network: bool = False
    ):
        """
        Initialize Docker code executor
        
        Args:
            max_memory: Maximum memory (e.g., "256m", "512m", "1g")
            max_cpu_quota: CPU quota (100000 = 1 full core)
            timeout: Execution timeout in seconds
            enable_network: Whether to allow network access
        """
        try:
            self.client = docker.from_env()
            # Test Docker connection
            self.client.ping()
        except docker.errors.DockerException as e:
            raise Exception(f"Docker not available: {e}\n\nPlease install Docker Desktop: https://www.docker.com/products/docker-desktop")
        
        self.max_memory = max_memory
        self.max_cpu_quota = max_cpu_quota
        self.timeout = timeout
        self.enable_network = enable_network
        
        print("✓ DockerCodeExecutor initialized")
    
    def execute(
        self,
        code: str,
        language: str = "python",
        timeout: Optional[int] = None,
        enable_network: Optional[bool] = None
    ) -> ExecutionResult:
        """
        Execute code in isolated Docker container
        
        Args:
            code: Code to execute
            language: Programming language
            timeout: Override default timeout
            enable_network: Override network setting
            
        Returns:
            ExecutionResult with output, errors, and metadata
        """
        # Validate language
        if language not in self.LANGUAGE_CONFIGS:
            return ExecutionResult(
                success=False,
                output="",
                error=f"Unsupported language: {language}. Supported: {', '.join(self.LANGUAGE_CONFIGS.keys())}",
                execution_time=0,
                language=language,
                exit_code=-1
            )
        
        # LAYER 1: Static Analysis
        static_check = self._static_analysis(code, language)
        if not static_check["safe"]:
            return ExecutionResult(
                success=False,
                output="",
                error=f"Security check failed: {static_check['reason']}",
                execution_time=0,
                language=language,
                exit_code=-1
            )
        
        # LAYER 2: Docker Execution
        config = self.LANGUAGE_CONFIGS[language]
        timeout = timeout or self.timeout
        enable_network = enable_network if enable_network is not None else self.enable_network
        
        try:
            # Pull image if not exists
            self._ensure_image(config["image"])
            
            # Prepare command
            command = self._prepare_command(code, config)
            
            # Execute in Docker with manual lifecycle management
            start_time = time.time()
            
            # Create container (don't start yet)
            container = self.client.containers.create(
                image=config["image"],
                command=["sh", "-c", command],
                
                # Resource limits
                mem_limit=self.max_memory,
                cpu_quota=self.max_cpu_quota,
                
                # Security settings
                network_disabled=not enable_network,
                read_only=False,  # Some languages need write for compilation
                security_opt=["no-new-privileges"],
                cap_drop=["ALL"],  # Drop all Linux capabilities
                user="nobody"  # Run as non-root
            )
            
            try:
                # Start container and wait for completion
                container.start()
                result = container.wait(timeout=timeout)
                
                # Get output (both stdout and stderr)
                output = container.logs(stdout=True, stderr=False).decode('utf-8')
                stderr = container.logs(stdout=False, stderr=True).decode('utf-8')
                
                execution_time = time.time() - start_time
                
                # Check exit code
                exit_code = result.get('StatusCode', 0)
                
                if exit_code == 0:
                    # Success - validate output
                    validated_output = self._validate_output(output)
                    
                    return ExecutionResult(
                        success=True,
                        output=validated_output,
                        error=None,
                        execution_time=round(execution_time, 3),
                        language=language,
                        exit_code=exit_code
                    )
                else:
                    # Non-zero exit - treat as error
                    return ExecutionResult(
                        success=False,
                        output=output,
                        error=stderr or "Process exited with non-zero code",
                        execution_time=round(execution_time, 3),
                        language=language,
                        exit_code=exit_code
                    )
            
            finally:
                # Always cleanup - remove container
                try:
                    container.remove(force=True)
                except:
                    pass  # Ignore cleanup errors
            
        except docker.errors.ContainerError as e:
            # Container exited with non-zero code
            execution_time = time.time() - start_time
            
            return ExecutionResult(
                success=False,
                output=e.stdout.decode('utf-8') if e.stdout else "",
                error=e.stderr.decode('utf-8') if e.stderr else str(e),
                execution_time=round(execution_time, 3),
                language=language,
                exit_code=e.exit_status
            )
            
        except Exception as e:
            return ExecutionResult(
                success=False,
                output="",
                error=f"Execution error: {str(e)}",
                execution_time=0,
                language=language,
                exit_code=-1
            )
    
    def _static_analysis(self, code: str, language: str) -> Dict[str, Any]:
        """
        LAYER 1: Static code analysis before execution
        Check for obviously dangerous patterns
        """
        # Common dangerous patterns across languages
        dangerous_patterns = {
            "python": [
                (r'__import__\s*\(', "Dynamic imports not allowed"),
                (r'eval\s*\(', "eval() not allowed"),
                (r'exec\s*\(', "exec() not allowed"),
                (r'compile\s*\(', "compile() not allowed"),
                (r'globals\s*\(\)', "globals() not allowed"),
                (r'locals\s*\(\)', "locals() not allowed"),
            ],
            "javascript": [
                (r'eval\s*\(', "eval() not allowed"),
                (r'Function\s*\(', "Function constructor not allowed"),
                (r'require\s*\([\'"]child_process', "child_process not allowed"),
                (r'require\s*\([\'"]fs', "Filesystem access restricted"),
            ],
            "bash": [
                (r'rm\s+-rf\s+/', "Dangerous rm command detected"),
                (r':\(\)\{.*:\|:.*\}', "Fork bomb detected"),
                (r'mkfs\.', "Filesystem formatting not allowed"),
                (r'dd\s+if=.*of=/dev/', "Direct disk access not allowed"),
            ]
        }
        
        # Check language-specific patterns
        if language in dangerous_patterns:
            for pattern, reason in dangerous_patterns[language]:
                if re.search(pattern, code, re.IGNORECASE):
                    return {"safe": False, "reason": reason}
        
        # Check for excessively long code (potential DoS)
        if len(code) > 50000:  # 50KB limit
            return {"safe": False, "reason": "Code too long (max 50KB)"}
        
        return {"safe": True}
    
    def _validate_output(self, output: str) -> str:
        """
        LAYER 3: Validate output for sensitive data
        Redact potential secrets/credentials
        """
        # Patterns for sensitive data
        sensitive_patterns = [
            (r'-----BEGIN (?:RSA |DSA |EC )?PRIVATE KEY-----', '[PRIVATE KEY REDACTED]'),
            (r'sk_live_[a-zA-Z0-9]{24,}', '[API KEY REDACTED]'),
            (r'ghp_[a-zA-Z0-9]{36}', '[GITHUB TOKEN REDACTED]'),
            (r'gho_[a-zA-Z0-9]{36}', '[GITHUB OAUTH REDACTED]'),
            (r'\b[A-Za-z0-9+/]{40}\b', '[POTENTIAL SECRET REDACTED]'),
            (r'(?:password|passwd|pwd)\s*[:=]\s*[^\s]+', '[PASSWORD REDACTED]'),
        ]
        
        validated = output
        for pattern, replacement in sensitive_patterns:
            validated = re.sub(pattern, replacement, validated, flags=re.IGNORECASE)
        
        return validated
    
    def _prepare_command(self, code: str, config: Dict[str, Any]) -> str:
        """Prepare command for Docker execution"""
        # Escape single quotes in code
        code_escaped = code.replace("'", "'\"'\"'")
        
        if config.get("needs_file"):
            # Some languages need code in a file
            file_path = f"/tmp/main{config['file_extension']}"
            
            # Special case for Java (needs class name)
            if config["file_extension"] == ".java":
                file_path = "/tmp/Main.java"
            
            command = f"echo '{code_escaped}' > {file_path} && {config['command_template']}"
        else:
            # Can execute inline
            command = config['command_template'].format(code=code_escaped)
        
        return command
    
    def _ensure_image(self, image: str):
        """Pull Docker image if not present"""
        try:
            self.client.images.get(image)
        except docker.errors.ImageNotFound:
            print(f"📥 Pulling Docker image: {image} (this may take a minute)...")
            self.client.images.pull(image)
            print(f"✓ Image {image} pulled successfully")
    
    def list_supported_languages(self) -> List[str]:
        """Get list of supported programming languages"""
        return list(self.LANGUAGE_CONFIGS.keys())
    
    def get_language_info(self, language: str) -> Dict[str, Any]:
        """Get configuration info for a language"""
        return self.LANGUAGE_CONFIGS.get(language, {})


# Test the executor
if __name__ == "__main__":
    print("\n" + "="*60)
    print("🐳 Testing Docker Code Executor")
    print("="*60 + "\n")
    
    try:
        executor = DockerCodeExecutor()
        
        # Test 1: Python
        print("1️⃣ Testing Python...")
        result = executor.execute("""
import math
print(f"Pi: {math.pi}")
print(f"Square root of 16: {math.sqrt(16)}")
""", language="python")
        print(f"   Success: {result.success}")
        print(f"   Output: {result.output}")
        print(f"   Time: {result.execution_time}s")
        
        # Test 2: JavaScript
        print("\n2️⃣ Testing JavaScript...")
        result = executor.execute("""
const numbers = [1, 2, 3, 4, 5];
const sum = numbers.reduce((a, b) => a + b, 0);
console.log(`Sum: ${sum}`);
""", language="javascript")
        print(f"   Success: {result.success}")
        print(f"   Output: {result.output}")
        print(f"   Time: {result.execution_time}s")
        
        # Test 3: Go
        print("\n3️⃣ Testing Go...")
        result = executor.execute("""
package main
import "fmt"

func main() {
    fmt.Println("Hello from Go!")
    fmt.Printf("2 + 2 = %d\\n", 2+2)
}
""", language="go")
        print(f"   Success: {result.success}")
        print(f"   Output: {result.output}")
        print(f"   Time: {result.execution_time}s")
        
        # Test 4: Security check (should fail)
        print("\n4️⃣ Testing security (should fail)...")
        result = executor.execute("eval('print(1)')", language="python")
        print(f"   Success: {result.success}")
        print(f"   Error: {result.error}")
        
        print("\n✅ All tests complete!")
        print(f"\nSupported languages: {', '.join(executor.list_supported_languages())}")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nMake sure Docker Desktop is installed and running:")
        print("https://www.docker.com/products/docker-desktop")
