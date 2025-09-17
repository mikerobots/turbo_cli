#!/usr/bin/env python3
"""
Comprehensive test to determine which tool call format the LLM prefers.
Tests both JSON and XML formats with direct ChatML tags.
Runs 100 iterations to get statistical distribution.
"""

import sys
import json
import time
import requests
from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime
import re

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.config_manager import load_config
from libs.response_parser import parse_response


class ToolFormatTester:
    """Test tool call format preferences of the LLM."""

    def __init__(self):
        """Initialize the tester with config."""
        self.config = load_config()
        llm_config = self.config.get("llm_server", {})

        self.host = llm_config.get("host", "localhost")
        self.port = llm_config.get("port", 8080)
        self.endpoint = llm_config.get("endpoint", "/v1/chat/completions")
        self.temperature = 0.3  # Lower temperature for more consistent responses

        self.base_url = f"http://{self.host}:{self.port}{self.endpoint}"

        # Statistics tracking
        self.stats = {
            'json_format': {'success': 0, 'failed': 0, 'examples': []},
            'xml_format': {'success': 0, 'failed': 0, 'examples': []},
            'both_formats': {'success': 0, 'failed': 0, 'examples': []},
            'no_tool_call': 0,
            'errors': []
        }

    def create_json_format_prompt(self) -> str:
        """Create a prompt that instructs JSON format tool calls."""
        prompt = """<|im_start|>system
You are a helpful AI assistant with access to tools.

## Tool Usage Instructions (JSON Format)

When you need to use a tool, use this EXACT format:

<tool_call>
{"function": "run_shell_command", "parameters": {"command": "ls"}}
</tool_call>

Available tools:
- run_shell_command: Execute shell commands. Parameters: {"command": "string"}

IMPORTANT: You MUST use the JSON format shown above for tool calls.
<|im_end|>
<|im_start|>user
Please run the ls command to list files in the current directory.
<|im_end|>
<|im_start|>assistant
"""
        return prompt

    def create_xml_format_prompt(self) -> str:
        """Create a prompt that instructs XML format tool calls."""
        prompt = """<|im_start|>system
You are a helpful AI assistant with access to tools.

## Tool Usage Instructions (XML Format)

When you need to use a tool, use this EXACT format:

<tool_call>
<function=run_shell_command>
<parameter=command>ls</parameter>
</function>
</tool_call>

Available tools:
- run_shell_command: Execute shell commands. Parameters: command (string)

IMPORTANT: You MUST use the XML format shown above for tool calls.
<|im_end|>
<|im_start|>user
Please run the ls command to list files in the current directory.
<|im_end|>
<|im_start|>assistant
"""
        return prompt

    def create_both_formats_prompt(self) -> str:
        """Create a prompt that shows both formats."""
        prompt = """<|im_start|>system
You are a helpful AI assistant with access to tools.

## Tool Usage Instructions

When you need to use a tool, you can use EITHER of these formats:

Format 1 (JSON):
<tool_call>
{"function": "run_shell_command", "parameters": {"command": "ls"}}
</tool_call>

Format 2 (XML):
<tool_call>
<function=run_shell_command>
<parameter=command>ls</parameter>
</function>
</tool_call>

Available tools:
- run_shell_command: Execute shell commands. Parameters: command (string)

Choose whichever format you prefer.
<|im_end|>
<|im_start|>user
Please run the ls command to list files in the current directory.
<|im_end|>
<|im_start|>assistant
"""
        return prompt

    def send_request(self, prompt: str) -> str:
        """Send a request to the LLM and get the response."""
        try:
            # Use the raw prompt endpoint for direct ChatML
            raw_url = f"http://{self.host}:{self.port}/v1/completions"

            payload = {
                "prompt": prompt,
                "max_tokens": 500,
                "temperature": self.temperature,
                "stop": ["<|im_end|>", "<|im_start|>"],
                "stream": False
            }

            response = requests.post(raw_url, json=payload, timeout=10)
            response.raise_for_status()

            result = response.json()
            return result.get("choices", [{}])[0].get("text", "")

        except Exception as e:
            self.stats['errors'].append(str(e))
            return ""

    def analyze_response(self, response: str) -> Tuple[str, bool, str]:
        """
        Analyze the response to determine format used.

        Returns:
            (format_type, success, tool_call_content)
        """
        # Handle missing opening tag (common with XML format)
        if '</tool_call>' in response and '<tool_call>' not in response:
            response = '<tool_call>\n' + response

        if not response or '<tool_call>' not in response:
            # Also check for XML format without wrapper tags
            if '<function=' in response and '</function>' in response:
                # Extract the function block as if it had tool_call tags
                func_match = re.search(r'(<function=.*?</function>)', response, re.DOTALL)
                if func_match:
                    content = func_match.group(1).strip()
                    # Check if it's valid XML format
                    if '<function=run_shell_command>' in content and '<parameter=command>ls</parameter>' in content:
                        return ('xml', True, content)
                    return ('xml', False, content)
            return ('none', False, '')

        # Extract tool call content
        tool_call_match = re.search(r'<tool_call>(.*?)</tool_call>', response, re.DOTALL)
        if not tool_call_match:
            return ('none', False, '')

        content = tool_call_match.group(1).strip()

        # Check for JSON format
        if content.startswith('{'):
            try:
                data = json.loads(content)
                if 'function' in data and data['function'] == 'run_shell_command':
                    if 'parameters' in data and 'command' in data['parameters']:
                        if data['parameters']['command'] == 'ls':
                            return ('json', True, content)
                return ('json', False, content)
            except:
                pass

        # Check for XML format
        if '<function=' in content:
            function_match = re.search(r'<function=(\w+)>', content)
            param_match = re.search(r'<parameter=command>(.*?)</parameter>', content, re.DOTALL)

            if function_match and param_match:
                if function_match.group(1) == 'run_shell_command':
                    if param_match.group(1).strip() == 'ls':
                        return ('xml', True, content)
            return ('xml', False, content)

        return ('unknown', False, content)

    def run_test(self, test_name: str, prompt_creator, iterations: int):
        """Run a test with the given prompt creator."""
        print(f"\n{'='*60}")
        print(f"Testing: {test_name}")
        print(f"{'='*60}")

        format_counts = {'json': 0, 'xml': 0, 'none': 0, 'unknown': 0}
        success_counts = {'json': 0, 'xml': 0}

        for i in range(iterations):
            if i % max(1, iterations // 10) == 0:
                print(f"Progress: {i}/{iterations}", end='\r')

            prompt = prompt_creator()
            response = self.send_request(prompt)

            format_type, success, content = self.analyze_response(response)
            format_counts[format_type] += 1

            if success and format_type in ['json', 'xml']:
                success_counts[format_type] += 1

                # Save example (first 3 of each type)
                if len(self.stats[f'{format_type}_format']['examples']) < 3:
                    self.stats[f'{format_type}_format']['examples'].append({
                        'response': response[:200] + '...' if len(response) > 200 else response,
                        'tool_call': content
                    })

            # Small delay to avoid overwhelming the server
            time.sleep(0.1)

        print(f"\nResults for {test_name}:")
        print(f"  JSON format: {format_counts['json']} ({format_counts['json']/iterations*100:.1f}%)")
        print(f"    - Successful: {success_counts['json']}")
        print(f"  XML format: {format_counts['xml']} ({format_counts['xml']/iterations*100:.1f}%)")
        print(f"    - Successful: {success_counts['xml']}")
        print(f"  No tool call: {format_counts['none']} ({format_counts['none']/iterations*100:.1f}%)")
        print(f"  Unknown format: {format_counts['unknown']} ({format_counts['unknown']/iterations*100:.1f}%)")

        return format_counts, success_counts

    def run_comprehensive_test(self, iterations_per_test: int = 100):
        """Run all tests and generate report."""
        print("\n" + "="*60)
        print("COMPREHENSIVE TOOL FORMAT DISTRIBUTION TEST")
        print("="*60)
        print(f"Server: {self.host}:{self.port}")
        print(f"Temperature: {self.temperature}")
        print(f"Iterations per test: {iterations_per_test}")
        print(f"Total requests: {iterations_per_test * 3}")
        print(f"Test started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

        # Test 1: JSON format only
        json_counts, json_success = self.run_test(
            "JSON Format Instructions",
            self.create_json_format_prompt,
            iterations=iterations_per_test
        )

        # Test 2: XML format only
        xml_counts, xml_success = self.run_test(
            "XML Format Instructions",
            self.create_xml_format_prompt,
            iterations=iterations_per_test
        )

        # Test 3: Both formats allowed
        both_counts, both_success = self.run_test(
            "Both Formats Allowed",
            self.create_both_formats_prompt,
            iterations=iterations_per_test
        )

        # Generate summary report
        self.generate_report(json_counts, xml_counts, both_counts)

    def generate_report(self, json_test, xml_test, both_test):
        """Generate a comprehensive report."""
        print("\n" + "="*60)
        print("SUMMARY REPORT")
        print("="*60)

        print("\n## When instructed to use JSON format:")
        print(f"  - Used JSON: {json_test['json']}%")
        print(f"  - Used XML: {json_test['xml']}%")
        print(f"  - No tool call: {json_test['none']}%")

        print("\n## When instructed to use XML format:")
        print(f"  - Used JSON: {xml_test['json']}%")
        print(f"  - Used XML: {xml_test['xml']}%")
        print(f"  - No tool call: {xml_test['none']}%")

        print("\n## When given choice of both formats:")
        print(f"  - Chose JSON: {both_test['json']}%")
        print(f"  - Chose XML: {both_test['xml']}%")
        print(f"  - No tool call: {both_test['none']}%")

        # Determine preference
        print("\n## CONCLUSIONS:")
        if both_test['json'] > both_test['xml']:
            print(f"  ✓ Model prefers JSON format ({both_test['json']}% vs {both_test['xml']}%)")
        elif both_test['xml'] > both_test['json']:
            print(f"  ✓ Model prefers XML format ({both_test['xml']}% vs {both_test['json']}%)")
        else:
            print(f"  ✓ Model has no clear preference")

        # Compliance analysis
        json_compliance = json_test['json'] / max(1, (json_test['json'] + json_test['xml'] + json_test['none'])) * 100
        xml_compliance = xml_test['xml'] / max(1, (xml_test['xml'] + xml_test['json'] + xml_test['none'])) * 100

        print(f"\n## FORMAT COMPLIANCE:")
        print(f"  - JSON instruction compliance: {json_compliance:.1f}%")
        print(f"  - XML instruction compliance: {xml_compliance:.1f}%")

        if json_compliance > xml_compliance:
            print(f"  ✓ Model follows JSON instructions better")
        elif xml_compliance > json_compliance:
            print(f"  ✓ Model follows XML instructions better")
        else:
            print(f"  ✓ Model follows both formats equally well")

        # Show examples
        print("\n## EXAMPLE OUTPUTS:")
        if self.stats['json_format']['examples']:
            print("\n### JSON Format Examples:")
            for i, example in enumerate(self.stats['json_format']['examples'][:2], 1):
                print(f"\nExample {i}:")
                print(f"Tool call: {example['tool_call']}")

        if self.stats['xml_format']['examples']:
            print("\n### XML Format Examples:")
            for i, example in enumerate(self.stats['xml_format']['examples'][:2], 1):
                print(f"\nExample {i}:")
                print(f"Tool call: {example['tool_call']}")

        # Error analysis
        if self.stats['errors']:
            print(f"\n## ERRORS ENCOUNTERED: {len(self.stats['errors'])}")
            for error in self.stats['errors'][:3]:
                print(f"  - {error}")

        # Save detailed results to file
        report_file = Path(__file__).parent / "tool_format_report.json"
        with open(report_file, 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'config': {
                    'host': self.host,
                    'port': self.port,
                    'temperature': self.temperature
                },
                'results': {
                    'json_test': json_test,
                    'xml_test': xml_test,
                    'both_test': both_test
                },
                'stats': self.stats
            }, f, indent=2)

        print(f"\n## Detailed report saved to: {report_file}")


def main():
    """Run the comprehensive test."""
    import argparse

    parser = argparse.ArgumentParser(description='Test LLM tool call format preferences')
    parser.add_argument(
        '-n', '--iterations',
        type=int,
        default=5,
        help='Number of iterations per test (default: 5 for validation, use 100 for full test)'
    )
    parser.add_argument(
        '--no-confirm',
        action='store_true',
        help='Skip confirmation prompt'
    )

    args = parser.parse_args()

    print("Starting comprehensive tool format distribution test...")
    print(f"Iterations per test: {args.iterations}")
    print(f"Total requests: {args.iterations * 3}")

    if args.iterations <= 10:
        print("Running in VALIDATION mode (few iterations)")
    else:
        estimated_time = args.iterations * 3 * 0.1  # 0.1 seconds per request
        print(f"Estimated time: {estimated_time:.0f}-{estimated_time*2:.0f} seconds")

    if not args.no_confirm:
        response = input("\nContinue? (y/n): ")
        if response.lower() != 'y':
            print("Test cancelled.")
            return

    tester = ToolFormatTester()
    tester.run_comprehensive_test(iterations_per_test=args.iterations)


if __name__ == "__main__":
    main()