"""
Save memory tool for storing facts and information.
"""

import os
from pathlib import Path
from datetime import datetime
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class SaveMemoryTool(Tool):
    """Tool for saving facts and information to long-term memory."""
    
    def get_name(self) -> str:
        return "save_memory"
    
    def get_description(self) -> str:
        return "Saves a specific piece of information or fact to your long-term memory"
    
    def get_tags(self) -> List[str]:
        """This tool has base and memory tags."""
        return ['base', 'memory']
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="fact",
                type="string",
                description="The specific fact or piece of information to remember. Should be a clear, self-contained statement",
                required=True
            ),
            Parameter(
                name="scope",
                type="string",
                description="Where to save the memory: 'global' saves to user-level ~/.qwen/QWEN.md, 'project' saves to current project's QWEN.md",
                enum=["global", "project"],
                default=None
            )
        ]
    
    async def execute(self, **kwargs) -> Any:
        """Execute saving a memory."""
        fact = kwargs.get('fact', '')
        scope = kwargs.get('scope', None)
        
        try:
            # Validate fact
            if not fact or len(fact.strip()) == 0:
                return {
                    "error": "Fact cannot be empty",
                    "fact": fact
                }
            
            # Determine file path based on scope
            if scope == 'global':
                # Save to user home directory
                memory_dir = Path.home() / '.qwen'
                memory_file = memory_dir / 'QWEN.md'
            elif scope == 'project':
                # Save to current project directory
                memory_dir = Path(os.getcwd())
                memory_file = memory_dir / 'QWEN.md'
            else:
                # If scope not specified, return options for user to choose
                return {
                    "error": "Scope not specified",
                    "message": "Please specify where to save the memory",
                    "options": {
                        "global": "Save to user-level ~/.qwen/QWEN.md (shared across all projects)",
                        "project": f"Save to {os.getcwd()}/QWEN.md (project-specific)"
                    },
                    "fact": fact
                }
            
            # Create directory if it doesn't exist
            if scope == 'global':
                memory_dir.mkdir(parents=True, exist_ok=True)
            
            # Check if file exists and create header if new
            if not memory_file.exists():
                header = "# Memory Storage\n\n"
                header += "This file contains saved facts and information.\n\n"
                header += "## Facts\n\n"
                with open(memory_file, 'w') as f:
                    f.write(header)
            
            # Read existing content to check for duplicates
            with open(memory_file, 'r') as f:
                existing_content = f.read()
            
            # Check if fact already exists (simple check)
            if fact.strip() in existing_content:
                return {
                    "message": "Fact already saved",
                    "fact": fact,
                    "scope": scope,
                    "file": str(memory_file)
                }
            
            # Append the new fact with timestamp
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            with open(memory_file, 'a') as f:
                f.write(f"\n- [{timestamp}] {fact.strip()}\n")
            
            return {
                "success": True,
                "message": f"Fact saved to {scope} memory",
                "fact": fact,
                "scope": scope,
                "file": str(memory_file),
                "timestamp": timestamp
            }
            
        except PermissionError as e:
            return {
                "error": f"Permission denied: {str(e)}",
                "fact": fact,
                "scope": scope
            }
        except Exception as e:
            return {
                "error": f"Error saving memory: {str(e)}",
                "fact": fact,
                "scope": scope
            }


# Export the tool instance
tool = SaveMemoryTool()