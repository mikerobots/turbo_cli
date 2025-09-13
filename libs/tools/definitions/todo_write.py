"""
Todo write tool for managing task lists.
"""

import os
import json
from pathlib import Path
from datetime import datetime
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class TodoWriteTool(Tool):
    """Tool for creating and managing structured task lists."""
    
    def get_name(self) -> str:
        return "todo_write"
    
    def get_description(self) -> str:
        return "Create and manage a structured task list for your current coding session"
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="todos",
                type="array",
                description="The updated todo list",
                required=True,
                items={
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "content": {
                            "type": "string",
                            "minLength": 1
                        },
                        "status": {
                            "type": "string",
                            "enum": ["pending", "in_progress", "completed"]
                        },
                        "id": {
                            "type": "string"
                        }
                    },
                    "required": ["content", "status", "id"]
                }
            )
        ]
    
    async def execute(self, **kwargs) -> Any:
        """Execute todo list management."""
        todos = kwargs.get('todos', [])
        
        try:
            # Validate todos structure
            if not isinstance(todos, list):
                return {
                    "error": "Todos must be a list",
                    "todos": todos
                }
            
            # Validate each todo item
            for i, todo in enumerate(todos):
                if not isinstance(todo, dict):
                    return {
                        "error": f"Todo item {i} must be a dictionary",
                        "todo": todo
                    }
                
                # Check required fields
                if 'content' not in todo or not todo['content']:
                    return {
                        "error": f"Todo item {i} missing or empty 'content' field",
                        "todo": todo
                    }
                
                if 'status' not in todo:
                    return {
                        "error": f"Todo item {i} missing 'status' field",
                        "todo": todo
                    }
                
                if todo['status'] not in ['pending', 'in_progress', 'completed']:
                    return {
                        "error": f"Todo item {i} has invalid status: {todo['status']}",
                        "todo": todo
                    }
                
                # Generate ID if not present
                if 'id' not in todo or not todo['id']:
                    todo['id'] = f"todo_{i}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            # Save todos to a file in the current project
            todo_file = Path(os.getcwd()) / '.todos.json'
            
            # Create backup if file exists
            if todo_file.exists():
                backup_file = Path(os.getcwd()) / '.todos.backup.json'
                with open(todo_file, 'r') as f:
                    backup_data = json.load(f)
                with open(backup_file, 'w') as f:
                    json.dump(backup_data, f, indent=2)
            
            # Save new todos
            todo_data = {
                "todos": todos,
                "updated_at": datetime.now().isoformat(),
                "total": len(todos),
                "pending": len([t for t in todos if t['status'] == 'pending']),
                "in_progress": len([t for t in todos if t['status'] == 'in_progress']),
                "completed": len([t for t in todos if t['status'] == 'completed'])
            }
            
            with open(todo_file, 'w') as f:
                json.dump(todo_data, f, indent=2)
            
            # Generate summary
            summary = self._generate_summary(todos)
            
            return {
                "success": True,
                "message": "Todo list updated successfully",
                "file": str(todo_file),
                "summary": summary,
                "stats": {
                    "total": todo_data["total"],
                    "pending": todo_data["pending"],
                    "in_progress": todo_data["in_progress"],
                    "completed": todo_data["completed"]
                }
            }
            
        except Exception as e:
            return {
                "error": f"Error managing todos: {str(e)}",
                "todos": todos
            }
    
    def _generate_summary(self, todos: List[Dict]) -> str:
        """Generate a text summary of the todo list."""
        if not todos:
            return "Todo list is empty"
        
        lines = ["Current Todo List:"]
        for i, todo in enumerate(todos, 1):
            status_emoji = {
                'pending': '⏳',
                'in_progress': '🔄',
                'completed': '✅'
            }.get(todo['status'], '❓')
            
            lines.append(f"{i}. {status_emoji} {todo['content']} [{todo['status']}]")
        
        return "\n".join(lines)


# Export the tool instance
tool = TodoWriteTool()