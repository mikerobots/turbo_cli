#!/usr/bin/env python3
"""
Tool execution manager for handling tool calls from LLM responses.
"""

import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from libs.response_parser import Response, parse_response
from libs.response_parser.parsers.qwen_parser import MalformedToolCallError
from libs.response_validator import validate_response, ValidationLevel
from libs.tools import ToolsManager
from libs.logging_manager import info, error, warning
from libs.session import TodoStatus

from .cli_config import AppConfig


@dataclass
class ToolExecutionResult:
    """Result from tool execution."""
    success: bool
    tool_name: str
    result: Optional[Any] = None
    error: Optional[str] = None
    parameters: Optional[Dict] = None


class ToolResponseFormatter:
    """Formats tool results for display and conversation."""

    def __init__(self, config: AppConfig):
        """Initialize with configuration."""
        self.config = config

    def format_for_display(self, result: Any, tool_name: str) -> str:
        """Format tool result for UI display.

        Args:
            result: Tool execution result
            tool_name: Name of the tool

        Returns:
            Formatted string for display
        """
        if isinstance(result, dict):
            result_display = json.dumps(result, indent=2)
        elif isinstance(result, list):
            result_display = json.dumps(result, indent=2)
        elif isinstance(result, str):
            # Try to parse as JSON
            try:
                parsed = json.loads(result)
                result_display = json.dumps(parsed, indent=2)
            except:
                result_display = result
        else:
            result_display = str(result)

        # Truncate if needed
        if len(result_display) > self.config.display.TRUNCATE_DISPLAY_LENGTH:
            result_display = self._truncate_result(result_display)

        return f"📤 {tool_name} returned:\n{result_display}"

    def format_for_conversation(self, result: Any, success: bool, tool_name: str, error: Optional[str] = None) -> str:
        """Format tool result for adding to conversation.

        Args:
            result: Tool execution result
            success: Whether execution was successful
            tool_name: Name of the tool
            error: Optional error message

        Returns:
            Formatted string for conversation
        """
        if success:
            return f"<tool_response>\n<output>\n{json.dumps(result, indent=2)}\n</output>\n</tool_response>"
        else:
            error_data = {
                "error": error or "Unknown error",
                "tool": tool_name,
                "parameters": result if isinstance(result, dict) else {}
            }
            return f"<tool_response>\n<error>\n{json.dumps(error_data, indent=2)}\n</error>\n</tool_response>"

    def _truncate_result(self, result_display: str) -> str:
        """Truncate long result for display."""
        preview_length = self.config.display.TRUNCATE_PREVIEW_LENGTH
        lines = result_display[:preview_length].split('\n')

        if len(lines) > 1:
            # Try to end at a complete line
            truncated = '\n'.join(lines[:-1])
            return f"{truncated}\n... [truncated, showing first {len(truncated)} of {len(result_display)} chars]"
        else:
            return f"{result_display[:preview_length]}\n... [truncated, showing first {preview_length} of {len(result_display)} chars]"


class ValidationErrorFormatter:
    """Formats validation errors for display."""

    def format_errors(self, errors: List) -> str:
        """Format validation errors for display.

        Args:
            errors: List of validation errors

        Returns:
            Formatted error string
        """
        error_lines = []

        for error in errors:
            if hasattr(error, 'error_type'):
                # ValidationError from response_validator
                error_type = error.error_type.value if hasattr(error.error_type, 'value') else str(error.error_type)
                error_lines.append(f"- {error_type}: {error.message}")

                if hasattr(error, 'param_name') and error.param_name:
                    error_lines.append(f"  Parameter: {error.param_name}")
                if hasattr(error, 'expected') and error.expected:
                    error_lines.append(f"  Expected: {error.expected}")
                if hasattr(error, 'actual') and error.actual:
                    error_lines.append(f"  Actual: {error.actual}")

            elif hasattr(error, 'type'):
                # Legacy format
                error_lines.append(f"- {error.type}: {error.message}")
                if hasattr(error, 'details') and error.details:
                    for key, value in error.details.items():
                        error_lines.append(f"  {key}: {value}")
            else:
                # Fallback
                error_lines.append(f"- {str(error)}")

        return "\n".join(error_lines)


class ToolExecutionManager:
    """Manages tool call parsing, validation, and execution."""

    def __init__(self,
                 tools_manager: ToolsManager,
                 conversation_manager: Any,
                 session_manager: Any,
                 ui_controller: Any,
                 config: Optional[AppConfig] = None):
        """Initialize tool execution manager.

        Args:
            tools_manager: Tools manager instance
            conversation_manager: Conversation manager for messages
            session_manager: Session manager for recording
            ui_controller: UI controller for display
            config: Application configuration
        """
        self.tools_manager = tools_manager
        self.conversation = conversation_manager
        self.session = session_manager
        self.ui = ui_controller
        self.config = config or AppConfig()

        self.response_formatter = ToolResponseFormatter(self.config)
        self.error_formatter = ValidationErrorFormatter()

        # Exit on error flag
        self.exit_on_error = False

        # Track if last response had tool calls
        self.had_tool_calls = False

    def set_exit_on_error(self, value: bool):
        """Set whether to exit on tool errors."""
        self.exit_on_error = value

    async def process_response(self, response_text: str) -> tuple[bool, bool]:
        """Process LLM response for tool calls.

        Args:
            response_text: Response text from LLM

        Returns:
            Tuple of (should_continue, had_tool_calls)
                should_continue: True if processing should continue, False if should stop
                had_tool_calls: True if response contained tool calls
        """
        # Store the raw LLM response for logging if tool calls fail
        self._last_llm_response = response_text

        try:
            info("tool_execution", "Starting response parsing...")

            parsed = parse_response(response_text, format_type=self.config.tools.TOOL_FORMAT)

            info("tool_execution", f"Parsing complete. Has tool calls: {parsed.has_tool_calls}")

            # ALWAYS add the assistant's response to the conversation
            # This includes responses with tool calls
            self.conversation.add_assistant_message(response_text)

            self.had_tool_calls = parsed.has_tool_calls

            if parsed.has_tool_calls:
                info("tool_execution", f"Found {len(parsed.tool_calls)} tool calls")
                should_continue = await self.handle_tool_calls(parsed)
                return (should_continue, True)  # Return had_tool_calls=True
            else:
                # Regular text response - already added above
                return (True, False)  # Return had_tool_calls=False

        except MalformedToolCallError as e:
            # Even malformed tool calls should be recorded as assistant messages
            self.conversation.add_assistant_message(response_text)
            should_continue = await self._handle_malformed_tool_call(e)
            # Return True for had_tool_calls to trigger retry when should_continue is True
            # This ensures the LLM gets another chance to fix the malformed call
            return (should_continue, should_continue)

        except Exception as e:
            # Log full exception
            import traceback
            error("tool_execution", f"Failed to parse response: {e}")
            error("tool_execution", f"Exception type: {type(e).__name__}")
            error("tool_execution", f"Traceback:\n{traceback.format_exc()}")

            # Treat as regular text - add to conversation
            self.conversation.add_assistant_message(response_text)
            return (True, False)  # No tool calls

    async def handle_tool_calls(self, parsed: Response) -> bool:
        """Handle tool calls from parsed response.

        Args:
            parsed: Parsed response with tool calls

        Returns:
            True if execution should continue, False if should stop
        """
        tool_calls = [tc.to_dict() for tc in parsed.tool_calls]
        info("tool_execution", f"Executing {len(tool_calls)} tool calls")

        # Show tool summary
        self._show_tool_summary(tool_calls)

        # Validate tool calls
        validation_result = validate_response(
            parsed,
            tools_manager=self.tools_manager,
            level=ValidationLevel[self.config.tools.VALIDATION_LEVEL]
        )

        if not validation_result.is_valid:
            return await self._handle_validation_errors(validation_result.errors)

        # Execute tool calls
        for tool_call in tool_calls:
            should_continue = await self._execute_single_tool(tool_call)
            if not should_continue:
                return False

        return True

    async def _execute_single_tool(self, tool_call: Dict[str, Any]) -> bool:
        """Execute a single tool call.

        Args:
            tool_call: Tool call dictionary

        Returns:
            True if execution should continue, False if should stop
        """
        tool_name = tool_call.get("function", "")
        tool_args = tool_call.get("parameters", {})

        # Show execution details
        if self.config.tools.SHOW_TOOL_PARAMETERS:
            self._show_tool_execution(tool_name, tool_args)

        try:
            # Execute tool
            result = await self.tools_manager.execute_tool(tool_name, tool_args)

            # Record success
            self.session.record_tool_call(tool_name, tool_args, result, success=True)

            # Show success
            self._show_success(f"✅ Tool {tool_name} completed")

            # Special handling for specific tools
            if tool_name == "todo_write":
                await self._handle_todo_update(tool_args.get('todos', []))

            # Add result to conversation
            formatted_result = self.response_formatter.format_for_conversation(
                result, True, tool_name
            )
            self.conversation.messages.append({
                "role": "user",
                "content": formatted_result
            })

            # Display result if configured
            if self.config.tools.SHOW_TOOL_RESULTS:
                display_text = self.response_formatter.format_for_display(result, tool_name)
                self._show_tool_response(display_text)

            return True

        except Exception as e:
            return await self._handle_tool_error(tool_name, tool_args, str(e))

    async def _handle_tool_error(self, tool_name: str, tool_args: Dict, error_msg: str) -> bool:
        """Handle tool execution error.

        Args:
            tool_name: Name of the failed tool
            tool_args: Tool arguments
            error_msg: Error message

        Returns:
            True if execution should continue, False if should stop
        """
        # Record failure
        self.session.record_tool_call(tool_name, tool_args, None, success=False, error=error_msg)

        # Show error
        error_details = (f"❌ Tool failed: {tool_name}\n"
                        f"Error: {error_msg}\n"
                        f"Parameters: {json.dumps(tool_args, indent=2) if tool_args else 'None'}")
        self._show_error(error_details)

        # Log the failed tool call with the raw LLM response
        error("tool_execution", f"Tool execution failed: {tool_name}", error=error_msg)

        # Log the complete LLM response that caused this failure for debugging
        if hasattr(self, '_last_llm_response'):
            error("failed_tool_calls", f"LLM response for failed tool '{tool_name}': {self._last_llm_response}")

        # Check if should exit
        if self.exit_on_error or self.session.get_exit_on_error():
            error("tool_execution", f"Exiting due to tool execution error: {tool_name}")
            self._show_error(f"🛑 Stopping execution due to tool failure: {tool_name} (exit-on-error mode)")
            return False

        # Add error to conversation
        formatted_error = self.response_formatter.format_for_conversation(
            tool_args, False, tool_name, error_msg
        )
        self.conversation.messages.append({
            "role": "user",
            "content": formatted_error
        })

        return True

    async def _handle_malformed_tool_call(self, e: MalformedToolCallError) -> bool:
        """Handle malformed tool call error.

        Args:
            e: Malformed tool call exception

        Returns:
            True if should retry, False if should stop
        """
        error("tool_execution", f"Malformed tool call detected: {e}")

        # Log the raw LLM response that contained the malformed tool call
        if hasattr(self, '_last_llm_response'):
            error("failed_tool_calls", f"LLM response with malformed tool call: {self._last_llm_response}")

        self._show_warning(f"⚠️ Malformed tool call detected. Attempted fixes: {', '.join(e.attempted_fixes)}")

        if self.exit_on_error:
            error("tool_execution", "Exiting due to malformed tool call")
            self._show_error("🛑 Stopping execution due to malformed tool call (exit-on-error mode)")
            return False

        # Add correction prompt
        self.conversation.add_user_message(
            "Your tool call appears to be malformed. Please ensure you use the correct format:\n"
            "<tool_call>\n"
            '{"function": "tool_name", "parameters": {"param1": "value1"}}\n'
            "</tool_call>"
        )

        return True

    async def _handle_validation_errors(self, errors: List) -> bool:
        """Handle tool validation errors.

        Args:
            errors: List of validation errors

        Returns:
            True if should retry, False if should stop
        """
        error_msg = self.error_formatter.format_errors(errors)
        self._show_error(f"❌ Tool validation failed:\n{error_msg}")

        # Log the raw LLM response that failed validation
        if hasattr(self, '_last_llm_response'):
            error("failed_tool_calls", f"LLM response with validation errors: {self._last_llm_response}")

        if self.exit_on_error:
            error("tool_execution", "Exiting due to tool validation error")
            self._show_error("🛑 Stopping execution due to tool validation error (exit-on-error mode)")
            return False

        # Request correction
        self.conversation.add_user_message(
            f"Tool call validation failed:\n{error_msg}\nPlease correct and try again."
        )

        return True

    async def _handle_todo_update(self, todos: List[Dict[str, Any]]):
        """Handle todo list updates from todo_write tool.

        Args:
            todos: List of todo items
        """
        # Clear existing todos
        self.session.todos.clear()

        # Add new todos
        for todo in todos:
            text = todo.get('content', '')
            status_str = todo.get('status', 'pending')

            if text:
                todo_item = self.session.add_todo(text)

                # Update status
                if status_str == 'completed':
                    self.session.update_todo_status(todo_item.id, TodoStatus.COMPLETED)
                elif status_str == 'in_progress':
                    self.session.update_todo_status(todo_item.id, TodoStatus.IN_PROGRESS)

        # Display updated list
        self._display_todo_list()

    def _display_todo_list(self):
        """Display the current TODO list."""
        session_todos = self.session.get_todos()

        if session_todos:
            todo_text = "📋 Updated TODO List:\n"
            for i, todo_item in enumerate(session_todos, 1):
                if todo_item.status == TodoStatus.COMPLETED:
                    symbol = "✓"
                elif todo_item.status == TodoStatus.IN_PROGRESS:
                    symbol = "▶"
                else:
                    symbol = "○"

                todo_text += f"  {i}. {symbol} {todo_item.content}\n"

            self._show_info(todo_text.strip())

        info("tool_execution", f"Updated TODO list with {len(session_todos)} items")

    # UI Helper Methods

    def _show_tool_summary(self, tool_calls: List[Dict]):
        """Show summary of tools to be executed."""
        if tool_calls:
            tools_summary = "🛠️ Detected tool calls:\n"
            for tc in tool_calls:
                tool_name = tc.get("function", "unknown")
                tools_summary += f"  • {tool_name}\n"
            self._show_info(tools_summary.strip())

    def _show_tool_execution(self, tool_name: str, tool_args: Dict):
        """Show tool execution details."""
        params_str = json.dumps(tool_args, indent=2) if tool_args else "No parameters"
        self._show_info(f"🔧 Executing tool: {tool_name}\nParameters:\n{params_str}")

    def _show_tool_response(self, response_text: str):
        """Show tool response."""
        self.ui.add_message("Tool Response", response_text, "success")
        self.ui.messages.scroll_to_bottom()
        self._draw_ui()

    def _show_info(self, message: str):
        """Show info message."""
        self.ui.add_message("System", message, "info")
        self.ui.messages.scroll_to_bottom()
        self._draw_ui()

    def _show_success(self, message: str):
        """Show success message."""
        self.ui.add_message("System", message, "success")
        self.ui.messages.scroll_to_bottom()
        self._draw_ui()

    def _show_warning(self, message: str):
        """Show warning message."""
        self.ui.add_message("System", message, "warning")
        self.ui.messages.scroll_to_bottom()
        self._draw_ui()

    def _show_error(self, message: str):
        """Show error message."""
        self.ui.add_message("System", message, "error")
        self.ui.messages.scroll_to_bottom()
        self._draw_ui()

    def _draw_ui(self):
        """Draw UI (handles curses errors)."""
        try:
            self.ui.draw()
            if hasattr(self.ui, 'stdscr'):
                self.ui.stdscr.refresh()
        except:
            # Ignore curses errors
            pass