"""
Context Builder for System Prompts

Provides utilities for adding contextual information to system prompts,
such as date, time, working directory, and other environment details.
"""

from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
import os
import platform


class ContextBuilder:
    """Builds contextual information for system prompts."""

    def __init__(self):
        """Initialize context builder."""
        self.sections: List[str] = []

    def add_temporal_context(self,
                            include_date: bool = True,
                            include_time: bool = True,
                            include_weekday: bool = True,
                            custom_format: Optional[Dict[str, str]] = None) -> 'ContextBuilder':
        """Add date and time context.

        Args:
            include_date: Include current date
            include_time: Include current time
            include_weekday: Include day of week
            custom_format: Custom strftime formats for date/time

        Returns:
            Self for chaining
        """
        now = datetime.now()
        parts = []

        formats = custom_format or {}

        if include_weekday:
            weekday = now.strftime(formats.get('weekday', '%A'))
            parts.append(f"Day: {weekday}")

        if include_date:
            date_str = now.strftime(formats.get('date', '%Y-%m-%d'))
            parts.append(f"Date: {date_str}")

        if include_time:
            time_str = now.strftime(formats.get('time', '%H:%M:%S'))
            parts.append(f"Time: {time_str}")

        if parts:
            context = "# Temporal Context\n" + "\n".join(f"- {part}" for part in parts)
            self.sections.append(context)

        return self

    def add_environment_context(self,
                               working_directory: Optional[str] = None,
                               include_platform: bool = False,
                               include_python_version: bool = False,
                               custom_vars: Optional[Dict[str, str]] = None) -> 'ContextBuilder':
        """Add environment context.

        Args:
            working_directory: Working directory path (uses cwd if None)
            include_platform: Include platform information
            include_python_version: Include Python version
            custom_vars: Additional environment variables to include

        Returns:
            Self for chaining
        """
        parts = []

        # Working directory
        work_dir = working_directory or os.getcwd()
        parts.append(f"Working Directory: {work_dir}")
        parts.append("All file paths and commands will be executed relative to the working directory")

        # Platform info
        if include_platform:
            parts.append(f"Platform: {platform.system()} {platform.release()}")
            parts.append(f"Architecture: {platform.machine()}")

        # Python version
        if include_python_version:
            parts.append(f"Python: {platform.python_version()}")

        # Custom environment variables
        if custom_vars:
            for key, value in custom_vars.items():
                parts.append(f"{key}: {value}")

        if parts:
            context = "# Environment Context\n" + "\n".join(f"- {part}" for part in parts)
            self.sections.append(context)

        return self

    def add_session_context(self,
                           session_id: Optional[str] = None,
                           user_info: Optional[Dict[str, Any]] = None,
                           capabilities: Optional[List[str]] = None) -> 'ContextBuilder':
        """Add session-specific context.

        Args:
            session_id: Current session ID
            user_info: User information dictionary
            capabilities: List of enabled capabilities

        Returns:
            Self for chaining
        """
        parts = []

        if session_id:
            parts.append(f"Session ID: {session_id}")

        if user_info:
            for key, value in user_info.items():
                parts.append(f"{key}: {value}")

        if capabilities:
            parts.append("Enabled capabilities: " + ", ".join(capabilities))

        if parts:
            context = "# Session Context\n" + "\n".join(f"- {part}" for part in parts)
            self.sections.append(context)

        return self

    def add_custom_section(self, title: str, content: str) -> 'ContextBuilder':
        """Add a custom context section.

        Args:
            title: Section title
            content: Section content

        Returns:
            Self for chaining
        """
        section = f"# {title}\n{content}"
        self.sections.append(section)
        return self

    def add_raw_text(self, text: str) -> 'ContextBuilder':
        """Add raw text without formatting.

        Args:
            text: Raw text to add

        Returns:
            Self for chaining
        """
        self.sections.append(text)
        return self

    def build(self) -> str:
        """Build the final context string.

        Returns:
            Formatted context string
        """
        if not self.sections:
            return ""
        return "\n\n".join(self.sections)

    def clear(self) -> 'ContextBuilder':
        """Clear all sections.

        Returns:
            Self for chaining
        """
        self.sections.clear()
        return self


class StandardContext:
    """Standard context configurations for common use cases."""

    @staticmethod
    def minimal(working_directory: Optional[str] = None) -> str:
        """Get minimal context with just working directory.

        Args:
            working_directory: Working directory path

        Returns:
            Context string
        """
        builder = ContextBuilder()
        builder.add_environment_context(working_directory=working_directory)
        return builder.build()

    @staticmethod
    def standard(working_directory: Optional[str] = None,
                session_id: Optional[str] = None) -> str:
        """Get standard context with date, time, and working directory.

        Args:
            working_directory: Working directory path
            session_id: Session ID

        Returns:
            Context string
        """
        builder = ContextBuilder()
        builder.add_temporal_context()
        builder.add_environment_context(working_directory=working_directory)

        if session_id:
            builder.add_session_context(session_id=session_id)

        return builder.build()

    @staticmethod
    def detailed(working_directory: Optional[str] = None,
                session_id: Optional[str] = None,
                user_info: Optional[Dict[str, Any]] = None,
                capabilities: Optional[List[str]] = None) -> str:
        """Get detailed context with all available information.

        Args:
            working_directory: Working directory path
            session_id: Session ID
            user_info: User information
            capabilities: Enabled capabilities

        Returns:
            Context string
        """
        builder = ContextBuilder()
        builder.add_temporal_context(include_date=True, include_time=True, include_weekday=True)
        builder.add_environment_context(
            working_directory=working_directory,
            include_platform=True,
            include_python_version=True
        )
        builder.add_session_context(
            session_id=session_id,
            user_info=user_info,
            capabilities=capabilities
        )
        return builder.build()

    @staticmethod
    def for_coding(working_directory: Optional[str] = None,
                  project_info: Optional[Dict[str, str]] = None) -> str:
        """Get context optimized for coding tasks.

        Args:
            working_directory: Working directory path
            project_info: Project information (name, type, etc.)

        Returns:
            Context string
        """
        builder = ContextBuilder()

        # Basic temporal context
        builder.add_temporal_context(include_time=False)

        # Environment with platform info
        builder.add_environment_context(
            working_directory=working_directory,
            include_platform=True,
            include_python_version=True
        )

        # Add project info if available
        if project_info:
            content = "\n".join(f"- {key}: {value}" for key, value in project_info.items())
            builder.add_custom_section("Project Information", content)

        return builder.build()


def create_context(preset: str = "standard", **kwargs) -> str:
    """Create context using a preset configuration.

    Args:
        preset: Preset name ('minimal', 'standard', 'detailed', 'coding')
        **kwargs: Additional arguments for the preset

    Returns:
        Context string

    Example:
        >>> context = create_context("standard", working_directory="/home/user/project")
        >>> context = create_context("coding", project_info={"name": "MyApp", "type": "Python"})
    """
    presets = {
        'minimal': StandardContext.minimal,
        'standard': StandardContext.standard,
        'detailed': StandardContext.detailed,
        'coding': StandardContext.for_coding,
    }

    preset_func = presets.get(preset, StandardContext.standard)
    return preset_func(**kwargs)


# Export main classes and functions
__all__ = [
    'ContextBuilder',
    'StandardContext',
    'create_context',
]