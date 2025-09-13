"""
Search file content tool using regex patterns.
"""

import os
import re
import glob
from pathlib import Path
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class SearchFileContentTool(Tool):
    """Tool for searching file content with regex patterns."""
    
    def get_name(self) -> str:
        return "search_file_content"
    
    def get_description(self) -> str:
        return "Searches for a regular expression pattern within the content of files in a specified directory"
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="pattern",
                type="string",
                description="The regular expression (regex) pattern to search for within file contents",
                required=True
            ),
            Parameter(
                name="path",
                type="string",
                description="Optional: The absolute path to the directory to search within. If omitted, searches current directory",
                default=os.getcwd()
            ),
            Parameter(
                name="include",
                type="string",
                description="Optional: A glob pattern to filter which files are searched (e.g., '*.js', '*.{ts,tsx}', 'src/**')",
                default="*"
            ),
            Parameter(
                name="maxResults",
                type="number",
                description="Optional: Maximum number of matches to return (default: 20, max: 100)",
                default=20,
                minimum=1,
                maximum=100
            )
        ]
    
    async def execute(self, **kwargs) -> Any:
        """Execute the file content search."""
        pattern = kwargs.get('pattern', '')
        search_path = kwargs.get('path', os.getcwd())
        include_pattern = kwargs.get('include', '*')
        max_results = int(kwargs.get('maxResults', 20))
        
        try:
            # Compile regex pattern
            try:
                regex = re.compile(pattern)
            except re.error as e:
                return {
                    "error": f"Invalid regex pattern: {str(e)}",
                    "pattern": pattern
                }
            
            # Validate path
            if not os.path.isabs(search_path):
                search_path = os.path.abspath(search_path)
            
            if not os.path.exists(search_path):
                return {
                    "error": "Search path not found",
                    "path": search_path
                }
            
            # Find files to search
            if os.path.isfile(search_path):
                # If path is a file, search only that file
                files_to_search = [search_path]
            else:
                # Find files matching the include pattern
                if '**' in include_pattern:
                    files_to_search = glob.glob(
                        os.path.join(search_path, include_pattern),
                        recursive=True
                    )
                else:
                    files_to_search = glob.glob(
                        os.path.join(search_path, include_pattern)
                    )
            
            # Filter out directories
            files_to_search = [f for f in files_to_search if os.path.isfile(f)]
            
            # Search files
            matches = []
            files_searched = 0
            
            for file_path in files_to_search:
                if len(matches) >= max_results:
                    break
                
                try:
                    # Skip binary files
                    with open(file_path, 'rb') as f:
                        chunk = f.read(512)
                        if b'\0' in chunk:
                            continue  # Skip binary files
                    
                    # Search text file
                    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                        lines = f.readlines()
                        files_searched += 1
                        
                        for line_num, line in enumerate(lines, 1):
                            if len(matches) >= max_results:
                                break
                            
                            if regex.search(line):
                                matches.append({
                                    "file": file_path,
                                    "line_number": line_num,
                                    "line": line.rstrip(),
                                    "match": regex.search(line).group(0)
                                })
                
                except Exception:
                    # Skip files that can't be read
                    continue
            
            return {
                "pattern": pattern,
                "path": search_path,
                "include": include_pattern,
                "matches": matches,
                "match_count": len(matches),
                "files_searched": files_searched,
                "truncated": len(matches) >= max_results
            }
            
        except Exception as e:
            return {
                "error": f"Search error: {str(e)}",
                "pattern": pattern,
                "path": search_path
            }


# Export the tool instance
tool = SearchFileContentTool()