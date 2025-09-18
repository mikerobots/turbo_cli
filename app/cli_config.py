#!/usr/bin/env python3
"""
Configuration and constants for Full CLI application.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class StreamingConfig:
    """Configuration for LLM streaming behavior."""
    REPETITION_CHECK_INTERVAL: int = 200  # Check every N tokens
    REPETITION_MIN_TOKENS: int = 500  # Minimum tokens before checking
    TOKEN_UPDATE_FREQUENCY: int = 5  # Update UI every N tokens
    DISPLAY_UPDATE_FREQUENCY: int = 100  # Update display every N chars
    STREAM_TIMEOUT_SECONDS: int = 300  # 5 minutes timeout
    COMPLETION_TIMEOUT_SECONDS: int = 10  # Completion callback timeout
    INITIAL_TOKEN_DISPLAY: bool = True  # Show first token immediately


@dataclass
class ContextConfig:
    """Configuration for context management."""
    MAX_CONTEXT_TOKENS: int = 192000  # 192K tokens
    DEFAULT_MAX_RESPONSE_TOKENS: int = 65536  # 65K tokens
    COMPACT_THRESHOLD_MESSAGES: int = 10  # Minimum messages before compacting
    COMPACT_RATIO: float = 0.5  # Compact older 50% of messages
    SUMMARY_TIMEOUT_SECONDS: int = 30  # Timeout for summary generation


@dataclass
class DisplayConfig:
    """Configuration for display and UI."""
    TRUNCATE_DISPLAY_LENGTH: int = 1000  # Max chars to display
    TRUNCATE_PREVIEW_LENGTH: int = 900  # Chars to show before truncation
    MESSAGE_SCROLL_BATCH: int = 5  # Scroll every N messages
    SPINNER_STYLE: str = 'dots'  # Spinner animation style
    MAX_INPUT_LINES: int = 5  # Maximum multiline input lines


@dataclass
class ToolConfig:
    """Configuration for tool execution."""
    TOOL_FORMAT: str = 'qwen'  # Tool format type
    VALIDATION_LEVEL: str = 'NORMAL'  # Default validation level
    SHOW_TOOL_PARAMETERS: bool = True  # Display tool parameters
    SHOW_TOOL_RESULTS: bool = True  # Display tool results
    EXIT_ON_ERROR_ENV_VAR: str = 'FULL_CLI_EXIT_ON_ERROR'  # Environment variable


@dataclass
class LogConfig:
    """Configuration for logging."""
    PROMPT_LOG_FILE: str = "llm_prompts_full.txt"
    SYSTEM_PROMPT_LOG_FILE: str = "full_cli_fixed_system_prompt.txt"
    ERROR_LOG_FILE: str = "/tmp/full_cli_fixed_error.log"
    LOG_SEPARATORS: str = "=" * 80
    LOG_SUB_SEPARATORS: str = "-" * 80


@dataclass
class AppConfig:
    """Main application configuration."""
    streaming: StreamingConfig = field(default_factory=StreamingConfig)
    context: ContextConfig = field(default_factory=ContextConfig)
    display: DisplayConfig = field(default_factory=DisplayConfig)
    tools: ToolConfig = field(default_factory=ToolConfig)
    logging: LogConfig = field(default_factory=LogConfig)

    # Application metadata
    APP_NAME: str = "Full CLI Fixed - AI Assistant"
    DEFAULT_LLM_HOST: str = "localhost"
    DEFAULT_LLM_PORT: int = 8080
    DEFAULT_LLM_ENDPOINT: str = "/v1/chat/completions"
    DEFAULT_TEMPERATURE: float = 0.7

    # Timing
    MAIN_LOOP_DELAY: float = 0.01  # Prevent CPU spinning
    EVENT_LOOP_JOIN_TIMEOUT: float = 2.0  # Timeout for joining threads


# Create a singleton instance
default_config = AppConfig()