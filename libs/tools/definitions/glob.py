"""
Glob pattern file finding tool.
"""

import os
import glob as glob_module
from pathlib import Path
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class GlobTool(Tool):
    """Tool for finding files matching glob patterns."""
    
    def get_name(self) -> str:
        return "glob"
    
    def get_description(self) -> str:
        return "Efficiently finds files matching specific glob patterns, returning absolute paths sorted by modification time"
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="pattern",
                type="string",
                description="The glob pattern to match against (e.g., '**/*.py', 'docs/*.md')",
                required=True
            ),
            Parameter(
                name="path",
                type="string",
                description="Optional: The absolute path to the directory to search within. If omitted, searches root directory",
                default=os.getcwd()
            ),
            Parameter(
                name="case_sensitive",
                type="boolean",
                description="Optional: Whether the search should be case-sensitive. Defaults to false",
                default=False
            ),
            Parameter(
                name="respect_git_ignore",
                type="boolean",
                description="Optional: Whether to respect .gitignore patterns. Defaults to true",
                default=True
            )
        ]
    
    async def execute(self, **kwargs) -> Any:
        """Execute the glob file search."""
        pattern = kwargs.get('pattern', '')
        search_path = kwargs.get('path', os.getcwd())
        case_sensitive = kwargs.get('case_sensitive', False)
        respect_git_ignore = kwargs.get('respect_git_ignore', True)
        
        try:
            # Validate path
            if not os.path.isabs(search_path):
                search_path = os.path.abspath(search_path)
            
            if not os.path.exists(search_path):
                return {
                    "error": "Search path not found",
                    "path": search_path
                }
            
            # Build the full pattern
            full_pattern = os.path.join(search_path, pattern)
            
            # Find matching files
            if '**' in pattern:
                matches = glob_module.glob(full_pattern, recursive=True)
            else:
                matches = glob_module.glob(full_pattern)
            
            # Filter based on case sensitivity if needed
            if not case_sensitive and matches:
                # For case-insensitive, we need to do additional filtering
                # This is a simplified approach
                pattern_lower = pattern.lower()
                filtered_matches = []
                for match in matches:
                    rel_path = os.path.relpath(match, search_path)
                    if glob_module.fnmatch.fnmatch(rel_path.lower(), pattern_lower):
                        filtered_matches.append(match)
                matches = filtered_matches
            
            # Load gitignore patterns if needed
            ignored_files = set()
            if respect_git_ignore:
                gitignore_path = os.path.join(search_path, '.gitignore')
                if os.path.exists(gitignore_path):
                    ignore_patterns = []
                    with open(gitignore_path, 'r') as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith('#'):
                                ignore_patterns.append(line)
                    
                    # Filter matches based on gitignore
                    for match in matches[:]:
                        rel_path = os.path.relpath(match, search_path)
                        for ignore_pattern in ignore_patterns:
                            if glob_module.fnmatch.fnmatch(rel_path, ignore_pattern):
                                ignored_files.add(match)
                                matches.remove(match)
                                break
            
            # Get file info and sort by modification time
            file_info = []
            for file_path in matches:
                if os.path.isfile(file_path):
                    stat = os.stat(file_path)
                    file_info.append({
                        "path": file_path,
                        "size": stat.st_size,
                        "modified": stat.st_mtime
                    })
            
            # Sort by modification time (newest first)
            file_info.sort(key=lambda x: x['modified'], reverse=True)
            
            # Extract just the paths
            sorted_paths = [f['path'] for f in file_info]
            
            return {
                "pattern": pattern,
                "path": search_path,
                "matches": sorted_paths,
                "match_count": len(sorted_paths),
                "ignored_count": len(ignored_files),
                "case_sensitive": case_sensitive
            }
            
        except Exception as e:
            return {
                "error": f"Glob search error: {str(e)}",
                "pattern": pattern,
                "path": search_path
            }


# Export the tool instance
tool = GlobTool()