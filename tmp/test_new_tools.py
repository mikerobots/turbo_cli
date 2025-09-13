#!/usr/bin/env python3
"""
Test script for the new tool system with Python-based tools and formatters.
"""

import sys
import asyncio
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from libs.tools import ToolsManager, FormatterFactory


async def test_tool_loading():
    """Test loading Python-based tools."""
    print("=" * 60)
    print("Testing Tool Loading")
    print("=" * 60)
    
    # Create tools manager
    manager = ToolsManager()
    
    # List loaded tools
    tools = manager.list_tools()
    print(f"Loaded {len(tools)} tools:")
    for tool_name in tools:
        tool = manager.get_tool(tool_name)
        print(f"  - {tool_name}: {tool.get_description()}")
    
    print()
    return manager


async def test_tool_execution(manager):
    """Test executing tools."""
    print("=" * 60)
    print("Testing Tool Execution")
    print("=" * 60)
    
    # Test calculate tool
    if 'calculate' in manager.list_tools():
        print("\n1. Testing calculate tool:")
        result = await manager.execute_tool('calculate', {
            'expression': 'sqrt(16) + 3 * 5',
            'precision': 2
        })
        print(f"   Result: {result}")
    
    # Test read_file tool
    if 'read_file' in manager.list_tools():
        print("\n2. Testing read_file tool:")
        result = await manager.execute_tool('read_file', {
            'file_path': '/home/mike/cli/README.md',
            'limit': 5
        })
        print(f"   Lines read: {result.get('lines_read', 0)}")
        print(f"   Total lines: {result.get('total_lines', 0)}")
        print(f"   Truncated: {result.get('truncated', False)}")
    
    # Test write_file tool
    if 'write_file' in manager.list_tools():
        print("\n3. Testing write_file tool:")
        test_file = '/home/mike/cli/tmp/test_output.txt'
        result = await manager.execute_tool('write_file', {
            'file_path': test_file,
            'content': 'Test content from new tool system\nLine 2\nLine 3'
        })
        print(f"   Success: {result.get('success', False)}")
        print(f"   Bytes written: {result.get('bytes_written', 0)}")
    
    # Test shell command tool
    if 'run_shell_command' in manager.list_tools():
        print("\n4. Testing run_shell_command tool:")
        result = await manager.execute_tool('run_shell_command', {
            'command': 'echo "Hello from tool system"',
            'timeout': 5
        })
        print(f"   Success: {result.get('success', False)}")
        print(f"   Output: {result.get('stdout', '').strip()}")
    
    print()


def test_formatters(manager):
    """Test different format outputs."""
    print("=" * 60)
    print("Testing Format Outputs")
    print("=" * 60)
    
    # Get a subset of tools for testing
    tool_names = ['calculate', 'read_file'] if 'calculate' in manager.list_tools() else manager.list_tools()[:2]
    
    print(f"\nTesting formats for tools: {tool_names}")
    
    # Test Qwen format (XML)
    print("\n1. Qwen Format (XML):")
    print("-" * 40)
    qwen_output = manager.to_qwen_format(tool_names)
    print(qwen_output[:500] + "..." if len(qwen_output) > 500 else qwen_output)
    
    # Test OpenAI format
    print("\n2. OpenAI Format (JSON):")
    print("-" * 40)
    openai_output = manager.to_openai_format(tool_names)
    import json
    print(json.dumps(openai_output, indent=2)[:500] + "..." if len(json.dumps(openai_output)) > 500 else json.dumps(openai_output, indent=2))
    
    # Test Anthropic format
    print("\n3. Anthropic Format:")
    print("-" * 40)
    anthropic_output = manager.to_anthropic_format(tool_names)
    print(json.dumps(anthropic_output, indent=2)[:500] + "..." if len(json.dumps(anthropic_output)) > 500 else json.dumps(anthropic_output, indent=2))
    
    # Test Llama format
    print("\n4. Llama Format (Text):")
    print("-" * 40)
    llama_output = manager.to_llama_format(tool_names)
    print(llama_output[:500] + "..." if len(llama_output) > 500 else llama_output)
    
    print()


def test_tool_call_parsing(manager):
    """Test parsing tool calls from LLM responses."""
    print("=" * 60)
    print("Testing Tool Call Parsing")
    print("=" * 60)
    
    # Test Qwen format parsing
    qwen_response = """
    Let me calculate that for you.
    
    <tool_call>
    <function=calculate>
    <parameter=expression>
    sqrt(16) + 3 * 5
    </parameter>
    <parameter=precision>
    2
    </parameter>
    </function>
    </tool_call>
    """
    
    print("\n1. Parsing Qwen format:")
    parsed = manager.parse_tool_call(qwen_response, 'qwen')
    if parsed:
        print(f"   Function: {parsed.get('function')}")
        print(f"   Parameters: {parsed.get('parameters')}")
    else:
        print("   No tool call found")
    
    # Test Llama format parsing
    llama_response = """
    I'll help you with that calculation.
    
    FUNCTION: calculate PARAMS: {"expression": "2 + 2", "precision": 0}
    """
    
    print("\n2. Parsing Llama format:")
    formatter = FormatterFactory.get_formatter('llama')
    parsed = formatter.parse_tool_call(llama_response)
    if parsed:
        print(f"   Function: {parsed.get('function')}")
        print(f"   Parameters: {parsed.get('parameters')}")
    else:
        print("   No tool call found")
    
    print()


def test_validation(manager):
    """Test parameter validation."""
    print("=" * 60)
    print("Testing Parameter Validation")
    print("=" * 60)
    
    # Test with missing required parameter
    print("\n1. Missing required parameter:")
    is_valid, error = manager.validate_tool_call('calculate', {})
    print(f"   Valid: {is_valid}")
    print(f"   Error: {error}")
    
    # Test with invalid parameter value
    print("\n2. Invalid parameter value (precision > 10):")
    is_valid, error = manager.validate_tool_call('calculate', {
        'expression': '2 + 2',
        'precision': 15
    })
    print(f"   Valid: {is_valid}")
    print(f"   Error: {error}")
    
    # Test with valid parameters
    print("\n3. Valid parameters:")
    is_valid, error = manager.validate_tool_call('calculate', {
        'expression': '2 + 2',
        'precision': 2
    })
    print(f"   Valid: {is_valid}")
    print(f"   Error: {error}")
    
    print()


async def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("NEW TOOL SYSTEM TEST SUITE")
    print("=" * 60 + "\n")
    
    try:
        # Test loading
        manager = await test_tool_loading()
        
        # Test execution
        await test_tool_execution(manager)
        
        # Test formatters
        test_formatters(manager)
        
        # Test parsing
        test_tool_call_parsing(manager)
        
        # Test validation
        test_validation(manager)
        
        print("=" * 60)
        print("ALL TESTS COMPLETED")
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())