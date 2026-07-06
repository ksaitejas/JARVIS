"""
Initialize and Register All Tools
Run this once at application startup to populate the tool registry
"""
from services.tool_registry import get_tool_registry
from tools.web_search import WebSearchTool
from tools.docker_code_executor import DockerCodeExecutor
from tools.file_operations_tool import FileOperationsTool


def initialize_all_tools():
    """
    Register all available tools in the tool registry
    This should be called once at application startup
    """
    registry = get_tool_registry()
    
    print("\n" + "="*60)
    print("🔧 Initializing Tool Registry")
    print("="*60 + "\n")
    
    # Initialize tool instances
    web_search = WebSearchTool()
    try:
        code_executor = DockerCodeExecutor()
        docker_available = True
    except Exception as e:
        print(f"⚠️  Docker not available: {e}")
        print("   Code execution will be limited. Install Docker Desktop to enable.")
        code_executor = None
        docker_available = False
    
    file_ops = FileOperationsTool()
    
    # Register web search tool
    registry.register_tool(
        name="web_search",
        function=web_search.search,
        description="Search the web for current information, news, weather, etc.",
        category="web",
        parameters={
            "query": {"type": "string", "required": True},
            "max_results": {"type": "integer", "required": False},
            "include_answer": {"type": "boolean", "required": False}
        }
    )
    
    registry.register_tool(
        name="web_search_weather",
        function=web_search.get_weather,
        description="Get current weather information for a city",
        category="web",
        parameters={
            "city": {"type": "string", "required": True}
        }
    )
    
    registry.register_tool(
        name="web_search_news",
        function=web_search.search_news,
        description="Search for latest news on a topic",
        category="web",
        parameters={
            "topic": {"type": "string", "required": True},
            "max_results": {"type": "integer", "required": False}
        }
    )
    
    # Register code execution tool
    if docker_available:
        registry.register_tool(
            name="docker_code_executor",
            function=code_executor.execute,
            description="Execute code in 10+ languages using Docker isolation (Python, JavaScript, Go, Rust, Java, C++, C, Ruby, PHP, Bash)",
            category="code_execution",
            parameters={
                "code": {"type": "string", "required": True},
                "language": {"type": "string", "required": False},
                "timeout": {"type": "integer", "required": False},
                "enable_network": {"type": "boolean", "required": False}
            }
        )
    else:
        print("   ⚠️  Skipping docker_code_executor (Docker not available)")
    
    # Register file operations tools
    registry.register_tool(
        name="file_read",
        function=file_ops.read_file,
        description="Read and extract text from PDF, DOCX, or TXT files",
        category="file_operations",
        parameters={
            "file_path": {"type": "string", "required": True}
        }
    )
    
    registry.register_tool(
        name="file_list",
        function=file_ops.list_files,
        description="List files in a directory",
        category="file_operations",
        parameters={
            "directory": {"type": "string", "required": False}
        }
    )
    
    print("="*60)
    print(f"✅ Tool Registry Ready: {len(registry.list_tool_names())} tools registered")
    print("="*60 + "\n")
    
    return registry


if __name__ == "__main__":
    # Test initialization
    registry = initialize_all_tools()
    
    print("\n📋 Registered Tools:")
    for category in registry.list_categories():
        print(f"\n{category.upper()}:")
        tools = registry.get_tools_by_category(category)
        for tool in tools:
            print(f"  • {tool.name}: {tool.description}")
