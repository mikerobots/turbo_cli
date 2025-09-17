#!/bin/bash
# Quick test script for partial CLI

echo "Testing Partial CLI Conversation"
echo "================================"

# Activate venv
source venv/bin/activate

# Test conversation
echo -e "Hello, can you help me?\nWhat is 10 + 15?\nRemember my favorite number is 42\nWhat is my favorite number?\n/context\n/exit" | python3 app/partial_full_cli.py