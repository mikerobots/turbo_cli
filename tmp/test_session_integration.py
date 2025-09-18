#!/usr/bin/env python3
"""
Test script to verify session management integration.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from libs.session import (
    create_session,
    SessionBuilder,
    TodoStatus,
    quick_session
)

def test_basic_session():
    """Test basic session functionality."""
    print("Testing Basic Session Management...")

    # Create session
    session = create_session(
        max_context_tokens=100000,
        exit_on_error=True
    )

    print(f"✓ Created session: {session.session_id}")

    # Test TODOs
    todo1 = session.add_todo("Implement feature X")
    todo2 = session.add_todo("Write tests")
    print(f"✓ Added {len(session.get_todos())} todos")

    # Update status
    session.update_todo_status(todo1.id, TodoStatus.IN_PROGRESS)
    session.update_todo_status(todo2.id, TodoStatus.COMPLETED)

    summary = session.get_todo_summary()
    print(f"✓ TODO Summary: {summary}")

    # Test context tracking
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "Hello, how are you?"},
        {"role": "assistant", "content": "I'm doing well, thank you!"}
    ]

    session.update_context(messages)
    stats = session.get_context_stats()

    print(f"✓ Context usage: {stats.usage_percentage:.1f}%")
    print(f"✓ Token count: {stats.total_tokens:,}")
    print(f"✓ Should compact: {stats.should_compact}")

    # Test working directory
    original_dir = session.get_working_directory()
    print(f"✓ Current directory: {original_dir}")

    # Try changing to temp dir
    if session.change_directory("/tmp"):
        print(f"✓ Changed to: {session.get_working_directory()}")
        session.change_directory(original_dir)

    # Test tool tracking
    session.record_tool_call(
        "file_read",
        {"path": "test.txt"},
        "File contents here",
        success=True
    )

    session.record_tool_call(
        "file_write",
        {"path": "test2.txt", "content": "Hello"},
        None,
        success=False,
        error="Permission denied"
    )

    tool_summary = session.get_tool_summary()
    print(f"✓ Tool calls: {tool_summary}")

    # Get full summary
    full_summary = session.get_summary()
    print("\n📊 Full Session Summary:")
    print(f"  Session ID: {full_summary['session_id']}")
    print(f"  Working Dir: {full_summary['working_directory']}")
    print(f"  TODOs: {full_summary['todos']}")
    print(f"  Tools: {full_summary['tools']['total_calls']} calls")
    print(f"  Flags: exit_on_error={full_summary['flags']['exit_on_error']}")

    return True


def test_session_builder():
    """Test SessionBuilder pattern."""
    print("\nTesting SessionBuilder...")

    session = SessionBuilder() \
        .with_id("test_session_123") \
        .with_max_tokens(50000) \
        .with_exit_on_error() \
        .with_todo("Task 1") \
        .with_todo("Task 2") \
        .with_metadata("project", "test_project") \
        .build()

    print(f"✓ Built session: {session.session_id}")
    print(f"✓ Max tokens: {session.context.stats.max_tokens}")
    print(f"✓ Exit on error: {session.get_exit_on_error()}")
    print(f"✓ Initial todos: {len(session.get_todos())}")
    print(f"✓ Metadata: {session.state.get_metadata('project')}")

    return True


def test_quick_session():
    """Test quick session helper."""
    print("\nTesting Quick Session...")

    session = quick_session("quick_test")
    print(f"✓ Quick session: {session.session_id}")
    print(f"✓ Max tokens: {session.context.stats.max_tokens}")

    return True


if __name__ == "__main__":
    try:
        print("=" * 60)
        print("SESSION MANAGEMENT INTEGRATION TEST")
        print("=" * 60)

        # Run tests
        all_passed = True

        all_passed &= test_basic_session()
        all_passed &= test_session_builder()
        all_passed &= test_quick_session()

        print("\n" + "=" * 60)
        if all_passed:
            print("✅ ALL TESTS PASSED!")
        else:
            print("❌ Some tests failed")
            sys.exit(1)
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)