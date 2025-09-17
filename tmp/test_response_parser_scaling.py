#!/usr/bin/env python3
"""
Scaling test for response_parser library.
Tests parser's ability to handle various tool call formats and edge cases.
"""

import sys
import json
import time
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Tuple
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.response_parser import parse_response, is_tool_response, extract_tool_calls
from libs.system_prompt import compile_prompt
from libs.tools import ToolsManager
from libs.config_manager import load_config
from libs.llm_stream import LLMEndpoint
from libs.logging_manager import create_logger, info, error, LogLevel


class ResponseParserScalingTest:
    """Comprehensive scaling test for response parser."""

    def __init__(self):
        """Initialize test suite."""
        # Setup logging
        create_logger("parser_test", level=LogLevel.INFO)

        # Load config
        self.config = load_config()

        # Setup tools manager with minimal tools
        self.tools_manager = ToolsManager(
            root_dir=str(Path(__file__).parent.parent),
            format_type='qwen'
        )

        # Setup LLM endpoint
        llm_config = self.config.get("llm_server", {})
        self.llm_endpoint = LLMEndpoint(
            host=llm_config.get("host", "localhost"),
            port=llm_config.get("port", 8080),
            path=llm_config.get("endpoint", "/v1/chat/completions"),
            temperature=0.3,
            max_tokens=2000
        )

        # Test results storage
        self.results = {
            'parser_direct': [],
            'llm_generated': [],
            'edge_cases': [],
            'performance': [],
            'streaming': []
        }

    def get_test_cases(self) -> List[Dict[str, Any]]:
        """Generate comprehensive test cases."""
        return [
            # 1. Perfect JSON format with tool_call tags
            {
                'name': 'Perfect JSON format',
                'response': 'I\'ll list the files for you.\n\n<tool_call>\n{"function": "list_directory", "parameters": {"path": "/home/user"}}\n</tool_call>',
                'expected_tools': 1,
                'expected_function': 'list_directory'
            },

            # 2. JSON without opening tag (common issue)
            {
                'name': 'Missing opening tag',
                'response': 'Let me check the directory.\n{"function": "list_directory", "parameters": {"path": "."}}\n</tool_call>',
                'expected_tools': 1,
                'expected_function': 'list_directory'
            },

            # 3. XML format with proper tags
            {
                'name': 'XML format complete',
                'response': 'I\'ll read that file.\n\n<tool_call>\n<function=read_file>\n<parameter=file_path>/config.json</parameter>\n</function>\n</tool_call>',
                'expected_tools': 1,
                'expected_function': 'read_file'
            },

            # 4. XML without opening tag (Qwen bug)
            {
                'name': 'XML missing opening tag',
                'response': 'Reading the file now.\n<function=read_file>\n<parameter=file_path>README.md</parameter>\n</function>\n</tool_call>',
                'expected_tools': 1,
                'expected_function': 'read_file'
            },

            # 5. Multiple tool calls in sequence
            {
                'name': 'Multiple sequential tools',
                'response': '''I'll check both directories.

<tool_call>
{"function": "list_directory", "parameters": {"path": "/tmp"}}
</tool_call>

Now the second one:

<tool_call>
{"function": "list_directory", "parameters": {"path": "/home"}}
</tool_call>''',
                'expected_tools': 2,
                'expected_function': 'list_directory'
            },

            # 6. Malformed JSON (single quotes)
            {
                'name': 'Single quoted JSON',
                'response': '<tool_call>\n{\'function\': \'glob\', \'parameters\': {\'pattern\': \'*.py\'}}\n</tool_call>',
                'expected_tools': 1,
                'expected_function': 'glob'
            },

            # 7. Incomplete tool call (streaming cutoff)
            {
                'name': 'Incomplete JSON',
                'response': 'Let me search for that.\n\n<tool_call>\n{"function": "search_file_content", "parameters": {"pattern": "TODO",',
                'expected_tools': 0,  # Should not parse incomplete
                'expected_function': None
            },

            # 8. Tool call with complex parameters
            {
                'name': 'Complex parameters',
                'response': '''<tool_call>
{
  "function": "write_file",
  "parameters": {
    "file_path": "/tmp/test.json",
    "content": "{\\"name\\": \\"test\\", \\"values\\": [1, 2, 3], \\"nested\\": {\\"key\\": \\"value\\"}}"
  }
}
</tool_call>''',
                'expected_tools': 1,
                'expected_function': 'write_file'
            },

            # 9. Mixed text and reasoning
            {
                'name': 'Tool with reasoning',
                'response': '''I need to check what's in the directory first to understand the structure.

<tool_call>
{"function": "list_directory", "parameters": {"path": "."}}
</tool_call>

After seeing the files, I can help you better.''',
                'expected_tools': 1,
                'expected_function': 'list_directory'
            },

            # 10. XML with nested content
            {
                'name': 'XML with complex content',
                'response': '''<tool_call>
<function=write_file>
<parameter=file_path>test.md</parameter>
<parameter=content># Test File

This has multiple lines
- Item 1
- Item 2

Code block:
```python
print("hello")
```</parameter>
</function>
</tool_call>''',
                'expected_tools': 1,
                'expected_function': 'write_file'
            },

            # 11. No tool call (just text)
            {
                'name': 'No tool call',
                'response': 'Based on my knowledge, Python is a high-level programming language known for its simplicity and readability.',
                'expected_tools': 0,
                'expected_function': None
            },

            # 12. Escaped JSON in parameters
            {
                'name': 'Escaped JSON parameters',
                'response': '<tool_call>\n{"function": "run_shell_command", "parameters": {"command": "echo \\"{\\\\\\"test\\\\\\": true}\\""}}\n</tool_call>',
                'expected_tools': 1,
                'expected_function': 'run_shell_command'
            }
        ]

    def test_direct_parsing(self) -> Dict[str, Any]:
        """Test parser directly with known test cases."""
        print("\n" + "="*60)
        print("DIRECT PARSER TESTING")
        print("="*60)

        test_cases = self.get_test_cases()
        results = {
            'passed': 0,
            'failed': 0,
            'details': []
        }

        for i, test_case in enumerate(test_cases, 1):
            print(f"\nTest {i}: {test_case['name']}")
            print("-" * 40)

            start_time = time.time()

            try:
                # Test is_tool_response
                has_tools = is_tool_response(test_case['response'], 'qwen')

                # Parse response
                parsed = parse_response(test_case['response'], 'qwen')

                # Extract tool calls
                tool_calls = extract_tool_calls(test_case['response'], 'qwen')

                parse_time = time.time() - start_time

                # Validate results
                success = True
                issues = []

                if len(parsed.tool_calls) != test_case['expected_tools']:
                    success = False
                    issues.append(f"Expected {test_case['expected_tools']} tools, got {len(parsed.tool_calls)}")

                if test_case['expected_function'] and parsed.tool_calls:
                    if parsed.tool_calls[0].function != test_case['expected_function']:
                        success = False
                        issues.append(f"Expected function '{test_case['expected_function']}', got '{parsed.tool_calls[0].function}'")

                # Check consistency
                if len(parsed.tool_calls) != len(tool_calls):
                    success = False
                    issues.append(f"Inconsistent extraction: parse_response found {len(parsed.tool_calls)}, extract_tool_calls found {len(tool_calls)}")

                if success:
                    print(f"✅ PASSED ({parse_time*1000:.2f}ms)")
                    results['passed'] += 1
                else:
                    print(f"❌ FAILED: {', '.join(issues)}")
                    results['failed'] += 1

                # Store detailed results
                results['details'].append({
                    'test': test_case['name'],
                    'success': success,
                    'parse_time_ms': parse_time * 1000,
                    'tools_found': len(parsed.tool_calls),
                    'has_text': bool(parsed.text.strip()),
                    'issues': issues
                })

                # Show what was parsed
                if parsed.tool_calls:
                    for tc in parsed.tool_calls:
                        print(f"  Found: {tc.function}({tc.parameters})")

            except Exception as e:
                print(f"❌ ERROR: {e}")
                results['failed'] += 1
                results['details'].append({
                    'test': test_case['name'],
                    'success': False,
                    'error': str(e)
                })

        print(f"\n{'='*60}")
        print(f"Results: {results['passed']} passed, {results['failed']} failed")

        self.results['parser_direct'] = results
        return results

    def test_streaming_simulation(self) -> Dict[str, Any]:
        """Test parser with simulated streaming (partial responses)."""
        print("\n" + "="*60)
        print("STREAMING SIMULATION TEST")
        print("="*60)

        # Simulate streaming by parsing at different cutoff points
        test_response = '''I'll help you with that. Let me first check what files are in the directory.

<tool_call>
{"function": "list_directory", "parameters": {"path": "/home/user/project"}}
</tool_call>'''

        results = {
            'cutoff_results': [],
            'first_complete_at': None
        }

        # Test parsing at each character position
        for i in range(10, len(test_response) + 1, 10):
            partial = test_response[:i]

            try:
                parsed = parse_response(partial, 'qwen')
                has_complete_tool = len(parsed.tool_calls) > 0 and parsed.tool_calls[0].function

                results['cutoff_results'].append({
                    'position': i,
                    'length': len(partial),
                    'has_tool_calls': len(parsed.tool_calls) > 0,
                    'is_complete': has_complete_tool,
                    'ends_with': partial[-20:] if len(partial) > 20 else partial
                })

                if has_complete_tool and results['first_complete_at'] is None:
                    results['first_complete_at'] = i
                    print(f"✅ First complete parse at position {i}/{len(test_response)} ({i/len(test_response)*100:.1f}%)")

            except Exception as e:
                results['cutoff_results'].append({
                    'position': i,
                    'error': str(e)
                })

        self.results['streaming'] = results
        return results

    def test_performance(self) -> Dict[str, Any]:
        """Test parser performance with large responses."""
        print("\n" + "="*60)
        print("PERFORMANCE TEST")
        print("="*60)

        results = {
            'response_sizes': [],
            'timings': []
        }

        # Test with increasingly large responses
        base_response = "Here's some context. " * 10
        tool_call = '\n\n<tool_call>\n{"function": "read_file", "parameters": {"file_path": "test.txt"}}\n</tool_call>\n\n'

        sizes = [100, 500, 1000, 5000, 10000, 50000]

        for size in sizes:
            # Create response of target size
            padding_needed = max(0, size - len(tool_call))
            padding = "x" * padding_needed
            test_response = padding + tool_call

            # Measure parse time
            start_time = time.time()
            try:
                parsed = parse_response(test_response, 'qwen')
                parse_time = time.time() - start_time

                results['response_sizes'].append(size)
                results['timings'].append({
                    'size': size,
                    'parse_time_ms': parse_time * 1000,
                    'chars_per_second': size / parse_time if parse_time > 0 else 0,
                    'found_tools': len(parsed.tool_calls)
                })

                print(f"Size {size:,} chars: {parse_time*1000:.2f}ms ({size/parse_time:.0f} chars/sec)")

            except Exception as e:
                print(f"Size {size:,} chars: ERROR - {e}")
                results['timings'].append({
                    'size': size,
                    'error': str(e)
                })

        self.results['performance'] = results
        return results

    async def test_with_llm(self) -> Dict[str, Any]:
        """Test parser with real LLM responses."""
        print("\n" + "="*60)
        print("LLM GENERATED RESPONSE TEST")
        print("="*60)

        # Compile system prompt with minimal tools
        from libs.system_prompt import compile_prompt

        system_prompt = compile_prompt(
            system_prompt="You are a helpful assistant. Be concise and use tools when asked.",
            include_tools=True,
            tool_format='qwen',
            tools_manager=self.tools_manager,
            tool_tags=['developer']  # Limit to developer tools
        )

        # Test prompts that should trigger tool use
        test_prompts = [
            "List the files in the current directory",
            "Read the contents of README.md",
            "Search for files with .py extension",
            "Create a new file called test.txt with content 'Hello World'",
            "What's 2+2? (answer without tools)",
            "Run the ls -la command"
        ]

        results = {
            'prompts_tested': len(test_prompts),
            'successful_parses': 0,
            'tool_calls_found': 0,
            'details': []
        }

        for prompt in test_prompts:
            print(f"\nPrompt: {prompt}")
            print("-" * 40)

            # Get LLM response
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ]

            try:
                # Use sync request for simplicity
                import requests

                response = requests.post(
                    f"http://{self.llm_endpoint.host}:{self.llm_endpoint.port}{self.llm_endpoint.path}",
                    json={
                        "messages": messages,
                        "temperature": 0.3,
                        "max_tokens": 500
                    },
                    timeout=10
                )

                llm_response = response.json()['choices'][0]['message']['content']

                # Parse the response
                parsed = parse_response(llm_response, 'qwen')

                has_tools = len(parsed.tool_calls) > 0

                if has_tools:
                    results['tool_calls_found'] += 1
                    print(f"✅ Found {len(parsed.tool_calls)} tool call(s)")
                    for tc in parsed.tool_calls:
                        print(f"   - {tc.function}({list(tc.parameters.keys())})")
                else:
                    print("ℹ️  No tool calls found (text response)")

                results['successful_parses'] += 1
                results['details'].append({
                    'prompt': prompt,
                    'has_tools': has_tools,
                    'tool_count': len(parsed.tool_calls),
                    'response_length': len(llm_response)
                })

            except Exception as e:
                print(f"❌ Error: {e}")
                results['details'].append({
                    'prompt': prompt,
                    'error': str(e)
                })

        print(f"\n{'='*60}")
        print(f"Results: {results['successful_parses']}/{results['prompts_tested']} parsed successfully")
        print(f"Tool calls found in {results['tool_calls_found']} responses")

        self.results['llm_generated'] = results
        return results

    def test_edge_cases(self) -> Dict[str, Any]:
        """Test parser with edge cases and malformed inputs."""
        print("\n" + "="*60)
        print("EDGE CASES TEST")
        print("="*60)

        edge_cases = [
            # Empty and null cases
            ('Empty string', ''),
            ('None type', None),
            ('Just whitespace', '   \n\t  '),

            # Malformed tags
            ('Unclosed tool_call', '<tool_call>{"function": "test"}'),
            ('Wrong closing tag', '<tool_call>{"function": "test"}</tool_call>'),
            ('Nested tool_calls', '<tool_call><tool_call>{"function": "test"}</tool_call></tool_call>'),

            # Invalid JSON
            ('Invalid JSON syntax', '<tool_call>{function: test}</tool_call>'),
            ('Trailing comma', '<tool_call>{"function": "test",}</tool_call>'),
            ('Missing quotes', '<tool_call>{function: "test"}</tool_call>'),

            # Unicode and special chars
            ('Unicode in params', '<tool_call>{"function": "write", "parameters": {"content": "Hello 世界 🌍"}}</tool_call>'),
            ('Newlines in JSON', '<tool_call>{"function": "test",\n"parameters": {\n"key": "value"\n}}</tool_call>'),

            # Multiple formats mixed
            ('JSON then XML', '<tool_call>{"function": "test1"}</tool_call>\n<tool_call><function=test2></function></tool_call>'),

            # Very long function names
            ('Long function name', f'<tool_call>{{"function": "{"x"*1000}", "parameters": {{}}}}</tool_call>'),
        ]

        results = {
            'handled_gracefully': 0,
            'caused_errors': 0,
            'details': []
        }

        for name, test_input in edge_cases:
            print(f"\nTesting: {name}")

            try:
                if test_input is None:
                    test_input = ''

                parsed = parse_response(test_input, 'qwen')

                # Check if it handled gracefully
                if parsed is not None:
                    results['handled_gracefully'] += 1
                    print(f"✅ Handled gracefully - {len(parsed.tool_calls)} tools found")
                else:
                    print(f"⚠️  Returned None")

                results['details'].append({
                    'case': name,
                    'handled': True,
                    'tools_found': len(parsed.tool_calls) if parsed else 0
                })

            except Exception as e:
                results['caused_errors'] += 1
                print(f"❌ Caused error: {type(e).__name__}: {e}")
                results['details'].append({
                    'case': name,
                    'handled': False,
                    'error': str(e)
                })

        print(f"\n{'='*60}")
        print(f"Results: {results['handled_gracefully']} handled gracefully, {results['caused_errors']} caused errors")

        self.results['edge_cases'] = results
        return results

    def generate_report(self):
        """Generate comprehensive test report."""
        print("\n" + "="*60)
        print("COMPREHENSIVE TEST REPORT")
        print("="*60)

        # Direct parsing results
        if 'parser_direct' in self.results:
            direct = self.results['parser_direct']
            print(f"\n📊 Direct Parser Tests:")
            print(f"   Passed: {direct['passed']}")
            print(f"   Failed: {direct['failed']}")
            print(f"   Success Rate: {direct['passed']/(direct['passed']+direct['failed'])*100:.1f}%")

        # Edge cases
        if 'edge_cases' in self.results:
            edge = self.results['edge_cases']
            print(f"\n🔧 Edge Cases:")
            print(f"   Handled Gracefully: {edge['handled_gracefully']}")
            print(f"   Caused Errors: {edge['caused_errors']}")
            print(f"   Robustness: {edge['handled_gracefully']/(edge['handled_gracefully']+edge['caused_errors'])*100:.1f}%")

        # Performance
        if 'performance' in self.results:
            perf = self.results['performance']
            if perf['timings']:
                avg_speed = sum(t.get('chars_per_second', 0) for t in perf['timings']) / len(perf['timings'])
                print(f"\n⚡ Performance:")
                print(f"   Tested up to: {max(perf['response_sizes']):,} chars")
                print(f"   Avg Speed: {avg_speed:,.0f} chars/second")

        # LLM generated
        if 'llm_generated' in self.results:
            llm = self.results['llm_generated']
            print(f"\n🤖 LLM Generated:")
            print(f"   Successful Parses: {llm['successful_parses']}/{llm['prompts_tested']}")
            print(f"   Tool Calls Found: {llm['tool_calls_found']}")

        # Streaming
        if 'streaming' in self.results:
            stream = self.results['streaming']
            if stream['first_complete_at']:
                print(f"\n📡 Streaming:")
                print(f"   First Complete Parse: Position {stream['first_complete_at']}")

        # Save detailed report
        report_file = Path(__file__).parent / "response_parser_scaling_report.json"
        with open(report_file, 'w') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'results': self.results
            }, f, indent=2, default=str)

        print(f"\n📄 Detailed report saved to: {report_file}")

    async def run_all_tests(self):
        """Run all tests in sequence."""
        print("Starting Response Parser Scaling Tests")
        print("=" * 60)

        # Run synchronous tests
        self.test_direct_parsing()
        self.test_edge_cases()
        self.test_streaming_simulation()
        self.test_performance()

        # Run async tests
        await self.test_with_llm()

        # Generate report
        self.generate_report()


async def main():
    """Main entry point."""
    tester = ResponseParserScalingTest()
    await tester.run_all_tests()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())