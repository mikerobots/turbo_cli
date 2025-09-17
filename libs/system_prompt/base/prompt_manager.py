"""
Base System Prompt Manager

Handles system prompt compilation with tool integration for different LLM formats.
"""

from pathlib import Path
from typing import Optional, List, Dict, Any, Union
from dataclasses import dataclass
from abc import ABC, abstractmethod


@dataclass
class SystemPromptConfig:
    """Configuration for system prompt compilation"""
    system_prompt: Optional[str] = None
    system_prompt_file: Optional[str] = None
    tool_tags: List[str] = None
    include_tools: bool = True
    tool_format: str = 'qwen'  # 'qwen', 'openai', 'anthropic', 'llama'
    additional_context: Optional[str] = None

    def __post_init__(self):
        if self.tool_tags is None:
            self.tool_tags = ['base']


class SystemPromptManager:
    """
    Manages system prompt compilation with tool integration
    """

    def __init__(
        self,
        prompts_dir: Optional[Union[str, Path]] = None,
        tools_manager: Optional[Any] = None
    ):
        """
        Initialize the System Prompt Manager

        Args:
            prompts_dir: Directory containing prompt files
            tools_manager: Instance of ToolsManager for tool formatting
        """
        self.prompts_dir = Path(prompts_dir) if prompts_dir else Path("prompts")
        self.tools_manager = tools_manager
        self._formatter_cache = {}

    def load_prompt_from_file(self, prompt_file: str) -> Optional[str]:
        """
        Load a system prompt from a file

        Args:
            prompt_file: Path to the prompt file (relative to prompts_dir or absolute)

        Returns:
            Prompt content or None if file not found
        """
        # Try relative to prompts_dir first
        prompt_path = self.prompts_dir / prompt_file
        if not prompt_path.exists():
            # Try as absolute path
            prompt_path = Path(prompt_file)

        if prompt_path.exists():
            return prompt_path.read_text(encoding='utf-8')
        return None

    def get_formatter(self, format_type: str):
        """
        Get or create a formatter for the specified LLM format

        Args:
            format_type: Type of formatter ('qwen', 'openai', 'anthropic', 'llama')

        Returns:
            SystemFormatter instance
        """
        if format_type not in self._formatter_cache:
            from ..formatters import get_formatter
            self._formatter_cache[format_type] = get_formatter(format_type, self.tools_manager)
        return self._formatter_cache[format_type]

    def compile_prompt(
        self,
        config: SystemPromptConfig
    ) -> str:
        """
        Compile a complete system prompt with tools

        Args:
            config: System prompt configuration

        Returns:
            Compiled system prompt string
        """
        parts = []

        # Load or use system prompt
        system_prompt = config.system_prompt
        if not system_prompt and config.system_prompt_file:
            system_prompt = self.load_prompt_from_file(config.system_prompt_file)

        if system_prompt:
            parts.append(system_prompt)

        # Add tools if requested
        if config.include_tools and self.tools_manager:
            formatter = self.get_formatter(config.tool_format)
            # Use format_tools_section to include BOTH instructions and tools
            tools_section = formatter.format_tools_section(config.tool_tags)
            if tools_section:
                parts.append(tools_section)

        # Add additional context
        if config.additional_context:
            parts.append(config.additional_context)

        # Join with appropriate separators
        return "\n\n".join(parts)

    def compile_from_profile(
        self,
        profile: Any,
        additional_context: Optional[str] = None
    ) -> str:
        """
        Compile system prompt from a PromptProfile object

        Args:
            profile: PromptProfile instance
            additional_context: Additional context to append

        Returns:
            Compiled system prompt string
        """
        config = SystemPromptConfig(
            system_prompt=getattr(profile, 'system_prompt', None),
            system_prompt_file=getattr(profile, 'system_prompt_file', None),
            tool_tags=getattr(profile, 'tool_tags', ['base']),
            include_tools=getattr(profile, 'include_tools', True),
            tool_format=getattr(profile, 'tool_format', 'qwen'),
            additional_context=additional_context
        )
        return self.compile_prompt(config)