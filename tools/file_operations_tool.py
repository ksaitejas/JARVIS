"""
File Operations Tool
Read and extract text from various file formats (PDF, DOCX, TXT)
"""
import os
from typing import Dict, Any, Optional
import PyPDF2
from docx import Document


class FileOperationsTool:
    """
    Handle file reading operations for different formats
    Supports: PDF, DOCX, TXT
    """
    
    def __init__(self, base_directory: str = "./uploads"):
        """
        Initialize file operations tool
        
        Args:
            base_directory: Directory where files are stored
        """
        self.base_directory = base_directory
        
        # Create uploads directory if it doesn't exist
        os.makedirs(base_directory, exist_ok=True)
    
    def read_file(self, file_path: str) -> Dict[str, Any]:
        """
        Read file and extract text content
        
        Args:
            file_path: Path to file (relative to base_directory or absolute)
            
        Returns:
            Dictionary with 'content', 'metadata', 'success'
        """
        # Make absolute path
        if not os.path.isabs(file_path):
            file_path = os.path.join(self.base_directory, file_path)
        
        # Check file exists
        if not os.path.exists(file_path):
            return {
                "success": False,
                "content": "",
                "error": f"File not found: {file_path}",
                "metadata": {}
            }
        
        # Get file extension
        _, ext = os.path.splitext(file_path)
        ext = ext.lower()
        
        try:
            # Route to appropriate handler
            if ext == '.pdf':
                return self._read_pdf(file_path)
            elif ext == '.docx':
                return self._read_docx(file_path)
            elif ext in ['.txt', '.md', '.log']:
                return self._read_text(file_path)
            else:
                return {
                    "success": False,
                    "content": "",
                    "error": f"Unsupported file format: {ext}",
                    "metadata": {"file_path": file_path}
                }
        
        except Exception as e:
            return {
                "success": False,
                "content": "",
                "error": f"Error reading file: {str(e)}",
                "metadata": {"file_path": file_path}
            }
    
    def _read_pdf(self, file_path: str) -> Dict[str, Any]:
        """Read PDF file"""
        content = []
        
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            num_pages = len(pdf_reader.pages)
            
            for page_num in range(num_pages):
                page = pdf_reader.pages[page_num]
                content.append(page.extract_text())
        
        full_content = "\n\n".join(content)
        
        return {
            "success": True,
            "content": full_content,
            "error": None,
            "metadata": {
                "file_path": file_path,
                "file_type": "pdf",
                "num_pages": num_pages,
                "num_characters": len(full_content)
            }
        }
    
    def _read_docx(self, file_path: str) -> Dict[str, Any]:
        """Read DOCX file"""
        doc = Document(file_path)
        
        # Extract paragraphs
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        content = "\n\n".join(paragraphs)
        
        return {
            "success": True,
            "content": content,
            "error": None,
            "metadata": {
                "file_path": file_path,
                "file_type": "docx",
                "num_paragraphs": len(paragraphs),
                "num_characters": len(content)
            }
        }
    
    def _read_text(self, file_path: str) -> Dict[str, Any]:
        """Read plain text file"""
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        return {
            "success": True,
            "content": content,
            "error": None,
            "metadata": {
                "file_path": file_path,
                "file_type": "text",
                "num_lines": content.count('\n') + 1,
                "num_characters": len(content)
            }
        }
    
    def list_files(self, directory: Optional[str] = None) -> Dict[str, Any]:
        """
        List files in directory
        
        Args:
            directory: Directory to list (relative to base_directory)
            
        Returns:
            Dictionary with file list
        """
        target_dir = self.base_directory
        if directory:
            target_dir = os.path.join(self.base_directory, directory)
        
        if not os.path.exists(target_dir):
            return {
                "success": False,
                "files": [],
                "error": f"Directory not found: {target_dir}"
            }
        
        try:
            files = []
            for filename in os.listdir(target_dir):
                file_path = os.path.join(target_dir, filename)
                if os.path.isfile(file_path):
                    _, ext = os.path.splitext(filename)
                    files.append({
                        "name": filename,
                        "extension": ext,
                        "size": os.path.getsize(file_path)
                    })
            
            return {
                "success": True,
                "files": files,
                "error": None,
                "metadata": {
                    "directory": target_dir,
                    "num_files": len(files)
                }
            }
        
        except Exception as e:
            return {
                "success": False,
                "files": [],
                "error": str(e)
            }


# Test the tool
if __name__ == "__main__":
    print("\n" + "="*60)
    print("Testing FileOperationsTool")
    print("="*60 + "\n")
    
    tool = FileOperationsTool()
    
    # Create a test text file
    test_file = os.path.join(tool.base_directory, "test.txt")
    with open(test_file, 'w') as f:
        f.write("This is a test file.\nIt has multiple lines.\nTesting file operations.")
    
    # Test reading
    print("1️⃣ Testing text file read...")
    result = tool.read_file("test.txt")
    print(f"Success: {result['success']}")
    print(f"Content: {result['content'][:50]}...")
    print(f"Metadata: {result['metadata']}")
    
    # Test listing
    print("\n2️⃣ Testing file listing...")
    result = tool.list_files()
    print(f"Success: {result['success']}")
    print(f"Files found: {len(result['files'])}")
    for file in result['files']:
        print(f"  • {file['name']} ({file['size']} bytes)")
    
    # Cleanup
    os.remove(test_file)
    
    print("\n✅ Tests complete!")
