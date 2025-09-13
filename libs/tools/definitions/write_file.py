"""
Write file tool for writing content to files.
"""

import os
from pathlib import Path
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class WriteFileTool(Tool):
    """Tool for writing content to files in the filesystem."""
    
    def get_name(self) -> str:
        return "write_file"
    
    def get_description(self) -> str:
        return "Write content to a specified file in the local filesystem"
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="file_path",
                type="string",
                description="The absolute path to the file to write to (must be absolute, not relative)",
                required=True
            ),
            Parameter(
                name="content",
                type="string",
                description="The content to write to the file",
                required=True
            ),
            Parameter(
                name="mode",
                type="string",
                description="Write mode: 'w' to overwrite, 'a' to append",
                default="w",
                enum=["w", "a"]
            ),
            Parameter(
                name="encoding",
                type="string",
                description="File encoding to use",
                default="utf-8"
            ),
            Parameter(
                name="create_dirs",
                type="boolean",
                description="Whether to create parent directories if they don't exist",
                default=True
            )
        ]
    
    def get_example_usage(self) -> Optional[Dict[str, Any]]:
        return {
            "request": {
                "file_path": "/home/user/project/output.txt",
                "content": "Hello, World!\nThis is a test file.",
                "mode": "w"
            },
            "response": {
                "success": True,
                "file_path": "/home/user/project/output.txt",
                "bytes_written": 33,
                "mode": "w"
            }
        }
    
    async def execute(self, **kwargs) -> Any:
        """Execute the file write operation."""
        file_path = kwargs.get('file_path', '')
        content = kwargs.get('content', '')
        mode = kwargs.get('mode', 'w')
        encoding = kwargs.get('encoding', 'utf-8')
        create_dirs = kwargs.get('create_dirs', True)
        
        try:
            # Validate path is absolute
            if not os.path.isabs(file_path):
                return {
                    "error": "File path must be absolute",
                    "file_path": file_path
                }
            
            # Create parent directories if needed
            if create_dirs:
                parent_dir = os.path.dirname(file_path)
                if parent_dir and not os.path.exists(parent_dir):
                    os.makedirs(parent_dir)
            
            # Check if parent directory exists
            parent_dir = os.path.dirname(file_path)
            if parent_dir and not os.path.exists(parent_dir):
                return {
                    "error": "Parent directory does not exist",
                    "file_path": file_path,
                    "parent_dir": parent_dir
                }
            
            # Write the file
            with open(file_path, mode, encoding=encoding) as f:
                bytes_written = f.write(content)
            
            # Get file info
            file_stats = os.stat(file_path)
            
            return {
                "success": True,
                "file_path": file_path,
                "bytes_written": bytes_written,
                "file_size": file_stats.st_size,
                "mode": mode,
                "encoding": encoding
            }
            
        except PermissionError as e:
            return {
                "error": f"Permission denied: {str(e)}",
                "file_path": file_path
            }
        except Exception as e:
            return {
                "error": f"Write error: {str(e)}",
                "file_path": file_path
            }


# Export the tool instance
tool = WriteFileTool()