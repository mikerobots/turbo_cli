#!/usr/bin/env python3
"""
Interactive test script for partial_cli
"""

import subprocess
import sys
import time
import select
from pathlib import Path

def run_interactive_test(prompts, description="Test"):
    """Run an interactive test with multiple prompts"""
    print(f"\n{'='*60}")
    print(f"TEST: {description}")
    print('='*60)

    # Start partial_cli as a subprocess
    proc = subprocess.Popen(
        ['. venv/bin/activate && exec ./bin/partial_cli'],
        shell=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        cwd='/home/mike/cli'
    )

    outputs = []

    try:
        # Read initial output
        time.sleep(1)
        while True:
            ready = select.select([proc.stdout], [], [], 0.1)[0]
            if not ready:
                break
            line = proc.stdout.readline()
            if line:
                print(line, end='')
                outputs.append(line)

        # Send each prompt
        for prompt in prompts:
            print(f"\n>>> Sending: {prompt}")
            proc.stdin.write(prompt + '\n')
            proc.stdin.flush()

            # Read response
            time.sleep(2)  # Give time for response
            while True:
                ready = select.select([proc.stdout], [], [], 0.5)[0]
                if not ready:
                    break
                line = proc.stdout.readline()
                if line:
                    print(line, end='')
                    outputs.append(line)

                    # Check for tool calls
                    if '<tool_call>' in line:
                        print("\n✅ TOOL CALL DETECTED!")

        # Exit cleanly
        proc.stdin.write('/exit\n')
        proc.stdin.flush()
        time.sleep(0.5)

        proc.terminate()
        proc.wait(timeout=2)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        proc.terminate()

    return ''.join(outputs)

def main():
    """Run comprehensive interactive tests"""

    # Test 1: Basic file operations
    print("\n" + "="*80)
    print("TEST SUITE: PARTIAL_CLI TOOL CALLING")
    print("="*80)

    test_cases = [
        {
            'name': 'File Reading',
            'prompts': [
                'Read the config.json file',
                'What temperature is set in the config?'
            ]
        },
        {
            'name': 'Directory Listing',
            'prompts': [
                'List files in the tmp directory',
                'How many Python files are in tmp?'
            ]
        },
        {
            'name': 'File Creation and Modification',
            'prompts': [
                'Create a file called tmp/test_file.txt with content "Initial content"',
                'Read tmp/test_file.txt',
                'Replace "Initial" with "Modified" in tmp/test_file.txt',
                'Read tmp/test_file.txt again'
            ]
        },
        {
            'name': 'Complex Query',
            'prompts': [
                'Find all Python files in the libs directory',
                'Count how many validator files exist'
            ]
        },
        {
            'name': 'Error Handling',
            'prompts': [
                'Read a file that does not exist: tmp/nonexistent.txt',
                'List files in /etc/shadow'  # Should be blocked
            ]
        }
    ]

    for test_case in test_cases:
        output = run_interactive_test(
            test_case['prompts'],
            test_case['name']
        )

        # Analyze output
        tool_count = output.count('<tool_call>')
        print(f"\n📊 Result: {tool_count} tool calls detected")

if __name__ == "__main__":
    main()