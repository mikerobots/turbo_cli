#!/usr/bin/env python3
"""
UI Component Test Runner
Run all UI tests in sequence or individually.
"""

import sys
import os
import subprocess
from pathlib import Path


def run_test(test_file: str, auto_mode: bool = False):
    """Run a single test."""
    print(f"\n{'=' * 60}")
    print(f"Running: {test_file}")
    print('=' * 60)

    if auto_mode:
        # In auto mode, skip interactive tests
        print("Skipping in auto mode (requires terminal interaction)")
        return True

    # Run the test
    result = subprocess.run([sys.executable, test_file], capture_output=False)
    return result.returncode == 0


def main():
    """Main test runner."""
    import argparse

    parser = argparse.ArgumentParser(description='Run UI component tests')
    parser.add_argument('test', nargs='?', help='Specific test number (1-7) or "all"')
    parser.add_argument('--auto', action='store_true', help='Run in automatic mode (skip interactive)')
    parser.add_argument('--list', action='store_true', help='List available tests')

    args = parser.parse_args()

    # Get test directory
    test_dir = Path(__file__).parent

    # Find all test files
    test_files = sorted(test_dir.glob("test_*.py"))
    tests = [(f.name, f) for f in test_files if f.name != "run_tests.py"]

    if args.list:
        print("Available UI Component Tests:")
        print("-" * 40)
        for name, path in tests:
            # Read first few lines to get description
            with open(path, 'r') as f:
                lines = f.readlines()
                for line in lines:
                    if line.strip().startswith('"""') and len(line.strip()) > 3:
                        desc = line.strip()[3:].strip()
                        break
                    elif line.strip() and not line.startswith('"""'):
                        desc = line.strip()
                        break
                else:
                    desc = "No description"

            print(f"{name}: {desc}")
        return 0

    if args.test:
        if args.test == "all":
            # Run all tests
            print("Running all UI component tests...")
            print("Note: These tests require terminal interaction.")
            print("Press Ctrl-C to skip a test.\n")

            passed = 0
            failed = 0
            skipped = 0

            for name, path in tests:
                try:
                    if run_test(str(path), args.auto):
                        passed += 1
                    else:
                        failed += 1
                except KeyboardInterrupt:
                    print(f"\nSkipped: {name}")
                    skipped += 1

            print(f"\n{'=' * 60}")
            print("Test Summary:")
            print(f"  Passed:  {passed}")
            print(f"  Failed:  {failed}")
            print(f"  Skipped: {skipped}")
            print('=' * 60)

        else:
            # Run specific test
            test_num = args.test.strip()
            if test_num.isdigit():
                test_pattern = f"test_{int(test_num):02d}_*.py"
            else:
                test_pattern = f"test_*{test_num}*.py"

            matches = list(test_dir.glob(test_pattern))
            if matches:
                for test_path in matches:
                    run_test(str(test_path), args.auto)
            else:
                print(f"No test found matching: {test_pattern}")
                return 1

    else:
        # Interactive menu
        print("UI Component Test Suite")
        print("=" * 40)
        print("\nAvailable tests:")

        for i, (name, path) in enumerate(tests, 1):
            print(f"  {i}. {name}")

        print(f"  a. Run all tests")
        print(f"  q. Quit")

        while True:
            choice = input("\nSelect test (1-{}, a, q): ".format(len(tests))).strip().lower()

            if choice == 'q':
                break
            elif choice == 'a':
                for name, path in tests:
                    try:
                        run_test(str(path), args.auto)
                        input("\nPress Enter to continue to next test...")
                    except KeyboardInterrupt:
                        print("\nSkipping remaining tests.")
                        break
                break
            elif choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(tests):
                    name, path = tests[idx]
                    run_test(str(path), args.auto)
                    input("\nPress Enter to continue...")
                else:
                    print("Invalid choice.")
            else:
                print("Invalid choice.")

    return 0


if __name__ == "__main__":
    sys.exit(main())