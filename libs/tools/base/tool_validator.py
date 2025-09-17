"""
Tool validators for safety and security checks.

Validators can be attached to tools to perform additional validation
beyond parameter type checking. This is especially important for
potentially dangerous operations like shell commands.
"""

import os
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


class ToolValidator(ABC):
    """Base class for tool validators."""

    def __init__(self, root_dir: Optional[str] = None):
        """
        Initialize validator.

        Args:
            root_dir: Root directory for path validation (defaults to cwd)
        """
        self.root_dir = Path(root_dir) if root_dir else Path.cwd()

    @abstractmethod
    def validate(self, parameters: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Validate tool parameters for safety/security.

        Args:
            parameters: Tool parameters to validate

        Returns:
            Tuple of (is_valid, error_message)
            If valid, returns (True, None)
            If invalid, returns (False, error_message)
        """
        pass

    def get_name(self) -> str:
        """Get validator name for logging/debugging."""
        return self.__class__.__name__


class ShellCommandValidator(ToolValidator):
    """
    Validator for shell commands to prevent dangerous operations.

    Blocks:
    - cd (change directory) commands
    - rm/rmdir without absolute paths within root directory
    - Other potentially dangerous commands
    """

    # Patterns for dangerous commands
    BLOCKED_COMMANDS = [
        r'^\s*cd\s+',           # Change directory
        r'^\s*cd$',             # cd alone
        r'^\s*pushd\s+',        # Push directory
        r'^\s*popd\s*',         # Pop directory
    ]

    # Commands that require absolute path validation
    PATH_REQUIRED_COMMANDS = [
        (r'^\s*rm\s+', 'rm'),
        (r'^\s*rm\s+-[rfRi]*\s+', 'rm'),
        (r'^\s*rmdir\s+', 'rmdir'),
        (r'^\s*del\s+', 'del'),
        (r'^\s*rd\s+', 'rd'),
        (r'^\s*mv\s+', 'mv'),
        (r'^\s*move\s+', 'move'),
    ]

    def validate(self, parameters: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate shell command for safety."""
        command = parameters.get('command', '')

        if not command:
            return True, None

        # Check for blocked commands
        for pattern in self.BLOCKED_COMMANDS:
            if re.match(pattern, command, re.IGNORECASE):
                return False, f"Command blocked for safety: '{command.split()[0]}' operations are not allowed"

        # Check commands requiring path validation
        for pattern, cmd_name in self.PATH_REQUIRED_COMMANDS:
            if re.match(pattern, command, re.IGNORECASE):
                return self._validate_path_command(command, cmd_name)

        return True, None

    def _validate_path_command(self, command: str, cmd_name: str) -> Tuple[bool, Optional[str]]:
        """
        Validate commands that operate on paths.

        Ensures paths are absolute and within the root directory.
        """
        # Extract potential paths from command
        # This is a simplified extraction - in production would need more robust parsing
        parts = command.split()

        # Skip command and flags to find paths
        paths = []
        skip_next = False
        for i, part in enumerate(parts[1:], 1):  # Skip the command itself
            if skip_next:
                skip_next = False
                continue

            # Skip flags
            if part.startswith('-'):
                # Some flags take arguments
                if part in ['-t', '--target-directory']:
                    skip_next = True
                continue

            # This looks like a path argument
            paths.append(part)

        if not paths:
            return False, f"{cmd_name} requires a path argument"

        # Validate each path
        for path_str in paths:
            # Remove quotes if present
            path_str = path_str.strip('"\'')

            # Check if it's an absolute path
            path = Path(path_str)
            if not path.is_absolute():
                return False, f"{cmd_name} requires absolute paths, got: '{path_str}'"

            # Check if path is within root directory
            try:
                # Resolve to handle .. and symlinks
                resolved_path = path.resolve()
                resolved_root = self.root_dir.resolve()

                # Check if path is under root
                if not str(resolved_path).startswith(str(resolved_root)):
                    return False, f"Path '{path_str}' is outside allowed directory '{self.root_dir}'"

            except (OSError, RuntimeError):
                # Path doesn't exist yet or can't be resolved
                # For new files, check the parent directory
                parent = path.parent
                if parent.exists():
                    try:
                        resolved_parent = parent.resolve()
                        resolved_root = self.root_dir.resolve()
                        if not str(resolved_parent).startswith(str(resolved_root)):
                            return False, f"Path '{path_str}' would be outside allowed directory '{self.root_dir}'"
                    except (OSError, RuntimeError):
                        return False, f"Cannot validate path '{path_str}'"
                else:
                    # Parent doesn't exist - check if it would be within root
                    if not str(path).startswith(str(self.root_dir)):
                        return False, f"Path '{path_str}' would be outside allowed directory '{self.root_dir}'"

        return True, None


class GitCommandValidator(ToolValidator):
    """
    Validator for git commands to prevent dangerous operations.

    Allows most git operations but can block force pushes,
    branch deletions, etc. based on configuration.
    """

    def __init__(self, root_dir: Optional[str] = None,
                 allow_force_push: bool = False,
                 allow_branch_deletion: bool = False):
        """
        Initialize git validator.

        Args:
            root_dir: Root directory for validation
            allow_force_push: Whether to allow force push operations
            allow_branch_deletion: Whether to allow branch deletion
        """
        super().__init__(root_dir)
        self.allow_force_push = allow_force_push
        self.allow_branch_deletion = allow_branch_deletion

    def validate(self, parameters: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate git command for safety."""
        command = parameters.get('command', '')

        if not command or not command.strip().startswith('git'):
            return True, None  # Not a git command

        # Check for force push
        if not self.allow_force_push:
            if '--force' in command or '-f' in command:
                if 'push' in command:
                    return False, "Force push operations are not allowed"

        # Check for branch deletion
        if not self.allow_branch_deletion:
            if 'branch' in command and ('-d' in command or '-D' in command or '--delete' in command):
                return False, "Branch deletion operations are not allowed"

            # Also check push --delete
            if 'push' in command and '--delete' in command:
                return False, "Remote branch deletion operations are not allowed"

        return True, None


class FileOperationValidator(ToolValidator):
    """
    Validator for file operations to ensure they're within allowed directories.
    """

    SENSITIVE_PATTERNS = [
        r'\.ssh/',
        r'\.gnupg/',
        r'\.aws/',
        r'\.config/gh/',
        r'\.gitconfig',
        r'\.bashrc',
        r'\.zshrc',
        r'\.profile',
        r'/etc/passwd',
        r'/etc/shadow',
    ]

    def validate(self, parameters: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """Validate file operation parameters."""
        # Check for file_path or path parameter
        file_path = parameters.get('file_path') or parameters.get('path') or parameters.get('filename')

        if not file_path:
            return True, None  # No path to validate

        # Check for sensitive file patterns
        for pattern in self.SENSITIVE_PATTERNS:
            if re.search(pattern, str(file_path)):
                return False, f"Access to sensitive file/directory blocked: '{file_path}'"

        # Convert to Path object
        path = Path(file_path)

        # If absolute, check it's within root
        if path.is_absolute():
            try:
                resolved_path = path.resolve() if path.exists() else path
                resolved_root = self.root_dir.resolve()

                if not str(resolved_path).startswith(str(resolved_root)):
                    return False, f"File path '{file_path}' is outside allowed directory '{self.root_dir}'"

            except (OSError, RuntimeError) as e:
                return False, f"Cannot validate file path '{file_path}': {e}"

        return True, None


class ValidatorChain:
    """
    Chain multiple validators together for a tool.

    All validators must pass for the validation to succeed.
    """

    def __init__(self, validators: List[ToolValidator]):
        """
        Initialize validator chain.

        Args:
            validators: List of validators to chain
        """
        self.validators = validators

    def validate(self, parameters: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Run all validators in the chain.

        Returns first validation failure or success if all pass.
        """
        for validator in self.validators:
            is_valid, error_msg = validator.validate(parameters)
            if not is_valid:
                return False, f"[{validator.get_name()}] {error_msg}"

        return True, None

    def add_validator(self, validator: ToolValidator):
        """Add a validator to the chain."""
        self.validators.append(validator)

    def remove_validator(self, validator_class: type):
        """Remove validators of a specific class from the chain."""
        self.validators = [v for v in self.validators if not isinstance(v, validator_class)]