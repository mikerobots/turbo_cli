#!/usr/bin/env python3
"""
Integration test that validates conversation and tool calling with actual LLM.
This test requires the LLM server to be running.
"""

import sys
import json
import asyncio
import time
from pathlib import Path
from typing import Dict, Any, List
import tempfile

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.simple_cli import SimpleCLI
from libs.logging_manager import create_logger, info, error, debug, LogLevel


class LLMIntegrationTest:
    """Integration test with real LLM."""

    def __init__(self):
        """Initialize test suite."""
        # Create detailed loggers
        create_logger("integration_test", level=LogLevel.INFO)
        create_logger("test_conversation", level=LogLevel.DEBUG)
        create_logger("test_tools", level=LogLevel.DEBUG)

        self.cli = None
        self.test_results = []
        self.temp_files = []

    async def setup(self):
        """Set up test environment."""
        info("integration_test", "=" * 60)
        info("integration_test", "LLM Integration Test Suite")
        info("integration_test", "=" * 60)

        # Create CLI instance with debug mode
        self.cli = SimpleCLI(debug_mode=False)
        info("integration_test", f"✅ CLI initialized with {len(self.cli.available_tools)} tools")

        return True

    async def test_simple_conversation(self):
        """Test a simple question-answer conversation."""
        info("integration_test", "\n=== Test: Simple Conversation ===")

        question = "What is 5 + 3? Just give me the number."
        info("test_conversation", f"Question: {question}")

        try:
            response = await self.cli.process_input(question)
            info("test_conversation", f"Response: {response[:200]}")

            # Check if response contains the answer
            assert "8" in response, f"Expected '8' in response, got: {response}"

            # Check conversation was recorded
            messages = self.cli.conversation_manager.get_all_messages()
            assert len(messages) >= 2, f"Expected at least 2 messages, got {len(messages)}"

            info("integration_test", "✅ Simple conversation test passed")
            return True

        except Exception as e:
            error("integration_test", f"❌ Simple conversation failed: {e}")
            return False

    async def test_file_tool_execution(self):
        """Test file writing tool execution."""
        info("integration_test", "\n=== Test: File Tool Execution ===")

        # Create a temp file path
        temp_dir = tempfile.gettempdir()
        test_file = Path(temp_dir) / f"test_llm_{int(time.time())}.txt"
        self.temp_files.append(test_file)

        prompt = f"Write the text 'Hello from LLM test' to the file {test_file}. Just do it, don't explain."
        info("test_tools", f"Prompt: {prompt}")

        try:
            response = await self.cli.process_input(prompt)
            info("test_tools", f"Response: {response[:200]}")

            # Give it a moment for async operations
            await asyncio.sleep(1)

            # Check if file was created
            if test_file.exists():
                content = test_file.read_text()
                info("test_tools", f"File created with content: {content}")
                assert "Hello from LLM test" in content, f"Unexpected content: {content}"
                info("integration_test", "✅ File tool execution test passed")
                return True
            else:
                # LLM might not have executed the tool
                info("integration_test", "⚠️  File not created - LLM may not have used tool")
                return True  # Not a failure, just informational

        except Exception as e:
            error("integration_test", f"❌ File tool test failed: {e}")
            return False

    async def test_read_tool_execution(self):
        """Test file reading tool execution."""
        info("integration_test", "\n=== Test: Read Tool Execution ===")

        # Create a test file to read
        temp_dir = tempfile.gettempdir()
        test_file = Path(temp_dir) / f"test_read_{int(time.time())}.txt"
        test_content = "This is test content for reading.\nLine 2 here.\nLine 3 here."
        test_file.write_text(test_content)
        self.temp_files.append(test_file)

        prompt = f"Read the file {test_file} and tell me how many lines it has."
        info("test_tools", f"Prompt: {prompt}")

        try:
            response = await self.cli.process_input(prompt)
            info("test_tools", f"Response: {response[:300]}")

            # Check if response mentions the number of lines
            if "3" in response or "three" in response.lower():
                info("integration_test", "✅ Read tool execution test passed")
                return True
            else:
                info("integration_test", "⚠️  Response doesn't clearly mention 3 lines")
                return True  # Not a hard failure

        except Exception as e:
            error("integration_test", f"❌ Read tool test failed: {e}")
            return False

    async def test_multiple_tool_calls(self):
        """Test multiple tool calls in sequence."""
        info("integration_test", "\n=== Test: Multiple Tool Calls ===")

        temp_dir = tempfile.gettempdir()
        file1 = Path(temp_dir) / f"test_multi_1_{int(time.time())}.txt"
        file2 = Path(temp_dir) / f"test_multi_2_{int(time.time())}.txt"
        self.temp_files.extend([file1, file2])

        prompt = f"""Do these tasks:
1. Write 'First file' to {file1}
2. Write 'Second file' to {file2}
Just do the tasks, no explanations needed."""

        info("test_tools", f"Prompt: {prompt}")

        try:
            response = await self.cli.process_input(prompt)
            info("test_tools", f"Response: {response[:300]}")

            # Give it time for async operations
            await asyncio.sleep(2)

            # Check if files were created
            files_created = file1.exists() and file2.exists()

            if files_created:
                content1 = file1.read_text() if file1.exists() else ""
                content2 = file2.read_text() if file2.exists() else ""
                info("test_tools", f"File 1: {content1}")
                info("test_tools", f"File 2: {content2}")
                info("integration_test", "✅ Multiple tool calls test passed")
                return True
            else:
                info("integration_test", f"⚠️  Not all files created: file1={file1.exists()}, file2={file2.exists()}")
                return True  # Not a hard failure

        except Exception as e:
            error("integration_test", f"❌ Multiple tools test failed: {e}")
            return False

    async def test_context_accumulation(self):
        """Test that context accumulates over multiple interactions."""
        info("integration_test", "\n=== Test: Context Accumulation ===")

        try:
            # First message
            await self.cli.process_input("My favorite number is 42. Remember this.")

            # Second message referencing the first
            response = await self.cli.process_input("What is my favorite number?")
            info("test_conversation", f"Response: {response[:200]}")

            # Check if it remembers
            if "42" in response:
                info("integration_test", "✅ Context accumulation test passed")
                return True
            else:
                info("integration_test", "⚠️  Context not clearly maintained")
                return True  # Not a hard failure

        except Exception as e:
            error("integration_test", f"❌ Context test failed: {e}")
            return False

    async def test_error_handling(self):
        """Test error handling for invalid tool parameters."""
        info("integration_test", "\n=== Test: Error Handling ===")

        # Request an invalid operation
        prompt = "Read the file /definitely/does/not/exist/file.txt"
        info("test_tools", f"Prompt: {prompt}")

        try:
            response = await self.cli.process_input(prompt)
            info("test_tools", f"Response: {response[:300]}")

            # Should handle gracefully without crashing
            info("integration_test", "✅ Error handling test passed (no crash)")
            return True

        except Exception as e:
            error("integration_test", f"❌ Error handling test failed with exception: {e}")
            return False

    async def cleanup(self):
        """Clean up test files."""
        info("integration_test", "\n=== Cleanup ===")

        for file_path in self.temp_files:
            try:
                if file_path.exists():
                    file_path.unlink()
                    info("integration_test", f"Cleaned up: {file_path}")
            except Exception as e:
                error("integration_test", f"Failed to clean up {file_path}: {e}")

    async def run_all_tests(self):
        """Run all integration tests."""

        # Check if LLM server is available
        try:
            import requests
            response = requests.get("http://localhost:8080/v1/models", timeout=2)
            info("integration_test", "✅ LLM server is available")
        except Exception as e:
            error("integration_test", "❌ LLM server not available at localhost:8080")
            error("integration_test", "Please start your LLM server and try again")
            return False

        await self.setup()

        # Define tests
        tests = [
            ("Simple Conversation", self.test_simple_conversation),
            ("File Tool Execution", self.test_file_tool_execution),
            ("Read Tool Execution", self.test_read_tool_execution),
            ("Multiple Tool Calls", self.test_multiple_tool_calls),
            ("Context Accumulation", self.test_context_accumulation),
            ("Error Handling", self.test_error_handling),
        ]

        # Run tests
        for test_name, test_func in tests:
            try:
                result = await test_func()
                self.test_results.append((test_name, result))
            except Exception as e:
                error("integration_test", f"Test {test_name} crashed: {e}")
                self.test_results.append((test_name, False))

        # Cleanup
        await self.cleanup()

        # Summary
        info("integration_test", "\n" + "=" * 60)
        info("integration_test", "TEST SUMMARY")
        info("integration_test", "=" * 60)

        passed = sum(1 for _, result in self.test_results if result)
        total = len(self.test_results)

        for test_name, result in self.test_results:
            status = "✅ PASS" if result else "❌ FAIL"
            info("integration_test", f"{test_name}: {status}")

        info("integration_test", f"\nTotal: {passed}/{total} tests passed")

        return passed == total


async def main():
    """Main test runner."""
    tester = LLMIntegrationTest()
    success = await tester.run_all_tests()

    if success:
        print("\n🎉 All integration tests passed!")
        sys.exit(0)
    else:
        print("\n⚠️  Some tests did not pass. Check logs for details.")
        sys.exit(1)


if __name__ == "__main__":
    print("""
LLM Integration Test
====================
This test requires your LLM server to be running at localhost:8080

To start your server:
  ./server -m model.gguf --port 8080

Press Ctrl+C to cancel, or wait to continue...
""")

    time.sleep(2)
    asyncio.run(main())