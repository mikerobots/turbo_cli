"""
Prompt mode commands for switching between different AI personalities.
"""

from typing import List, TYPE_CHECKING
from pathlib import Path

from ..base import Command, CommandResult, CommandStatus

if TYPE_CHECKING:
    from ..base import CommandContext


class ModeCommand(Command):
    """Switch between different prompt modes."""

    def __init__(self):
        super().__init__(
            name="mode",
            description="Switch prompt mode or show current mode",
            aliases=["m", "prompt"]
        )
        self.usage = "[mode_name]"
        self.examples = [
            "/mode - Show current mode and available modes",
            "/mode coding - Switch to coding mode",
            "/mode chat - Switch to chat mode"
        ]

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute mode command."""
        # Get prompt_modes from config
        if not context.config:
            return CommandResult(
                CommandStatus.ERROR,
                message="Configuration not available"
            )

        prompt_config = context.config.get("prompt_modes", {})
        modes = prompt_config.get("modes", {})
        default_mode = prompt_config.get("default", "chat")

        # Get current mode from context
        current_mode = context.get_app_state("current_prompt_mode", default_mode)

        if not args:
            # Show current mode and available modes
            mode_info = modes.get(current_mode, {})
            icon = mode_info.get("icon", "")
            name = mode_info.get("name", current_mode.title())

            message = f"📊 Current Mode: {icon} {name}\n\n"
            message += "Available modes:\n"

            for mode_id, mode_data in modes.items():
                icon = mode_data.get("icon", "")
                name = mode_data.get("name", mode_id.title())
                desc = mode_data.get("description", "")
                temp = mode_data.get("temperature", 0.7)

                if mode_id == current_mode:
                    message += f"  {icon} {name} (current) - {desc}\n"
                else:
                    message += f"  {icon} {name} - {desc}\n"
                message += f"     Temperature: {temp}\n"

            message += "\nUse /mode <name> to switch modes"

            context.add_message("System", message, "info")
            return CommandResult(CommandStatus.SUCCESS)

        # Switch to new mode
        new_mode = args[0].lower()

        if new_mode not in modes:
            available = ", ".join(modes.keys())
            return CommandResult(
                CommandStatus.ERROR,
                message=f"Unknown mode: {new_mode}. Available modes: {available}"
            )

        # Get mode details
        mode_info = modes[new_mode]
        icon = mode_info.get("icon", "")
        name = mode_info.get("name", new_mode.title())
        desc = mode_info.get("description", "")
        prompt_file = mode_info.get("prompt_file", "")
        temperature = mode_info.get("temperature", 0.7)
        max_tokens = mode_info.get("max_tokens", 2000)

        # Update app state
        context.set_app_state("current_prompt_mode", new_mode)
        context.set_app_state("prompt_mode_info", mode_info)

        # Update LLM parameters if endpoint is available
        if context.llm_endpoint:
            context.llm_endpoint.temperature = temperature
            context.llm_endpoint.max_tokens = max_tokens

        # Trigger prompt recompilation if app has that method
        app = context.get_app_state("app_instance")
        if app and hasattr(app, '_recompile_prompt_for_mode'):
            app._recompile_prompt_for_mode(new_mode, mode_info)

        message = f"{icon} Switched to {name} mode\n"
        message += f"  {desc}\n"
        message += f"  Temperature: {temperature}, Max tokens: {max_tokens}"

        context.add_message("System", message, "success")

        # Mark that we need UI redraw
        return CommandResult(
            CommandStatus.SUCCESS,
            message=message,
            needs_redraw=True
        )


class ModesCommand(Command):
    """List all available prompt modes."""

    def __init__(self):
        super().__init__(
            name="modes",
            description="List all available prompt modes",
            aliases=["prompts", "personalities"]
        )

    def execute(self, args: List[str], context: 'CommandContext') -> CommandResult:
        """Execute modes command."""
        # Get prompt_modes from config
        if not context.config:
            return CommandResult(
                CommandStatus.ERROR,
                message="Configuration not available"
            )

        prompt_config = context.config.get("prompt_modes", {})
        modes = prompt_config.get("modes", {})
        default_mode = prompt_config.get("default", "chat")
        current_mode = context.get_app_state("current_prompt_mode", default_mode)

        if not modes:
            return CommandResult(
                CommandStatus.ERROR,
                message="No prompt modes configured"
            )

        message = "🎭 Available Prompt Modes\n"
        message += "=" * 30 + "\n\n"

        for mode_id, mode_data in modes.items():
            icon = mode_data.get("icon", "")
            name = mode_data.get("name", mode_id.title())
            desc = mode_data.get("description", "")
            temp = mode_data.get("temperature", 0.7)
            tokens = mode_data.get("max_tokens", 2000)

            is_current = mode_id == current_mode
            current_marker = " ← current" if is_current else ""

            message += f"{icon} {name}{current_marker}\n"
            message += f"  ID: {mode_id}\n"
            message += f"  Description: {desc}\n"
            message += f"  Temperature: {temp}\n"
            message += f"  Max tokens: {tokens}\n\n"

        message += "Use /mode <id> to switch modes"

        context.add_message("System", message, "info")
        return CommandResult(CommandStatus.SUCCESS)


def register_commands():
    """Register all prompt mode commands.

    Returns:
        List of Command instances
    """
    return [
        ModeCommand(),
        ModesCommand(),
    ]