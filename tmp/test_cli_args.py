#!/usr/bin/env python3
"""Test CLI argument parsing."""

import sys
import argparse

# Parse command line arguments
parser = argparse.ArgumentParser(description='Test argument parsing')
parser.add_argument('prompt', nargs='*', help='Direct prompt to execute')
args = parser.parse_args()

if args.prompt:
    prompt = ' '.join(args.prompt)
    print(f"Single-shot mode with prompt: '{prompt}'")
else:
    print("Interactive mode (no arguments)")

print(f"Raw args: {sys.argv}")
print(f"Parsed prompt list: {args.prompt}")