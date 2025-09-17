#!/usr/bin/env python3
"""
Final comprehensive report on partial_cli tool calling robustness
"""

import subprocess
import json
import time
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
        has_error = 'traceback' in output.lower() or 'error:' in output.lower()

        # Check for specific tool execution
        executed = 'Executing:' in output
        completed = '✓' in output or 'Completed:' in output

        return {
            'command': command,
            'success': success,
            'duration': round(duration, 2),
            'has_tool_call': has_tool,
            'tool_count': tool_count,
            'executed': executed,
            'completed': completed,
            'has_error': has_error,
            'output_length': len(output)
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
            'output_length': 0,
            'note': 'TIMEOUT'
        }
    except Exception as e:
        return {
            'command': command,
            'success': False,
            'duration': 0,
            'has_tool_call': False,
            'tool_count': 0,
            'executed': False,
            'completed': False,
            'has_error': True,
            'output_length': 0,
            'note': str(e)
        }

def main():
    print("="*80)
    print("PARTIAL CLI TOOL CALLING - FINAL REPORT")
    print("="*80)
    print(f"Date: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # Define test categories
    test_suites = {
        'File Operations': [
            'List files in current directory',
            'Read the README.md file',
            'Create tmp/test_report.txt with content "Test successful"',
            'Replace "Test" with "Report" in tmp/test_report.txt',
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
            'Save this memory: Testing is important',
            'Fetch content from example.com'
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
            elif result['has_tool_call'] and result['completed']:
                print(f"✅ SUCCESS ({result['tool_count']} tools)")
            elif result['has_tool_call'] and not result['completed']:
                print(f"⚠️ PARTIAL ({result['tool_count']} tools)")
            elif not result['has_tool_call']:
                print("❌ NO TOOL")
            else:
                print("❓ UNKNOWN")

            time.sleep(0.5)  # Small delay between tests

        # Suite summary
        suite_success = sum(1 for r in suite_results if r['has_tool_call'] and r['completed'])
        suite_total = len(suite_results)
        suite_summaries[suite_name] = {
            'total': suite_total,
            'success': suite_success,
            'rate': round(suite_success / suite_total * 100, 1)
        }

    # Overall summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)

    total_tests = len(all_results)
    successful = sum(1 for r in all_results if r['has_tool_call'] and r['completed'])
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
        print(f"  {suite_name}: {summary['success']}/{summary['total']} ({summary['rate']}%)")

    # Performance metrics
    valid_durations = [r['duration'] for r in all_results if r.get('note') != 'TIMEOUT']
    if valid_durations:
        avg_duration = sum(valid_durations) / len(valid_durations)
        print(f"\nPerformance:")
        print(f"  Average Response Time: {avg_duration:.2f}s")
        print(f"  Fastest: {min(valid_durations):.2f}s")
        print(f"  Slowest: {max(valid_durations):.2f}s")

    # Key findings
    print(f"\nKey Findings:")

    findings = []

    if successful / total_tests >= 0.8:
        findings.append("✅ Tool calling is working robustly (>80% success)")
    elif successful / total_tests >= 0.6:
        findings.append("⚠️ Tool calling needs improvement (60-80% success)")
    else:
        findings.append("❌ Tool calling has significant issues (<60% success)")

    if timeouts > 0:
        findings.append(f"⚠️ {timeouts} tests timed out - performance issue")

    if no_tool > total_tests * 0.2:
        findings.append("⚠️ High rate of missing tool calls - prompt/parsing issue")

    # Check specific categories
    for suite_name, summary in suite_summaries.items():
        if summary['rate'] < 50:
            findings.append(f"❌ {suite_name} has low success rate ({summary['rate']}%)")
        elif summary['rate'] == 100:
            findings.append(f"✅ {suite_name} working perfectly")

    for finding in findings:
        print(f"  • {finding}")

    # Save detailed report
    report_file = Path('/home/mike/cli/tmp/partial_cli_final_report.json')
    report_data = {
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'summary': {
            'total_tests': total_tests,
            'successful': successful,
            'partial': partial,
            'no_tool': no_tool,
            'timeouts': timeouts,
            'success_rate': round(successful / total_tests * 100, 1)
        },
        'by_category': suite_summaries,
        'findings': findings,
        'detailed_results': all_results
    }

    with open(report_file, 'w') as f:
        json.dump(report_data, f, indent=2)

    print(f"\nDetailed report saved to: {report_file}")

    # Final verdict
    print("\n" + "="*80)
    if successful / total_tests >= 0.8:
        print("🎉 VERDICT: partial_cli tool calling is PRODUCTION READY")
    elif successful / total_tests >= 0.6:
        print("⚠️ VERDICT: partial_cli tool calling is FUNCTIONAL but needs optimization")
    else:
        print("❌ VERDICT: partial_cli tool calling needs significant improvements")
    print("="*80)

if __name__ == "__main__":
    main()