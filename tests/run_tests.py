#!/usr/bin/env python3
"""
Test runner for all integration tests

Runs both mock and live integration tests for the llm_stream API.
"""

import sys
import unittest
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def run_all_tests(verbose=True):
    """Run all available tests"""

    # Discover and run all tests in the integration directory
    loader = unittest.TestLoader()
    integration_dir = Path(__file__).parent / "integration"

    suite = loader.discover(
        str(integration_dir),
        pattern="test_*.py",
        top_level_dir=str(Path(__file__).parent.parent)
    )

    # Run the tests
    runner = unittest.TextTestRunner(verbosity=2 if verbose else 1)
    result = runner.run(suite)

    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped)}")

    if result.wasSuccessful():
        print("\n✅ All tests passed!")
    else:
        print("\n❌ Some tests failed")

    return result.wasSuccessful()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run all integration tests")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("-q", "--quiet", action="store_true", help="Minimal output")
    parser.add_argument("--mock-only", action="store_true", help="Run only mock tests")
    parser.add_argument("--live-only", action="store_true", help="Run only live server tests")

    args = parser.parse_args()

    if args.mock_only:
        print("Running mock tests only...")
        import tests.integration.test_llm_stream_mock as mock_tests
        success = mock_tests.run_tests(verbose=not args.quiet)
    elif args.live_only:
        print("Running live server tests only...")
        import tests.integration.test_llm_stream as live_tests
        success = live_tests.run_tests(verbose=not args.quiet)
    else:
        print("Running all integration tests...")
        success = run_all_tests(verbose=not args.quiet)

    sys.exit(0 if success else 1)