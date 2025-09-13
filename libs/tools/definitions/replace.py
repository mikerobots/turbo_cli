"""
Replace text in files tool.
"""

import os
from pathlib import Path
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class ReplaceTool(Tool):
    """Tool for replacing text within files."""
    
    def get_name(self) -> str:
        return "replace"
    
    def get_description(self) -> str:
        return "Replaces text within a file. By default, replaces a single occurrence, but can replace multiple occurrences when expected_replacements is specified"
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="file_path",
                type="string",
                description="The absolute path to the file to modify. Must start with '/'",
                required=True
            ),
            Parameter(
                name="old_string",
                type="string",
                description="The exact literal text to replace, including context for uniqueness",
                required=True
            ),
            Parameter(
                name="new_string",
                type="string",
                description="The exact literal text to replace old_string with",
                required=True
            ),
            Parameter(
                name="expected_replacements",
                type="number",
                description="Number of replacements expected. Defaults to 1 if not specified",
                default=1,
                minimum=1
            )
        ]
    
    async def execute(self, **kwargs) -> Any:
        """Execute the text replacement."""
        file_path = kwargs.get('file_path', '')
        old_string = kwargs.get('old_string', '')
        new_string = kwargs.get('new_string', '')
        expected_replacements = int(kwargs.get('expected_replacements', 1))
        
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
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Count occurrences
            occurrence_count = content.count(old_string)
            
            if occurrence_count == 0:
                return {
                    "error": "String not found in file",
                    "file_path": file_path,
                    "old_string": old_string[:100] + "..." if len(old_string) > 100 else old_string
                }
            
            if expected_replacements > occurrence_count:
                return {
                    "error": f"Expected {expected_replacements} replacements but only found {occurrence_count}",
                    "file_path": file_path,
                    "occurrences_found": occurrence_count
                }
            
            # Perform replacement
            if expected_replacements == occurrence_count:
                # Replace all occurrences
                new_content = content.replace(old_string, new_string)
                actual_replacements = occurrence_count
            else:
                # Replace only the specified number of occurrences
                new_content = content
                for i in range(expected_replacements):
                    new_content = new_content.replace(old_string, new_string, 1)
                actual_replacements = expected_replacements
            
            # Write the file back
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            return {
                "success": True,
                "file_path": file_path,
                "replacements_made": actual_replacements,
                "total_occurrences": occurrence_count
            }
            
        except UnicodeDecodeError as e:
            return {
                "error": f"Encoding error: {str(e)}. File may be binary or use different encoding",
                "file_path": file_path
            }
        except PermissionError as e:
            return {
                "error": f"Permission denied: {str(e)}",
                "file_path": file_path
            }
        except Exception as e:
            return {
                "error": f"Replace error: {str(e)}",
                "file_path": file_path
            }


# Export the tool instance
tool = ReplaceTool()