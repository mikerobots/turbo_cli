"""
Example debug tool with custom tags.
This demonstrates how to use custom tags beyond the default 'base' tag.
"""

from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class DebugInspectTool(Tool):
    """Debug tool for inspecting variables and state - example of custom tags."""
    
    def get_name(self) -> str:
        return "debug_inspect"
    
    def get_description(self) -> str:
        return "Debug tool for inspecting application state and variables"
    
    def get_tags(self) -> List[str]:
        """
        Override to add custom tags.
        This tool has 'base', 'debug', and 'developer' tags.
        """
        return ['base', 'debug', 'developer']
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="target",
                type="string",
                description="What to inspect (e.g., 'config', 'memory', 'environment')",
                required=True
            ),
            Parameter(
                name="verbose",
                type="boolean",
                description="Whether to include detailed information",
                default=False
            )
        ]
    
    async def execute(self, **kwargs) -> Any:
        """Execute the debug inspection."""
        target = kwargs.get('target', '')
        verbose = kwargs.get('verbose', False)
        
        # This is just an example - in a real implementation,
        # this would inspect actual application state
        if target == 'config':
            result = {
                "type": "config_inspection",
                "message": "Configuration state inspection",
                "details": {
                    "loaded": True,
                    "path": "/home/mike/cli/config.json"
                }
            }
        elif target == 'memory':
            import sys
            result = {
                "type": "memory_inspection",
                "message": "Memory usage inspection",
                "details": {
                    "python_version": sys.version,
                    "recursion_limit": sys.getrecursionlimit()
                }
            }
        elif target == 'environment':
            import os
            result = {
                "type": "environment_inspection",
                "message": "Environment inspection",
                "details": {
                    "cwd": os.getcwd(),
                    "python_path": sys.path[:3] if verbose else ["...truncated..."]
                }
            }
        else:
            result = {
                "error": f"Unknown inspection target: {target}",
                "available_targets": ["config", "memory", "environment"]
            }
        
        if verbose:
            result["verbose_mode"] = True
            result["tags"] = self.tags
        
        return result


# Export the tool instance
tool = DebugInspectTool()