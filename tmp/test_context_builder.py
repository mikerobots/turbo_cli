#!/usr/bin/env python3
"""
Test the system prompt context builder.
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.system_prompt import (
    ContextBuilder,
    StandardContext,
    create_context,
    compile_with_context,
)
from libs.system_prompt.base.context_builder import ContextBuilder as CB


def test_context_builder():
    """Test ContextBuilder functionality."""
    print("Testing ContextBuilder:")
    print("-" * 50)

    builder = ContextBuilder()

    # Add temporal context
    builder.add_temporal_context()

    # Add environment context
    builder.add_environment_context(
        working_directory="/home/user/project",
        include_platform=True
    )

    # Add custom section
    builder.add_custom_section(
        "Project Details",
        "- Name: TestApp\n- Version: 1.0.0\n- Language: Python"
    )

    context = builder.build()
    print(context)
    print()


def test_standard_contexts():
    """Test standard context presets."""
    print("Testing Standard Context Presets:")
    print("-" * 50)

    # Minimal context
    print("MINIMAL:")
    print(StandardContext.minimal("/home/user/app"))
    print()

    # Standard context
    print("STANDARD:")
    print(StandardContext.standard(
        working_directory="/home/user/app",
        session_id="abc123"
    ))
    print()

    # Coding context
    print("CODING:")
    print(StandardContext.for_coding(
        working_directory="/home/user/app",
        project_info={
            "Name": "MyProject",
            "Type": "Python Web Application",
            "Framework": "FastAPI"
        }
    ))
    print()


def test_create_context_function():
    """Test the create_context convenience function."""
    print("Testing create_context() function:")
    print("-" * 50)

    # Standard preset
    context = create_context(
        "standard",
        working_directory="/home/user/project"
    )
    print("Standard preset:")
    print(context)
    print()

    # Coding preset with project info
    context = create_context(
        "coding",
        working_directory="/home/user/myapp",
        project_info={
            "name": "TestApp",
            "version": "2.0.0"
        }
    )
    print("Coding preset with project info:")
    print(context)
    print()


def test_compile_with_context():
    """Test compile_with_context function."""
    print("Testing compile_with_context():")
    print("-" * 50)

    # Create a mock tools manager
    class MockToolsManager:
        def list_tools(self):
            return ["file_read", "file_write"]

        def get_tool_definition(self, tool_name):
            return {
                "name": tool_name,
                "description": f"Mock {tool_name} tool"
            }

    # Test compilation with context (no actual tools)
    prompt = compile_with_context(
        system_prompt="You are a helpful coding assistant.",
        context_preset='coding',
        context_kwargs={
            'working_directory': '/home/user/project',
            'project_info': {
                'name': 'TestProject',
                'type': 'CLI Application'
            }
        },
        include_tools=False  # Don't include tools for this test
    )

    print("Compiled prompt with context:")
    print(prompt[:500] + "..." if len(prompt) > 500 else prompt)
    print()


def test_context_in_full_cli():
    """Show how context would look in full_cli."""
    print("Testing context as used in full_cli:")
    print("-" * 50)

    # Simulate what full_cli does
    import os
    from datetime import datetime

    builder = ContextBuilder()
    builder.add_temporal_context()
    builder.add_environment_context(
        working_directory=os.getcwd()
    )

    context = builder.build()
    print("Context that would be added to system prompt:")
    print(context)
    print()


def main():
    """Run all tests."""
    print("=" * 60)
    print("System Prompt Context Builder Test Suite")
    print("=" * 60)
    print()

    test_context_builder()
    test_standard_contexts()
    test_create_context_function()
    test_compile_with_context()
    test_context_in_full_cli()

    print("=" * 60)
    print("All tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()