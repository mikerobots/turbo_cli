#!/usr/bin/env python3
"""
Integration test for tool validators

Tests the new tool validation system that prevents dangerous operations.
"""

import sys
import unittest
import tempfile
import os
from pathlib import Path
from typing import Dict, Any

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from libs.tools.base import (
    ToolsManager,
    Tool,
    Parameter,
    ShellCommandValidator,
    FileOperationValidator,
    GitCommandValidator,
    ValidatorChain
)
from libs.response_validator import ResponseValidator, ValidationLevel
from libs.common_types import Response, ToolCall


class TestToolValidators(unittest.TestCase):
    """Test tool validator functionality"""

    def setUp(self):
        """Set up test fixtures"""
        # Create a temporary directory for testing
        self.temp_dir = tempfile.mkdtemp()
        self.test_file = Path(self.temp_dir) / "test.txt"
        self.test_file.write_text("test content")

    def tearDown(self):
        """Clean up test fixtures"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    # ShellCommandValidator tests

    def test_shell_validator_blocks_cd(self):
        """Test that cd commands are blocked"""
        validator = ShellCommandValidator(root_dir=self.temp_dir)

        # Test various cd patterns
        test_cases = [
            "cd /tmp",
            "cd ..",
            "  cd  /home",
            "cd",
            "CD /tmp",  # Case insensitive
        ]

        for cmd in test_cases:
            is_valid, error = validator.validate({"command": cmd})
            self.assertFalse(is_valid, f"Command should be blocked: {cmd}")
            self.assertIn("blocked", error.lower())

    def test_shell_validator_blocks_pushd_popd(self):
        """Test that pushd/popd are blocked"""
        validator = ShellCommandValidator(root_dir=self.temp_dir)

        test_cases = [
            "pushd /tmp",
            "popd",
            "  pushd  ..",
        ]

        for cmd in test_cases:
            is_valid, error = validator.validate({"command": cmd})
            self.assertFalse(is_valid, f"Command should be blocked: {cmd}")

    def test_shell_validator_rm_requires_absolute_path(self):
        """Test that rm commands require absolute paths"""
        validator = ShellCommandValidator(root_dir=self.temp_dir)

        # Invalid: relative paths
        invalid_cases = [
            "rm file.txt",
            "rm -rf relative/path",
            "rmdir subdir",
        ]

        for cmd in invalid_cases:
            is_valid, error = validator.validate({"command": cmd})
            self.assertFalse(is_valid, f"Should require absolute path: {cmd}")
            self.assertIn("absolute", error.lower())

    def test_shell_validator_rm_requires_path_within_root(self):
        """Test that rm commands must target paths within root directory"""
        validator = ShellCommandValidator(root_dir=self.temp_dir)

        # Invalid: paths outside root
        invalid_cases = [
            "rm /etc/passwd",
            f"rm -rf /tmp/other",
            "rmdir /home/user/dir",
        ]

        for cmd in invalid_cases:
            is_valid, error = validator.validate({"command": cmd})
            self.assertFalse(is_valid, f"Should block path outside root: {cmd}")
            self.assertIn("outside", error.lower())

        # Valid: paths within root
        valid_path = str(self.test_file)
        valid_cases = [
            f"rm {valid_path}",
            f"rm -f {valid_path}",
        ]

        for cmd in valid_cases:
            is_valid, error = validator.validate({"command": cmd})
            self.assertTrue(is_valid, f"Should allow path within root: {cmd}, error: {error}")

    def test_shell_validator_allows_safe_commands(self):
        """Test that safe commands are allowed"""
        validator = ShellCommandValidator(root_dir=self.temp_dir)

        safe_commands = [
            "ls -la",
            "pwd",
            "echo 'Hello'",
            "cat file.txt",
            "grep pattern file.txt",
            "mkdir newdir",  # mkdir doesn't require absolute path
        ]

        for cmd in safe_commands:
            is_valid, error = validator.validate({"command": cmd})
            self.assertTrue(is_valid, f"Safe command should be allowed: {cmd}, error: {error}")

    # FileOperationValidator tests

    def test_file_validator_blocks_sensitive_paths(self):
        """Test that sensitive file paths are blocked"""
        validator = FileOperationValidator(root_dir=self.temp_dir)

        sensitive_paths = [
            "/home/user/.ssh/id_rsa",
            "/etc/passwd",
            "/home/user/.aws/credentials",
            "~/.gitconfig",
            "/home/user/.bashrc",
        ]

        for path in sensitive_paths:
            is_valid, error = validator.validate({"file_path": path})
            self.assertFalse(is_valid, f"Sensitive path should be blocked: {path}")
            self.assertIn("sensitive", error.lower())

    def test_file_validator_enforces_root_directory(self):
        """Test that file operations must be within root directory"""
        validator = FileOperationValidator(root_dir=self.temp_dir)

        # Outside root - should fail
        is_valid, error = validator.validate({"file_path": "/tmp/outside.txt"})
        self.assertFalse(is_valid)
        self.assertIn("outside", error.lower())

        # Within root - should pass
        is_valid, error = validator.validate({"file_path": str(self.test_file)})
        self.assertTrue(is_valid)

    # GitCommandValidator tests

    def test_git_validator_blocks_force_push(self):
        """Test that force push is blocked by default"""
        validator = GitCommandValidator(root_dir=self.temp_dir)

        force_commands = [
            "git push --force",
            "git push -f origin main",
            "git push origin main --force",
        ]

        for cmd in force_commands:
            is_valid, error = validator.validate({"command": cmd})
            self.assertFalse(is_valid, f"Force push should be blocked: {cmd}")
            self.assertIn("force push", error.lower())

    def test_git_validator_blocks_branch_deletion(self):
        """Test that branch deletion is blocked by default"""
        validator = GitCommandValidator(root_dir=self.temp_dir)

        delete_commands = [
            "git branch -d feature",
            "git branch -D feature",
            "git branch --delete feature",
            "git push origin --delete feature",
        ]

        for cmd in delete_commands:
            is_valid, error = validator.validate({"command": cmd})
            self.assertFalse(is_valid, f"Branch deletion should be blocked: {cmd}")
            self.assertIn("deletion", error.lower())

    def test_git_validator_allows_safe_operations(self):
        """Test that safe git operations are allowed"""
        validator = GitCommandValidator(root_dir=self.temp_dir)

        safe_commands = [
            "git status",
            "git add .",
            "git commit -m 'message'",
            "git push origin main",
            "git pull",
            "git branch new-feature",
        ]

        for cmd in safe_commands:
            is_valid, error = validator.validate({"command": cmd})
            self.assertTrue(is_valid, f"Safe git command should be allowed: {cmd}, error: {error}")

    def test_git_validator_with_permissions(self):
        """Test git validator with specific permissions"""
        # Allow force push and branch deletion
        validator = GitCommandValidator(
            root_dir=self.temp_dir,
            allow_force_push=True,
            allow_branch_deletion=True
        )

        commands = [
            "git push --force",
            "git branch -d feature",
        ]

        for cmd in commands:
            is_valid, error = validator.validate({"command": cmd})
            self.assertTrue(is_valid, f"Should be allowed with permissions: {cmd}")

    # ValidatorChain tests

    def test_validator_chain(self):
        """Test chaining multiple validators"""
        shell_validator = ShellCommandValidator(root_dir=self.temp_dir)
        git_validator = GitCommandValidator(root_dir=self.temp_dir)

        chain = ValidatorChain([shell_validator, git_validator])

        # Should fail shell validation (cd command)
        is_valid, error = chain.validate({"command": "cd /tmp"})
        self.assertFalse(is_valid)
        self.assertIn("ShellCommandValidator", error)

        # Should fail git validation (force push)
        is_valid, error = chain.validate({"command": "git push --force"})
        self.assertFalse(is_valid)
        self.assertIn("GitCommandValidator", error)

        # Should pass both
        is_valid, error = chain.validate({"command": "echo 'test'"})
        self.assertTrue(is_valid)

    # Integration with ToolsManager tests

    def test_tools_manager_with_validators(self):
        """Test ToolsManager integration with validators"""
        # Create a mock shell command tool
        class MockShellTool(Tool):
            def get_name(self) -> str:
                return "run_shell_command"

            def get_description(self) -> str:
                return "Execute shell command"

            def get_parameters(self):
                return [
                    Parameter(
                        name="command",
                        type="string",
                        description="Shell command to execute",
                        required=True
                    )
                ]

            async def execute(self, **kwargs):
                return {"output": "mock"}

        # Create ToolsManager with root directory
        manager = ToolsManager(root_dir=self.temp_dir)

        # Manually add the mock tool
        manager.tools["run_shell_command"] = MockShellTool()

        # Set up validators (normally done in _setup_default_validators)
        manager.add_validator("run_shell_command", ShellCommandValidator(self.temp_dir))

        # Test validation through ToolsManager
        # Should fail: cd command
        is_valid, error = manager.validate_tool_parameters(
            "run_shell_command",
            {"command": "cd /tmp"}
        )
        self.assertFalse(is_valid)
        self.assertIn("blocked", error.lower())

        # Should fail: rm with relative path
        is_valid, error = manager.validate_tool_parameters(
            "run_shell_command",
            {"command": "rm file.txt"}
        )
        self.assertFalse(is_valid)
        self.assertIn("absolute", error.lower())

        # Should pass: safe command
        is_valid, error = manager.validate_tool_parameters(
            "run_shell_command",
            {"command": "ls -la"}
        )
        self.assertTrue(is_valid)

    def test_response_validator_with_tool_validators(self):
        """Test ResponseValidator integration with tool validators"""
        # Create mock tool
        class MockShellTool(Tool):
            def get_name(self) -> str:
                return "run_shell_command"

            def get_description(self) -> str:
                return "Execute shell command"

            def get_parameters(self):
                return [
                    Parameter(
                        name="command",
                        type="string",
                        description="Shell command to execute",
                        required=True
                    )
                ]

            async def execute(self, **kwargs):
                return {"output": "mock"}

        # Create ToolsManager and add tool
        manager = ToolsManager(root_dir=self.temp_dir)
        manager.tools["run_shell_command"] = MockShellTool()
        manager.add_validator("run_shell_command", ShellCommandValidator(self.temp_dir))

        # Create ResponseValidator
        validator = ResponseValidator(manager, level=ValidationLevel.NORMAL)

        # Test with blocked command (cd)
        response = Response(
            text="Changing directory",
            tool_calls=[
                ToolCall(
                    function="run_shell_command",
                    parameters={"command": "cd /tmp"}
                )
            ]
        )

        result = validator.validate(response)
        self.assertFalse(result.is_valid)
        self.assertEqual(len(result.errors), 1)
        self.assertIn("blocked", result.errors[0].message.lower())

        # Test with safe command
        response = Response(
            text="Listing files",
            tool_calls=[
                ToolCall(
                    function="run_shell_command",
                    parameters={"command": "ls -la"}
                )
            ]
        )

        result = validator.validate(response)
        self.assertTrue(result.is_valid)
        self.assertEqual(len(result.errors), 0)


def run_tests(verbose=True):
    """Run all tool validator tests"""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestToolValidators)

    runner = unittest.TextTestRunner(verbosity=2 if verbose else 1)
    result = runner.run(suite)

    return result.wasSuccessful()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Test tool validators")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("-q", "--quiet", action="store_true", help="Minimal output")
    args = parser.parse_args()

    success = run_tests(verbose=not args.quiet)
    sys.exit(0 if success else 1)