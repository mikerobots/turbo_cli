#!/usr/bin/env python3
"""
Final test of file operations and error handling fixes
"""

import subprocess
import time
import json
from pathlib import Path

def test_command(command: str, expect_success: bool = True) -> dict:
    """Test a single command"""
    cmd = f'. venv/bin/activate && echo "{command}" | timeout 10 ./bin/partial_cli 2>&1'

    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=True,
        text=True,
        cwd='/home/mike/cli',
        timeout=12
    )

    output = result.stdout

    # Check markers
    has_tool_call = '<tool_call>' in output
    executed = 'Executing:' in output
    completed = 'Completed:' in output or '✓' in output
    has_error = 'Tool failed:' in output or 'error' in output.lower()

    success = has_tool_call and executed and completed and not (has_error and expect_success)

    return {
        'command': command,
        'success': success,
        'has_tool_call': has_tool_call,
        'executed': executed,
        'completed': completed,
        'has_error': has_error,
        'output_sample': output[:200] if len(output) > 200 else output
    }

def main():
    print("="*80)
    print("FINAL COMPREHENSIVE TEST OF PARTIAL_CLI FIXES")
    print("="*80)
    print()

    test_cases = [
        # Working operations (baseline)
        ("List files in current directory", True),
        ("Read config.json", True),
        ("Run command: echo test", True),

        # File creation with different paths
        ("Create a file at /home/mike/cli/tmp/absolute_test.txt with 'absolute path'", True),
        ("Create file tmp/relative_test.txt containing 'relative path'", True),
        ("Write 'test content' to tmp/write_test.txt", True),

        # Replace operations
        ("Create /home/mike/cli/tmp/replace_test.txt with 'original content'", True),
        ("Replace 'original' with 'modified' in /home/mike/cli/tmp/replace_test.txt", True),

        # Error cases
        ("Read file that doesn't exist: tmp/no_such_file.txt", False),
        ("Replace text in non-existent file tmp/missing.txt", False),

        # Complex operations
        ("Find all Python files in libs/tools", True),
        ("Calculate 50 * 20 + 10", True),
        ("Save memory: Testing is complete", True),
    ]

    results = []
    for command, expect_success in test_cases:
        print(f"\nTesting: {command[:60]}...")
        result = test_command(command, expect_success)
        results.append(result)

        # Quick status
        if result['success']:
            print(f"  ✅ SUCCESS - Tool executed: {result['executed']}, Completed: {result['completed']}")
        else:
            print(f"  ❌ FAILED - Tool call: {result['has_tool_call']}, Executed: {result['executed']}, Error: {result['has_error']}")

        time.sleep(0.5)

    # Summary
    print("\n" + "="*80)
    print("FINAL RESULTS")
    print("="*80)

    total = len(results)
    successful = sum(1 for r in results if r['success'])

    print(f"\nOverall Success Rate: {successful}/{total} ({successful*100//total}%)")

    print("\nBy Category:")
    # Group results
    baseline = results[:3]
    file_ops = results[3:6]
    replace_ops = results[6:8]
    error_cases = results[8:10]
    complex_ops = results[10:]

    categories = [
        ("Baseline Operations", baseline),
        ("File Creation", file_ops),
        ("Replace Operations", replace_ops),
        ("Error Handling", error_cases),
        ("Complex Operations", complex_ops)
    ]

    for cat_name, cat_results in categories:
        cat_success = sum(1 for r in cat_results if r['success'])
        cat_total = len(cat_results)
        print(f"  {cat_name}: {cat_success}/{cat_total} ({cat_success*100//cat_total if cat_total else 0}%)")

    # Detailed failures
    failures = [r for r in results if not r['success']]
    if failures:
        print("\nFailed Tests:")
        for f in failures:
            print(f"  ❌ {f['command'][:60]}...")
            print(f"     Tool call: {f['has_tool_call']}, Executed: {f['executed']}, Error: {f['has_error']}")

    # Save report
    report = {
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'total_tests': total,
        'successful': successful,
        'success_rate': successful*100//total if total else 0,
        'categories': {
            cat_name: {
                'success': sum(1 for r in cat_results if r['success']),
                'total': len(cat_results)
            }
            for cat_name, cat_results in categories
        },
        'detailed_results': results
    }

    report_file = Path('/home/mike/cli/tmp/final_fixes_report.json')
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)

    print(f"\nDetailed report saved to: {report_file}")

    # Final verdict
    if successful / total >= 0.9:
        print("\n🎉 EXCELLENT: Error handling and file operations are working great!")
    elif successful / total >= 0.75:
        print("\n✅ GOOD: Most operations work correctly")
    elif successful / total >= 0.6:
        print("\n⚠️ FAIR: Significant improvements made but more work needed")
    else:
        print("\n❌ POOR: Major issues remain")

if __name__ == "__main__":
    main()