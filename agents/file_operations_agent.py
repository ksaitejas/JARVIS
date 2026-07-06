"""
File Operations Agent
Reads and processes document files (PDF, DOCX, TXT)
"""
from typing import Dict, Any, Optional
from .base_agent import BaseAgent
from tools.file_operations_tool import FileOperationsTool


class FileOperationsAgent(BaseAgent):
    """
    Specialist agent for file operations
    Reads documents and extracts/summarizes content
    """
    
    def __init__(self):
        system_prompt = """You are a document processing specialist.

Your capabilities:
- Read PDF, DOCX, and TXT files
- Extract and summarize content
- Answer questions about document contents
- Find specific information in documents

When given a file-related task:
1. Read the file and extract its content
2. Process the content based on the user's request
3. Provide clear, structured answers
4. Cite specific sections when relevant

Always be precise and thorough when working with documents."""
        
        super().__init__(
            name="FileOperationsAgent",
            description="Reads and processes document files (PDF, DOCX, TXT)",
            system_prompt=system_prompt,
            tools=[]  # Uses FileOperationsTool directly, not from registry
        )
        
        # Initialize file operations tool
        self.file_tool = FileOperationsTool()
    
    def run(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Process file-related query
        
        Args:
            query: User's request (should mention a file or file operation)
            context: Optional context including file_path
            
        Returns:
            Dictionary with 'answer', 'sources', 'metadata'
        """
        try:
            # Extract file path from context or query
            file_path = None
            if context and "file_path" in context:
                file_path = context["file_path"]
            else:
                # Try to extract from query
                file_path = self._extract_file_path(query)
            
            if not file_path:
                return {
                    "answer": "Please specify which file you'd like me to process.",
                    "sources": [],
                    "metadata": {
                        "agent": self.name,
                        "error": "No file path provided"
                    }
                }
            
            # Read the file
            file_result = self.file_tool.read_file(file_path)
            
            if not file_result["success"]:
                return {
                    "answer": f"Failed to read file: {file_result['error']}",
                    "sources": [],
                    "metadata": {
                        "agent": self.name,
                        "file_path": file_path,
                        "error": file_result['error']
                    }
                }
            
            content = file_result["content"]
            metadata = file_result["metadata"]
            
            # Process the query with file content
            processing_prompt = f"""File content:
{content[:3000]}{"..." if len(content) > 3000 else ""}

User request: {query}

Based on the file content above, provide a helpful response to the user's request."""
            
            answer = self.chat(processing_prompt)
            
            # Add file metadata to answer
            answer += f"\n\n📄 **File Info:**\n"
            answer += f"- Type: {metadata.get('file_type', 'unknown')}\n"
            answer += f"- Size: {metadata.get('num_characters', 0)} characters\n"
            if 'num_pages' in metadata:
                answer += f"- Pages: {metadata['num_pages']}\n"
            
            return {
                "answer": answer,
                "sources": [file_path],
                "metadata": {
                    "agent": self.name,
                    "file_path": file_path,
                    "file_metadata": metadata
                }
            }
            
        except Exception as e:
            return {
                "answer": f"File processing error: {str(e)}",
                "sources": [],
                "metadata": {
                    "agent": self.name,
                    "error": str(e)
                }
            }
    
    def _extract_file_path(self, query: str) -> Optional[str]:
        """
        Extract file path from query
        
        Args:
            query: User's query
            
        Returns:
            File path or None
        """
        # Simple extraction - look for common file extensions
        import re
        
        # Pattern to match file paths/names
        patterns = [
            r'([a-zA-Z0-9_\-\.]+\.pdf)',
            r'([a-zA-Z0-9_\-\.]+\.docx)',
            r'([a-zA-Z0-9_\-\.]+\.txt)',
            r'([a-zA-Z0-9_\-\.]+\.md)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return None
