"""
List directory contents tool.
"""

import os
import glob as glob_module
from pathlib import Path
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class ListDirectoryTool(Tool):
    """Tool for listing directory contents."""
    
    def get_name(self) -> str:
        return "list_directory"
    
    def get_description(self) -> str:
        return "Lists the names of files and subdirectories directly within a specified directory path"
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="path",
                type="string",
                description="The absolute path to the directory to list (must be absolute, not relative)",
                required=True
            ),
            Parameter(
                name="ignore",
                type="array",
                description="List of glob patterns to ignore",
                items={"type": "string"},
                default=[]
            ),
            Parameter(
                name="file_filtering_options",
                type="object",
                description="Optional: Whether to respect ignore patterns from .gitignore or .geminiignore",
                properties={
                    "respect_gemini_ignore": {
                        "description": "Whether to respect .geminiignore patterns. Defaults to true.",
                        "type": "boolean"
                    },
                    "respect_git_ignore": {
                        "description": "Whether to respect .gitignore patterns. Defaults to true.",
                        "type": "boolean"
                    }
                },
                default={}
            )
        ]
    
    async def execute(self, **kwargs) -> Any:
        """Execute the directory listing."""
        dir_path = kwargs.get('path', '')
        ignore_patterns = kwargs.get('ignore', [])
        file_filtering = kwargs.get('file_filtering_options', {})
        
        try:
            # Validate path is absolute
            if not os.path.isabs(dir_path):
                return {
                    "error": "Path must be absolute",
                    "path": dir_path
                }
            
            # Check if directory exists
            if not os.path.exists(dir_path):
                return {
                    "error": "Directory not found",
                    "path": dir_path
                }
            
            # Check if it's a directory
            if not os.path.isdir(dir_path):
                return {
                    "error": "Path is not a directory",
                    "path": dir_path
                }
            
            # Get all entries
            entries = os.listdir(dir_path)
            
            # Load ignore patterns if requested
            all_ignore_patterns = list(ignore_patterns)
            
            if file_filtering.get('respect_git_ignore', True):
                gitignore_path = os.path.join(dir_path, '.gitignore')
                if os.path.exists(gitignore_path):
                    with open(gitignore_path, 'r') as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith('#'):
                                all_ignore_patterns.append(line)
            
            if file_filtering.get('respect_gemini_ignore', True):
                geminiignore_path = os.path.join(dir_path, '.geminiignore')
                if os.path.exists(geminiignore_path):
                    with open(geminiignore_path, 'r') as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith('#'):
                                all_ignore_patterns.append(line)
            
            # Filter entries
            filtered_entries = []
            for entry in entries:
                should_ignore = False
                for pattern in all_ignore_patterns:
                    if glob_module.fnmatch.fnmatch(entry, pattern):
                        should_ignore = True
                        break
                if not should_ignore:
                    filtered_entries.append(entry)
            
            # Separate files and directories
            files = []
            directories = []
            for entry in filtered_entries:
                full_path = os.path.join(dir_path, entry)
                if os.path.isdir(full_path):
                    directories.append(entry)
                else:
                    files.append(entry)
            
            return {
                "path": dir_path,
                "files": sorted(files),
                "directories": sorted(directories),
                "total_files": len(files),
                "total_directories": len(directories),
                "ignored_count": len(entries) - len(filtered_entries)
            }
            
        except PermissionError as e:
            return {
                "error": f"Permission denied: {str(e)}",
                "path": dir_path
            }
        except Exception as e:
            return {
                "error": f"Error listing directory: {str(e)}",
                "path": dir_path
            }


# Export the tool instance
tool = ListDirectoryTool()