#!/usr/bin/env python3
"""
Test improved file operations and error handling in partial_cli
"""

import subprocess
import time
import json
from pathlib import Path

def run_test(command: str, description: str = "") -> bool:
    """Run a test command and check success"""
    print(f"\n{'='*60}")
    print(f"TEST: {description or command}")
    print('='*60)

    cmd = f'. venv/bin/activate && echo "{command}" | timeout 10 ./bin/partial_cli 2>&1'

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            cwd='/home/mike/cli',
            timeout=12
        )

        output = result.stdout
        print("OUTPUT PREVIEW:")
        lines = output.split('\n')
        for line in lines[:50]:  # Show first 50 lines
            if any(keyword in line for keyword in ['Executing:', 'Completed:', 'failed', 'error', 'Result:', 'AI>']):
                print(line)

        # Check for success indicators
        has_tool_call = '<tool_call>' in output
        executed = 'Executing:' in output
        completed = 'Completed:' in output or '✓' in output
        has_error = 'Tool failed:' in output or 'Tool timed out:' in output

        success = has_tool_call and executed and completed and not has_error

        print(f"\nRESULT:")
        print(f"  Tool call: {'✅' if has_tool_call else '❌'}")
        print(f"  Executed: {'✅' if executed else '❌'}")
        print(f"  Completed: {'✅' if completed else '❌'}")
        print(f"  Errors: {'❌ YES' if has_error else '✅ NO'}")
        print(f"  Overall: {'✅ SUCCESS' if success else '❌ FAILED'}")

        return success

    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        return False

def main():
    print("="*80)
    print("TESTING IMPROVED FILE OPERATIONS")
    print("="*80)

    tests = [
        # Test path resolution fixes
        ("Create tmp/test1.txt with content 'Path fix test'", "Relative tmp path"),
        ("Create /tmp/test2.txt with content 'Absolute tmp redirect'", "Absolute /tmp path"),
        ("Create /home/mike/cli/tmp/test3.txt with content 'Full path'", "Full absolute path"),

        # Test replace operations
        ("Replace 'Path' with 'Fixed' in tmp/test1.txt", "Replace with relative path"),
        ("Replace 'test' with 'working' in /home/mike/cli/tmp/test3.txt", "Replace with absolute path"),

        # Test error handling
        ("Read tmp/nonexistent_file.txt", "Non-existent file error"),
        ("Replace 'foo' with 'bar' in tmp/nonexistent.txt", "Replace in non-existent file"),
        ("Delete tmp/to_delete.txt", "Delete operation"),

        # Test timeout handling (simulate with very large operations)
        ("List all files in /", "Potential timeout test"),

        # Test write operations with special cases
        ("Create tmp/test with spaces.txt with content 'Spaces in filename'", "Filename with spaces"),
        ("Create tmp/test-with-dashes.txt with content 'Dashes work'", "Filename with dashes"),
        ("Create tmp/test_underscore.txt with content 'Underscores'", "Filename with underscores"),
    ]

    results = []
    for command, description in tests:
        success = run_test(command, description)
        results.append({
            'test': description,
            'command': command,
            'success': success
        })
        time.sleep(1)  # Small delay between tests

    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)

    total = len(results)
    successful = sum(1 for r in results if r['success'])

    print(f"\nTotal tests: {total}")
    print(f"Successful: {successful}/{total} ({successful*100//total if total else 0}%)")

    print("\nDetailed Results:")
    for r in results:
        status = "✅" if r['success'] else "❌"
        print(f"{status} {r['test']}")

    # Save report
    report_file = Path('/home/mike/cli/tmp/improved_file_ops_report.json')
    with open(report_file, 'w') as f:
        json.dump({
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'total': total,
            'successful': successful,
            'success_rate': successful*100//total if total else 0,
            'results': results
        }, f, indent=2)

    print(f"\nReport saved to: {report_file}")

    if successful / total >= 0.9:
        print("\n🎉 File operations are working excellently!")
    elif successful / total >= 0.7:
        print("\n✅ File operations are improved but need minor fixes")
    else:
        print("\n⚠️ File operations still need work")

if __name__ == "__main__":
    main()