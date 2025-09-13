"""
Read many files tool for reading multiple files at once.
"""

import os
import glob
from pathlib import Path
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class ReadManyFilesTool(Tool):
    """Tool for reading content from multiple files."""
    
    def get_name(self) -> str:
        return "read_many_files"
    
    def get_description(self) -> str:
        return "Reads content from multiple files specified by paths or glob patterns within a configured target directory"
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="paths",
                type="array",
                description="An array of glob patterns or paths relative to the tool's target directory",
                required=True,
                items={"type": "string", "minLength": 1},
                min_items=1
            ),
            Parameter(
                name="include",
                type="array",
                description="Optional: Additional glob patterns to include",
                items={"type": "string", "minLength": 1},
                default=[]
            ),
            Parameter(
                name="exclude",
                type="array",
                description="Optional: Glob patterns for files/directories to exclude",
                items={"type": "string", "minLength": 1},
                default=[]
            ),
            Parameter(
                name="recursive",
                type="boolean",
                description="Optional: Whether to search recursively. Defaults to true",
                default=True
            ),
            Parameter(
                name="useDefaultExcludes",
                type="boolean",
                description="Optional: Whether to apply default exclusion patterns. Defaults to true",
                default=True
            ),
            Parameter(
                name="file_filtering_options",
                type="object",
                description="Whether to respect ignore patterns from .gitignore or .geminiignore",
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
        """Execute reading multiple files."""
        paths = kwargs.get('paths', [])
        include = kwargs.get('include', [])
        exclude = kwargs.get('exclude', [])
        recursive = kwargs.get('recursive', True)
        use_default_excludes = kwargs.get('useDefaultExcludes', True)
        file_filtering = kwargs.get('file_filtering_options', {})
        
        # Default target directory is current working directory
        target_dir = os.getcwd()
        
        try:
            # Default exclusion patterns
            default_excludes = []
            if use_default_excludes:
                default_excludes = [
                    'node_modules/**',
                    '.git/**',
                    '*.pyc',
                    '__pycache__/**',
                    '.venv/**',
                    'venv/**',
                    '*.log',
                    '*.tmp',
                    '.DS_Store',
                    'Thumbs.db'
                ]
            
            # Combine all patterns
            all_patterns = paths + include
            all_excludes = exclude + default_excludes
            
            # Load gitignore/geminiignore patterns
            if file_filtering.get('respect_git_ignore', True):
                gitignore_path = os.path.join(target_dir, '.gitignore')
                if os.path.exists(gitignore_path):
                    with open(gitignore_path, 'r') as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith('#'):
                                all_excludes.append(line)
            
            if file_filtering.get('respect_gemini_ignore', True):
                geminiignore_path = os.path.join(target_dir, '.geminiignore')
                if os.path.exists(geminiignore_path):
                    with open(geminiignore_path, 'r') as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith('#'):
                                all_excludes.append(line)
            
            # Find all matching files
            all_files = set()
            for pattern in all_patterns:
                full_pattern = os.path.join(target_dir, pattern)
                if recursive and '**' in pattern:
                    matches = glob.glob(full_pattern, recursive=True)
                else:
                    matches = glob.glob(full_pattern)
                
                for match in matches:
                    if os.path.isfile(match):
                        # Check exclusions
                        rel_path = os.path.relpath(match, target_dir)
                        excluded = False
                        for exclude_pattern in all_excludes:
                            if glob.fnmatch.fnmatch(rel_path, exclude_pattern):
                                excluded = True
                                break
                        if not excluded:
                            all_files.add(match)
            
            # Read all files
            file_contents = []
            total_size = 0
            errors = []
            
            for file_path in sorted(all_files):
                try:
                    # Check if it's likely a binary file
                    with open(file_path, 'rb') as f:
                        chunk = f.read(512)
                        if b'\0' in chunk:
                            # Skip binary files
                            continue
                    
                    # Read text file
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        rel_path = os.path.relpath(file_path, target_dir)
                        
                        file_contents.append({
                            "path": rel_path,
                            "content": content,
                            "size": len(content)
                        })
                        total_size += len(content)
                        
                except Exception as e:
                    errors.append({
                        "path": os.path.relpath(file_path, target_dir),
                        "error": str(e)
                    })
            
            # Combine contents with separators
            combined_content = ""
            for file_info in file_contents:
                combined_content += f"\n--- {file_info['path']} ---\n"
                combined_content += file_info['content']
                combined_content += "\n"
            
            return {
                "target_directory": target_dir,
                "patterns": all_patterns,
                "files_read": len(file_contents),
                "total_size": total_size,
                "errors": errors,
                "error_count": len(errors),
                "combined_content": combined_content,
                "file_list": [f['path'] for f in file_contents]
            }
            
        except Exception as e:
            return {
                "error": f"Error reading files: {str(e)}",
                "target_directory": target_dir,
                "patterns": paths
            }


# Export the tool instance
tool = ReadManyFilesTool()