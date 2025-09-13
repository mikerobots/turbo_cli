"""
Enhanced LLM Manager with Prompt Profiles and Tool Integration

This module provides an advanced LLM management system that combines:
- Prompt profiles for different modes (coding, research, chat, etc.)
- Tool system integration with tag-based filtering
- Dynamic prompt and tool loading based on context
"""

import json
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, List, Callable, Union
from dataclasses import dataclass, field
from enum import Enum

from libs.llm_stream import connect_with_config, Message, LLMConfig
from base import get_logger
from libs.tools import ToolsManager
from libs.system_prompt import SystemPromptManager, SystemPromptConfig


class LLMMode(Enum):
    """Predefined LLM operation modes"""
    CHAT = "chat"           # General conversation mode
    CODING = "coding"       # Software development mode
    RESEARCH = "research"   # Research and analysis mode
    CREATIVE = "creative"   # Creative writing mode
    TECHNICAL = "technical" # Technical documentation mode
    CUSTOM = "custom"       # Custom mode with user-defined settings


@dataclass
class PromptProfile:
    """Profile containing prompt configuration and tool settings"""
    name: str
    mode: LLMMode
    system_prompt_file: Optional[str] = None
    system_prompt: Optional[str] = None
    tool_tags: List[str] = field(default_factory=lambda: ['base'])
    temperature: float = 0.7
    max_tokens: int = 2048
    top_p: float = 0.95
    include_tools: bool = True
    tool_format: str = 'qwen'  # 'qwen', 'openai', 'anthropic', 'llama'
    custom_settings: Dict[str, Any] = field(default_factory=dict)

    def load_prompt(self, prompts_dir: Path) -> None:
        """Load system prompt from file if specified"""
        if self.system_prompt_file:
            prompt_path = prompts_dir / self.system_prompt_file
            if prompt_path.exists():
                self.system_prompt = prompt_path.read_text(encoding='utf-8')
            else:
                # Try as absolute path
                prompt_path = Path(self.system_prompt_file)
                if prompt_path.exists():
                    self.system_prompt = prompt_path.read_text(encoding='utf-8')


class LLMManager:
    """
    Enhanced LLM Manager that combines prompt profiles with tool integration
    """

    # Default prompt profiles for different modes
    DEFAULT_PROFILES = {
        LLMMode.CHAT: PromptProfile(
            name="chat",
            mode=LLMMode.CHAT,
            system_prompt_file="chat.md",
            tool_tags=['base'],
            temperature=0.9,
            include_tools=False
        ),
        LLMMode.CODING: PromptProfile(
            name="coding",
            mode=LLMMode.CODING,
            system_prompt_file="coding.md",
            tool_tags=['base', 'developer', 'file'],
            temperature=0.3,
            max_tokens=4096,
            include_tools=True
        ),
        LLMMode.RESEARCH: PromptProfile(
            name="research",
            mode=LLMMode.RESEARCH,
            system_prompt_file="research.md",
            tool_tags=['base', 'web', 'research', 'file'],
            temperature=0.5,
            include_tools=True
        ),
        LLMMode.CREATIVE: PromptProfile(
            name="creative",
            mode=LLMMode.CREATIVE,
            system_prompt_file="creative.md",
            tool_tags=['base'],
            temperature=0.95,
            top_p=0.98,
            include_tools=False
        ),
        LLMMode.TECHNICAL: PromptProfile(
            name="technical",
            mode=LLMMode.TECHNICAL,
            system_prompt_file="technical.md",
            tool_tags=['base', 'file', 'developer'],
            temperature=0.2,
            include_tools=True
        )
    }

    def __init__(
        self,
        config: Optional[LLMConfig] = None,
        prompts_dir: Optional[str] = None,
        tools_dir: Optional[str] = None,
        default_mode: LLMMode = LLMMode.CHAT,
        custom_profiles: Optional[Dict[str, PromptProfile]] = None
    ):
        """
        Initialize the LLM Manager

        Args:
            config: LLM configuration (will load from config.json if not provided)
            prompts_dir: Directory containing prompt files (default: ./prompts)
            tools_dir: Directory containing tool definitions (default: ./tools/definitions)
            default_mode: Default operation mode
            custom_profiles: Additional custom prompt profiles
        """
        self.logger = get_logger()

        # Initialize LLM client
        self.llm_client = connect_with_config()

        # Set up directories
        self.prompts_dir = Path(prompts_dir) if prompts_dir else Path("prompts")
        if not self.prompts_dir.exists():
            self.prompts_dir.mkdir(parents=True, exist_ok=True)
            self.logger.log_system_event(f"Created prompts directory: {self.prompts_dir}")

        # Initialize tools manager
        self.tools_manager = ToolsManager(
            definitions_dir=tools_dir,
            format_type='qwen'  # Default format
        )

        # Initialize system prompt manager
        self.prompt_manager = SystemPromptManager(
            prompts_dir=self.prompts_dir,
            tools_manager=self.tools_manager
        )

        # Load prompt profiles
        self.profiles = self.DEFAULT_PROFILES.copy()
        if custom_profiles:
            for name, profile in custom_profiles.items():
                self.profiles[profile.mode] = profile

        # Load prompts from files
        self._load_all_prompts()

        # Load custom profiles from JSON if exists
        self._load_custom_profiles()

        # Set current mode
        self.current_mode = default_mode
        self.current_profile = self.profiles.get(default_mode)

        self.logger.log_system_event(
            f"LLM Manager initialized with mode: {default_mode.value}"
        )

    def _load_all_prompts(self) -> None:
        """Load all prompt files for profiles"""
        for profile in self.profiles.values():
            profile.load_prompt(self.prompts_dir)
            if profile.system_prompt:
                self.logger.log_system_event(
                    f"Loaded prompt for profile: {profile.name}"
                )

    def _load_custom_profiles(self) -> None:
        """Load custom profiles from JSON configuration"""
        profiles_file = self.prompts_dir / "profiles.json"
        if profiles_file.exists():
            try:
                with open(profiles_file, 'r') as f:
                    custom_data = json.load(f)
                    for name, data in custom_data.items():
                        mode = LLMMode(data.get('mode', 'custom'))
                        profile = PromptProfile(
                            name=name,
                            mode=mode,
                            system_prompt_file=data.get('system_prompt_file'),
                            tool_tags=data.get('tool_tags', ['base']),
                            temperature=data.get('temperature', 0.7),
                            max_tokens=data.get('max_tokens', 2048),
                            top_p=data.get('top_p', 0.95),
                            include_tools=data.get('include_tools', True),
                            tool_format=data.get('tool_format', 'qwen'),
                            custom_settings=data.get('custom_settings', {})
                        )
                        profile.load_prompt(self.prompts_dir)
                        self.profiles[mode] = profile
                        self.logger.log_system_event(
                            f"Loaded custom profile: {name}"
                        )
            except Exception as e:
                self.logger.log_error(
                    f"Failed to load custom profiles: {e}",
                    context="profile_loading"
                )

    def set_mode(self, mode: Union[LLMMode, str]) -> None:
        """
        Set the current operation mode

        Args:
            mode: LLMMode enum or string mode name
        """
        if isinstance(mode, str):
            mode = LLMMode(mode)

        self.current_mode = mode
        self.current_profile = self.profiles.get(mode)

        if self.current_profile:
            # Update tools manager format if needed
            self.tools_manager.format_type = self.current_profile.tool_format
            from tools.formatters import FormatterFactory
            self.tools_manager.formatter = FormatterFactory.get_formatter(
                self.current_profile.tool_format
            )

            self.logger.log_system_event(
                f"Switched to mode: {mode.value} with profile: {self.current_profile.name}"
            )
        else:
            self.logger.log_warning(
                f"No profile found for mode: {mode.value}"
            )

    def get_profile(self, mode: Optional[LLMMode] = None) -> Optional[PromptProfile]:
        """
        Get a prompt profile

        Args:
            mode: Mode to get profile for (uses current if not specified)

        Returns:
            PromptProfile or None if not found
        """
        if mode is None:
            return self.current_profile
        return self.profiles.get(mode)

    def create_custom_profile(
        self,
        name: str,
        system_prompt: str,
        tool_tags: Optional[List[str]] = None,
        **kwargs
    ) -> PromptProfile:
        """
        Create a custom prompt profile

        Args:
            name: Profile name
            system_prompt: System prompt text or file path
            tool_tags: List of tool tags to include
            **kwargs: Additional profile settings

        Returns:
            Created PromptProfile
        """
        profile = PromptProfile(
            name=name,
            mode=LLMMode.CUSTOM,
            system_prompt=system_prompt,
            tool_tags=tool_tags or ['base'],
            **kwargs
        )

        # Check if system_prompt looks like a file name (not multiline, ends with .md)
        if '\n' not in system_prompt and system_prompt.endswith('.md'):
            prompt_path = self.prompts_dir / system_prompt
            if prompt_path.exists():
                profile.system_prompt_file = system_prompt
                profile.load_prompt(self.prompts_dir)
        # Otherwise use it as literal prompt text
        else:
            profile.system_prompt = system_prompt

        self.profiles[LLMMode.CUSTOM] = profile
        return profile

    def format_tools_for_prompt(
        self,
        profile: Optional[PromptProfile] = None,
        additional_tags: Optional[List[str]] = None
    ) -> str:
        """
        Format tools for inclusion in prompt based on profile

        Args:
            profile: Profile to use (uses current if not specified)
            additional_tags: Additional tags to include

        Returns:
            Formatted tools string
        """
        if profile is None:
            profile = self.current_profile

        if not profile or not profile.include_tools:
            return ""

        # Combine profile tags with additional tags
        tags = profile.tool_tags.copy()
        if additional_tags:
            tags.extend(additional_tags)

        # Get tools based on format
        if profile.tool_format == 'qwen':
            return self.tools_manager.to_qwen_format(tags=tags)
        elif profile.tool_format == 'openai':
            tools = self.tools_manager.to_openai_format(tags=tags)
            return json.dumps(tools, indent=2)
        elif profile.tool_format == 'anthropic':
            tools = self.tools_manager.to_anthropic_format(tags=tags)
            return json.dumps(tools, indent=2)
        elif profile.tool_format == 'llama':
            return self.tools_manager.to_llama_format(tags=tags)

        return ""

    def prepare_messages(
        self,
        user_prompt: str,
        mode: Optional[LLMMode] = None,
        include_tools: Optional[bool] = None,
        history: Optional[List[Message]] = None,
        additional_system: Optional[str] = None
    ) -> List[Message]:
        """
        Prepare messages with appropriate prompt and tools

        Args:
            user_prompt: User's message
            mode: Mode to use (uses current if not specified)
            include_tools: Whether to include tools (overrides profile setting)
            history: Conversation history
            additional_system: Additional system prompt to append

        Returns:
            List of prepared messages
        """
        profile = self.get_profile(mode)
        if not profile:
            profile = self.current_profile

        messages = []

        # Use SystemPromptManager to compile the system prompt
        if profile:
            # Create config from profile
            config = SystemPromptConfig(
                system_prompt=profile.system_prompt,
                system_prompt_file=profile.system_prompt_file,
                tool_tags=profile.tool_tags,
                include_tools=include_tools if include_tools is not None else profile.include_tools,
                tool_format=profile.tool_format,
                additional_context=additional_system
            )

            # Compile the system prompt
            system_prompt = self.prompt_manager.compile_prompt(config)

            if system_prompt:
                messages.append(Message("system", system_prompt))
        elif additional_system:
            # If no profile but additional system provided
            messages.append(Message("system", additional_system))

        # Add history
        if history:
            messages.extend(history)

        # Add user message
        messages.append(Message("user", user_prompt))

        return messages

    async def chat(
        self,
        user_prompt: str,
        mode: Optional[LLMMode] = None,
        stream_callback: Optional[Callable[[str], None]] = None,
        include_tools: Optional[bool] = None,
        history: Optional[List[Message]] = None,
        execute_tools: bool = False,
        **kwargs
    ) -> str:
        """
        Send a chat request with appropriate profile and tools

        Args:
            user_prompt: User's message
            mode: Mode to use (uses current if not specified)
            stream_callback: Callback for streaming responses
            include_tools: Whether to include tools
            history: Conversation history
            execute_tools: Whether to automatically execute tool calls
            **kwargs: Additional parameters for LLM

        Returns:
            LLM response
        """
        # Get profile
        profile = self.get_profile(mode)
        if not profile:
            profile = self.current_profile

        # Prepare messages
        messages = self.prepare_messages(
            user_prompt,
            mode,
            include_tools,
            history
        )

        # Merge profile settings with kwargs
        llm_params = {
            'temperature': profile.temperature if profile else 0.7,
            'max_tokens': profile.max_tokens if profile else 2048,
            'top_p': profile.top_p if profile else 0.95,
        }
        llm_params.update(kwargs)

        # Send to LLM
        response = self.llm_client.chat(
            messages,
            stream_callback=stream_callback,
            **llm_params
        )

        # Parse and execute tools if requested
        if execute_tools and profile and profile.include_tools:
            tool_results = await self.process_tool_calls(response, profile)
            if tool_results:
                # Add tool results to conversation and get follow-up response
                for tool_result in tool_results:
                    messages.append(Message("assistant", f"Tool call: {tool_result['call']}"))
                    messages.append(Message("system", f"Tool result: {tool_result['result']}"))

                # Get follow-up response
                response = self.llm_client.chat(
                    messages,
                    stream_callback=stream_callback,
                    **llm_params
                )

        return response

    async def process_tool_calls(
        self,
        response: str,
        profile: Optional[PromptProfile] = None
    ) -> List[Dict[str, Any]]:
        """
        Parse and execute tool calls from LLM response

        Args:
            response: LLM response text
            profile: Profile to use for tool format

        Returns:
            List of tool execution results
        """
        if not profile:
            profile = self.current_profile

        if not profile:
            return []

        results = []

        # Parse tool calls based on format
        tool_calls = self.tools_manager.parse_tool_call(response)

        if tool_calls:
            # Handle single tool call
            if isinstance(tool_calls, dict):
                tool_calls = [tool_calls]

            # Execute each tool call
            for call in tool_calls:
                try:
                    tool_name = call.get('function') or call.get('name')
                    parameters = call.get('parameters') or call.get('arguments', {})

                    # Check if tool is available with current tags
                    available_tools = self.tools_manager.list_tools(tags=profile.tool_tags)
                    if tool_name in available_tools:
                        result = await self.tools_manager.execute_tool(
                            tool_name,
                            parameters
                        )
                        results.append({
                            'call': call,
                            'result': result
                        })
                        self.logger.log_system_event(
                            f"Executed tool: {tool_name}"
                        )
                    else:
                        self.logger.log_warning(
                            f"Tool '{tool_name}' not available with current tags: {profile.tool_tags}"
                        )
                except Exception as e:
                    self.logger.log_error(
                        f"Failed to execute tool: {e}",
                        context="tool_execution"
                    )

        return results

    def list_available_tools(
        self,
        mode: Optional[LLMMode] = None
    ) -> List[str]:
        """
        List tools available for a mode

        Args:
            mode: Mode to check (uses current if not specified)

        Returns:
            List of available tool names
        """
        profile = self.get_profile(mode)
        if not profile:
            return []

        return self.tools_manager.list_tools(tags=profile.tool_tags)

    def get_all_modes(self) -> List[str]:
        """Get list of all available modes"""
        return [mode.value for mode in self.profiles.keys()]

    def save_profile(self, profile: PromptProfile, name: Optional[str] = None) -> None:
        """
        Save a profile to the profiles.json file

        Args:
            profile: Profile to save
            name: Optional name override
        """
        profiles_file = self.prompts_dir / "profiles.json"

        # Load existing profiles
        existing = {}
        if profiles_file.exists():
            try:
                with open(profiles_file, 'r') as f:
                    existing = json.load(f)
            except:
                pass

        # Add new profile
        profile_name = name or profile.name
        existing[profile_name] = {
            'mode': profile.mode.value,
            'system_prompt_file': profile.system_prompt_file,
            'tool_tags': profile.tool_tags,
            'temperature': profile.temperature,
            'max_tokens': profile.max_tokens,
            'top_p': profile.top_p,
            'include_tools': profile.include_tools,
            'tool_format': profile.tool_format,
            'custom_settings': profile.custom_settings
        }

        # Save to file
        with open(profiles_file, 'w') as f:
            json.dump(existing, f, indent=2)

        self.logger.log_system_event(
            f"Saved profile: {profile_name}"
        )