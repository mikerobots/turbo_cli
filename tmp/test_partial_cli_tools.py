#!/usr/bin/env python3
"""
Test script for partial_cli tool calling experiments
"""

import subprocess
import time
import json
from pathlib import Path

def run_partial_cli_test(prompt, description=""):
    """Run a test with partial_cli and capture output"""
    print(f"\n{'='*60}")
    print(f"TEST: {description or prompt}")
    print('='*60)

    # Activate venv and run partial_cli with prompt
    cmd = f'source venv/bin/activate && echo "{prompt}" | timeout 10 ./bin/partial_cli'

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            cwd='/home/mike/cli',
            timeout=15
        )

        print("STDOUT:")
        print(result.stdout)
        if result.stderr:
            print("STDERR:")
            print(result.stderr)

        # Check for tool call patterns
        if '<tool_call>' in result.stdout:
            print("✅ Tool call detected")
        else:
            print("⚠️ No tool call detected")

        return result.stdout
    except subprocess.TimeoutExpired:
        print("❌ Command timed out")
        return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

def main():
    """Run comprehensive tests"""

    tests = [
        # Basic tool calls
        ("List the files in the current directory", "List directory"),
        ("Show me what's in the tmp folder", "List specific directory"),
        ("Read the config.json file", "Read file"),
        ("What's in config.json?", "Read file alternative phrasing"),

        # File operations
        ("Create a file called test.txt with content 'Hello World'", "Create file"),
        ("Read the test.txt file", "Read created file"),
        ("Replace 'Hello' with 'Hi' in test.txt", "Replace in file"),

        # Complex operations
        ("List all Python files in the tmp directory", "Glob pattern"),
        ("Show me the first 10 lines of config.json", "Read with limits"),
        ("Count the number of files in the libs directory", "Directory analysis"),

        # Edge cases
        ("Read a non-existent file called xyz123.txt", "Non-existent file"),
        ("List files in /etc/passwd", "Security boundary test"),
        ("Create a file with special characters: test'file.txt", "Special characters"),
    ]

    results = []
    for prompt, description in tests:
        output = run_partial_cli_test(prompt, description)
        results.append({
            'test': description,
            'prompt': prompt,
            'has_tool_call': '<tool_call>' in (output or ''),
            'success': output is not None
        })
        time.sleep(1)  # Small delay between tests

    # Summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)

    total = len(results)
    successful = sum(1 for r in results if r['success'])
    with_tools = sum(1 for r in results if r['has_tool_call'])

    print(f"Total tests: {total}")
    print(f"Successful: {successful}/{total} ({successful*100//total}%)")
    print(f"With tool calls: {with_tools}/{total} ({with_tools*100//total}%)")

    print("\nDetailed Results:")
    for r in results:
        status = "✅" if r['has_tool_call'] else "❌"
        print(f"{status} {r['test']}: Tool={'Yes' if r['has_tool_call'] else 'No'}")

if __name__ == "__main__":
    main()