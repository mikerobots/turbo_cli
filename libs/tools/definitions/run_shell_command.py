"""
Shell command execution tool.
"""

import os
import subprocess
import asyncio
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class RunShellCommandTool(Tool):
    """Tool for executing shell commands."""
    
    def get_name(self) -> str:
        return "run_shell_command"
    
    def get_description(self) -> str:
        return "Execute a shell command and return its output"
    
    def get_tags(self) -> List[str]:
        """This tool has base, system, and developer tags."""
        return ['base', 'system', 'developer']
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="command",
                type="string",
                description="The shell command to execute",
                required=True
            ),
            Parameter(
                name="cwd",
                type="string",
                description="Working directory for the command (absolute path)",
                default=None
            ),
            Parameter(
                name="timeout",
                type="integer",
                description="Command timeout in seconds",
                default=30,
                minimum=1,
                maximum=300
            ),
            Parameter(
                name="shell",
                type="boolean",
                description="Whether to run command through the shell",
                default=True
            ),
            Parameter(
                name="capture_output",
                type="boolean",
                description="Whether to capture command output",
                default=True
            )
        ]
    
    def get_example_usage(self) -> Optional[Dict[str, Any]]:
        return {
            "request": {
                "command": "ls -la",
                "cwd": "/home/user/project"
            },
            "response": {
                "stdout": "total 24\ndrwxr-xr-x 3 user user 4096...",
                "stderr": "",
                "return_code": 0,
                "success": True
            }
        }
    
    async def execute(self, **kwargs) -> Any:
        """Execute the shell command."""
        command = kwargs.get('command', '')
        cwd = kwargs.get('cwd', None)
        timeout = kwargs.get('timeout', 30)
        shell = kwargs.get('shell', True)
        capture_output = kwargs.get('capture_output', True)
        
        try:
            # Validate working directory if provided
            if cwd and not os.path.isdir(cwd):
                return {
                    "error": f"Working directory does not exist: {cwd}",
                    "command": command
                }
            
            # Run the command
            if capture_output:
                result = await asyncio.create_subprocess_shell(
                    command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=cwd
                ) if shell else await asyncio.create_subprocess_exec(
                    *command.split(),
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=cwd
                )
                
                try:
                    stdout, stderr = await asyncio.wait_for(
                        result.communicate(),
                        timeout=timeout
                    )
                    
                    return {
                        "stdout": stdout.decode('utf-8', errors='replace'),
                        "stderr": stderr.decode('utf-8', errors='replace'),
                        "return_code": result.returncode,
                        "success": result.returncode == 0,
                        "command": command
                    }
                except asyncio.TimeoutError:
                    result.kill()
                    await result.wait()
                    return {
                        "error": f"Command timed out after {timeout} seconds",
                        "command": command,
                        "timeout": timeout
                    }
            else:
                # Run without capturing output
                result = await asyncio.create_subprocess_shell(
                    command,
                    cwd=cwd
                ) if shell else await asyncio.create_subprocess_exec(
                    *command.split(),
                    cwd=cwd
                )
                
                try:
                    return_code = await asyncio.wait_for(
                        result.wait(),
                        timeout=timeout
                    )
                    
                    return {
                        "return_code": return_code,
                        "success": return_code == 0,
                        "command": command,
                        "output_captured": False
                    }
                except asyncio.TimeoutError:
                    result.kill()
                    await result.wait()
                    return {
                        "error": f"Command timed out after {timeout} seconds",
                        "command": command,
                        "timeout": timeout
                    }
                    
        except Exception as e:
            return {
                "error": f"Execution error: {str(e)}",
                "command": command
            }


# Export the tool instance
tool = RunShellCommandTool()