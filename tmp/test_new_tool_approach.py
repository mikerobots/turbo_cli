#!/usr/bin/env python3
"""
Test the new approach of appending tools to user messages
"""

import subprocess
import time
import json
from pathlib import Path
from typing import Dict, List

def run_test(command: str) -> Dict:
    """Run a single test command"""
    cmd = f'. venv/bin/activate && echo "{command}" | timeout 8 ./bin/partial_cli 2>&1'

    start_time = time.time()
    try:
        result = subprocess.run(
            cmd,
            shell=True,
            capture_output=True,
            text=True,
            cwd='/home/mike/cli',
            timeout=10
        )
        duration = time.time() - start_time

        output = result.stdout
        success = result.returncode == 0
        has_tool = '<tool_call>' in output
        tool_count = output.count('<tool_call>')
        executed = 'Executing:' in output
        completed = '✓' in output or 'Completed:' in output
        has_error = 'ERROR>' in output or 'Tool failed:' in output

        return {
            'command': command,
            'success': success and has_tool and executed and completed and not has_error,
            'duration': round(duration, 2),
            'has_tool_call': has_tool,
            'tool_count': tool_count,
            'executed': executed,
            'completed': completed,
            'has_error': has_error
        }

    except subprocess.TimeoutExpired:
        return {
            'command': command,
            'success': False,
            'duration': 10,
            'has_tool_call': False,
            'tool_count': 0,
            'executed': False,
            'completed': False,
            'has_error': True,
            'note': 'TIMEOUT'
        }

def main():
    print("="*80)
    print("TESTING NEW APPROACH: TOOLS IN USER MESSAGE")
    print("="*80)
    print(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    test_suites = {
        'File Operations': [
            'List files in current directory',
            'Read the README.md file',
            'Create tmp/new_approach_test.txt with content "Testing new approach"',
            'Replace "new" with "improved" in tmp/new_approach_test.txt',
            'Delete tmp/old_file.txt'
        ],
        'Directory Operations': [
            'List files in the libs directory',
            'List Python files in app folder',
            'Count files in tmp directory',
            'Search for .py files in libs'
        ],
        'Shell Commands': [
            'Run the command: ls -la',
            'Execute: echo "Hello World"',
            'Run shell command: pwd',
            'Show current date with date command'
        ],
        'Complex Queries': [
            'Find all validator files in the project',
            'Count lines of code in Python files',
            'Search for TODO comments in the codebase'
        ],
        'Tool Variety': [
            'Calculate 10 + 20 * 3',
            'Save this memory: New approach is working',
            'What is 5 factorial?'
        ],
        'Error Handling': [
            'Read file /does/not/exist.txt',
            'List files in /root',
            'Create file with invalid name: test<>file.txt'
        ]
    }

    all_results = []
    suite_summaries = {}

    for suite_name, commands in test_suites.items():
        print(f"\n{suite_name}")
        print("-" * 40)

        suite_results = []
        for command in commands:
            print(f"Testing: {command[:50]}...", end=" ")
            result = run_test(command)
            suite_results.append(result)
            all_results.append(result)

            # Quick status
            if result.get('note') == 'TIMEOUT':
                print("⏱️ TIMEOUT")
            elif result['success']:
                print(f"✅ SUCCESS ({result['tool_count']} tools, {result['duration']}s)")
            elif result['has_tool_call'] and not result['completed']:
                print(f"⚠️ PARTIAL ({result['tool_count']} tools)")
            elif not result['has_tool_call']:
                print("❌ NO TOOL")
            else:
                print("❓ UNKNOWN")

            time.sleep(0.5)  # Small delay between tests

        # Suite summary
        suite_success = sum(1 for r in suite_results if r['success'])
        suite_total = len(suite_results)
        suite_summaries[suite_name] = {
            'total': suite_total,
            'success': suite_success,
            'rate': round(suite_success / suite_total * 100, 1)
        }

    # Overall summary
    print("\n" + "="*80)
    print("SUMMARY: NEW APPROACH (TOOLS IN USER MESSAGE)")
    print("="*80)

    total_tests = len(all_results)
    successful = sum(1 for r in all_results if r['success'])
    partial = sum(1 for r in all_results if r['has_tool_call'] and not r['completed'])
    no_tool = sum(1 for r in all_results if not r['has_tool_call'])
    timeouts = sum(1 for r in all_results if r.get('note') == 'TIMEOUT')

    print(f"\nOverall Results:")
    print(f"  Total Tests: {total_tests}")
    print(f"  Successful: {successful} ({successful*100//total_tests}%)")
    print(f"  Partial Success: {partial} ({partial*100//total_tests}%)")
    print(f"  No Tool Call: {no_tool} ({no_tool*100//total_tests}%)")
    print(f"  Timeouts: {timeouts}")

    print(f"\nBy Category:")
    for suite_name, summary in suite_summaries.items():
        status = "✅" if summary['rate'] >= 80 else "⚠️" if summary['rate'] >= 60 else "❌"
        print(f"  {status} {suite_name}: {summary['success']}/{summary['total']} ({summary['rate']}%)")

    # Performance metrics
    valid_durations = [r['duration'] for r in all_results if r.get('note') != 'TIMEOUT']
    if valid_durations:
        avg_duration = sum(valid_durations) / len(valid_durations)
        print(f"\nPerformance:")
        print(f"  Average Response Time: {avg_duration:.2f}s")
        print(f"  Fastest: {min(valid_durations):.2f}s")
        print(f"  Slowest: {max(valid_durations):.2f}s")

    # Compare with previous approach
    print(f"\n" + "="*80)
    print("COMPARISON WITH PREVIOUS APPROACH")
    print("="*80)

    print("\nPrevious approach (tools in system prompt):")
    print("  - Overall success: ~81% (from earlier tests)")
    print("  - Context usage: Higher (tools always in context)")
    print("  - Maintenance: Tools duplicated in every turn")

    current_success_rate = successful * 100 // total_tests if total_tests else 0
    print(f"\nNew approach (tools in user message):")
    print(f"  - Overall success: {current_success_rate}%")
    print("  - Context usage: Lower (tools only in active message)")
    print("  - Maintenance: Tools added dynamically to last message")

    if current_success_rate >= 81:
        print("\n🎉 NEW APPROACH IS BETTER OR EQUAL!")
    elif current_success_rate >= 75:
        print("\n✅ NEW APPROACH IS COMPARABLE")
    else:
        print("\n⚠️ NEW APPROACH NEEDS TUNING")

    # Save report
    report_file = Path('/home/mike/cli/tmp/new_approach_report.json')
    with open(report_file, 'w') as f:
        json.dump({
            'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
            'approach': 'tools_in_user_message',
            'summary': {
                'total': total_tests,
                'successful': successful,
                'partial': partial,
                'no_tool': no_tool,
                'timeouts': timeouts,
                'success_rate': current_success_rate
            },
            'by_category': suite_summaries,
            'detailed_results': all_results
        }, f, indent=2)

    print(f"\nReport saved to: {report_file}")

if __name__ == "__main__":
    main()