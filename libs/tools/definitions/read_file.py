"""
Read file tool for reading file contents.
"""

import os
from pathlib import Path
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class ReadFileTool(Tool):
    """Tool for reading file contents from the filesystem."""
    
    def get_name(self) -> str:
        return "read_file"
    
    def get_description(self) -> str:
        return "Read and return the content of a specified file"
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="file_path",
                type="string",
                description="The absolute path to the file to read (must be absolute, not relative)",
                required=True
            ),
            Parameter(
                name="offset",
                type="integer",
                description="Optional: The 0-based line number to start reading from",
                default=0,
                minimum=0
            ),
            Parameter(
                name="limit",
                type="integer", 
                description="Optional: Maximum number of lines to read. If omitted, reads entire file",
                default=None,
                minimum=1
            ),
            Parameter(
                name="encoding",
                type="string",
                description="File encoding to use",
                default="utf-8"
            )
        ]
    
    def get_example_usage(self) -> Optional[Dict[str, Any]]:
        return {
            "request": {
                "file_path": "/home/user/project/README.md",
                "limit": 50
            },
            "response": {
                "content": "# Project Title\n\nProject description...",
                "lines_read": 50,
                "total_lines": 150,
                "truncated": True
            }
        }
    
    async def execute(self, **kwargs) -> Any:
        """Execute the file read operation."""
        file_path = kwargs.get('file_path', '')
        offset = kwargs.get('offset', 0)
        limit = kwargs.get('limit', None)
        encoding = kwargs.get('encoding', 'utf-8')
        
        try:
            # Validate path is absolute
            if not os.path.isabs(file_path):
                return {
                    "error": "File path must be absolute",
                    "file_path": file_path
                }
            
            # Check if file exists
            if not os.path.exists(file_path):
                return {
                    "error": "File not found",
                    "file_path": file_path
                }
            
            # Check if it's a file
            if not os.path.isfile(file_path):
                return {
                    "error": "Path is not a file",
                    "file_path": file_path
                }
            
            # Read the file
            with open(file_path, 'r', encoding=encoding) as f:
                lines = f.readlines()
            
            total_lines = len(lines)
            
            # Apply offset and limit
            if limit is None:
                selected_lines = lines[offset:]
            else:
                selected_lines = lines[offset:offset + limit]
            
            content = ''.join(selected_lines)
            lines_read = len(selected_lines)
            
            response = {
                "content": content,
                "lines_read": lines_read,
                "total_lines": total_lines,
                "file_path": file_path,
                "offset": offset
            }
            
            # Indicate if truncated
            if limit and (offset + limit < total_lines):
                response["truncated"] = True
                response["next_offset"] = offset + limit
            else:
                response["truncated"] = False
            
            return response
            
        except UnicodeDecodeError as e:
            return {
                "error": f"Encoding error: {str(e)}. Try a different encoding.",
                "file_path": file_path,
                "encoding": encoding
            }
        except Exception as e:
            return {
                "error": f"Read error: {str(e)}",
                "file_path": file_path
            }


# Export the tool instance
tool = ReadFileTool()