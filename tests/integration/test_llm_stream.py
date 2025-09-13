#!/usr/bin/env python3
"""
Integration test for llm_stream API

Tests the core functionality of the llm_stream library including:
- Connection testing
- Synchronous sending
- Streaming with callbacks
- Status updates
- Error handling
"""

import sys
import json
import time
import unittest
import threading
from pathlib import Path
from typing import List, Optional

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from libs.llm_stream import (
    LLMClient,
    LLMEndpoint,
    ConnectionStatus,
    send,
    stream,
    test
)
from base import Config


class TestLLMStreamIntegration(unittest.TestCase):
    """Integration tests for LLM stream API"""

    @classmethod
    def setUpClass(cls):
        """Load configuration and set up test environment"""
        cls.config = Config()

        # Create endpoint from config
        llm_config = cls.config.get('llm_server', {})
        cls.endpoint = LLMEndpoint(
            host=llm_config.get('host', 'localhost'),
            port=llm_config.get('port', 8080),
            path=llm_config.get('endpoint', '/v1/chat/completions'),
            model=llm_config.get('model'),
            temperature=llm_config.get('temperature', 0.7),
            max_tokens=llm_config.get('max_tokens', 2048),
            timeout=llm_config.get('timeout', 60)
        )

        # Check if server is available
        cls.server_available = test(cls.endpoint)
        if not cls.server_available:
            print(f"Warning: LLM server not available at {cls.endpoint.url}")
            print("Some tests will be skipped")

    def setUp(self):
        """Set up each test"""
        self.client = LLMClient(self.endpoint)
        self.received_tokens = []
        self.status_updates = []
        self.completion_event = threading.Event()

    def tearDown(self):
        """Clean up after each test"""
        if hasattr(self, 'client'):
            self.client.stop()

    # Test helper methods

    def token_callback(self, token: str, is_complete: bool):
        """Callback for capturing tokens"""
        if not is_complete:
            self.received_tokens.append(token)
        else:
            self.completion_event.set()

    def status_callback(self, status: ConnectionStatus):
        """Callback for capturing status updates"""
        self.status_updates.append(status)

    # Connection tests

    def test_endpoint_configuration(self):
        """Test endpoint configuration from config.json"""
        self.assertIsNotNone(self.endpoint)
        self.assertEqual(self.endpoint.host, 'localhost')
        self.assertEqual(self.endpoint.port, 8080)
        self.assertIn('/v1/chat/completions', self.endpoint.url)

    def test_connection_check(self):
        """Test connection checking functionality"""
        if not self.server_available:
            self.skipTest("LLM server not available")

        result = self.client.test_connection()
        self.assertTrue(result, "Connection test should succeed when server is available")

    def test_connection_status(self):
        """Test initial connection status"""
        status = self.client.check_status()
        self.assertEqual(status, ConnectionStatus.DISCONNECTED)

    # Synchronous tests

    @unittest.skipIf(not test(LLMEndpoint()), "LLM server not available")
    def test_send_sync_simple(self):
        """Test synchronous sending with simple message"""
        response = self.client.send_sync("What is 2+2?")
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)

    @unittest.skipIf(not test(LLMEndpoint()), "LLM server not available")
    def test_send_sync_conversation(self):
        """Test synchronous sending with conversation history"""
        messages = [
            {"role": "system", "content": "You are a helpful assistant that gives brief answers."},
            {"role": "user", "content": "What is the capital of France?"}
        ]
        response = self.client.send_sync(messages)
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)
        # Capital of France should mention Paris
        self.assertTrue(
            any(word in response.lower() for word in ['paris', 'capital']),
            f"Response should mention Paris but got: {response}"
        )

    @unittest.skipIf(not test(LLMEndpoint()), "LLM server not available")
    def test_convenience_send(self):
        """Test convenience send function"""
        response = send("Hello!", self.endpoint)
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)

    # Streaming tests

    @unittest.skipIf(not test(LLMEndpoint()), "LLM server not available")
    def test_streaming_basic(self):
        """Test basic streaming functionality"""
        self.client.send(
            "Count from 1 to 3",
            self.token_callback,
            self.status_callback
        )

        # Wait for completion
        self.assertTrue(
            self.completion_event.wait(timeout=10),
            "Streaming should complete within timeout"
        )

        # Check we received tokens
        self.assertGreater(len(self.received_tokens), 0, "Should receive some tokens")

        # Check status updates
        self.assertIn(ConnectionStatus.CONNECTING, self.status_updates)
        self.assertIn(ConnectionStatus.STREAMING, self.status_updates)
        self.assertIn(ConnectionStatus.COMPLETED, self.status_updates)

    @unittest.skipIf(not test(LLMEndpoint()), "LLM server not available")
    def test_streaming_with_callbacks(self):
        """Test streaming with both token and status callbacks"""
        token_count = 0
        status_count = 0

        def count_tokens(token: str, is_complete: bool):
            nonlocal token_count
            if not is_complete:
                token_count += 1
            else:
                self.completion_event.set()

        def count_status(status: ConnectionStatus):
            nonlocal status_count
            status_count += 1

        self.client.send(
            "Say 'hello world'",
            count_tokens,
            count_status
        )

        self.assertTrue(
            self.completion_event.wait(timeout=10),
            "Streaming should complete"
        )

        self.assertGreater(token_count, 0, "Should receive tokens")
        self.assertGreater(status_count, 0, "Should receive status updates")

    @unittest.skipIf(not test(LLMEndpoint()), "LLM server not available")
    def test_convenience_stream(self):
        """Test convenience stream function"""
        tokens = []
        complete = threading.Event()

        def capture(token: str, is_complete: bool):
            if not is_complete:
                tokens.append(token)
            else:
                complete.set()

        stream("Hello!", capture, self.endpoint)

        self.assertTrue(complete.wait(timeout=10))
        self.assertGreater(len(tokens), 0)

    # Response metadata tests

    @unittest.skipIf(not test(LLMEndpoint()), "LLM server not available")
    def test_response_metadata(self):
        """Test response metadata collection"""
        response = self.client.send_sync("Hi")

        # Get metadata
        last_response = self.client.get_last_response()

        self.assertTrue(last_response.is_complete)
        self.assertGreater(last_response.tokens_generated, 0)
        self.assertGreater(last_response.time_elapsed, 0)
        self.assertEqual(last_response.content, response)

    # Error handling tests

    def test_invalid_endpoint(self):
        """Test handling of invalid endpoint"""
        bad_endpoint = LLMEndpoint(host="invalid.host", port=99999)
        bad_client = LLMClient(bad_endpoint)

        # Should return False for invalid endpoint
        self.assertFalse(bad_client.test_connection())

    def test_timeout_handling(self):
        """Test timeout handling"""
        # Create endpoint with very short timeout
        timeout_endpoint = LLMEndpoint(
            host=self.endpoint.host,
            port=self.endpoint.port,
            timeout=0.001  # 1ms timeout
        )
        timeout_client = LLMClient(timeout_endpoint)

        error_received = threading.Event()

        def error_callback(token: str, is_complete: bool):
            if is_complete and "Error" in token:
                error_received.set()

        # This should timeout
        timeout_client.send("Test message", error_callback)

        # Should receive an error
        if self.server_available:
            self.assertTrue(
                error_received.wait(timeout=5),
                "Should receive timeout error"
            )

    # Stop functionality tests

    @unittest.skipIf(not test(LLMEndpoint()), "LLM server not available")
    def test_stop_streaming(self):
        """Test stopping an ongoing stream"""
        started = threading.Event()

        def slow_callback(token: str, is_complete: bool):
            if not is_complete and not started.is_set():
                started.set()
                # Stop after first token
                self.client.stop()

        self.client.send(
            "Count from 1 to 100 slowly",
            slow_callback
        )

        # Wait a bit
        started.wait(timeout=5)
        time.sleep(0.5)

        # Check that status is either disconnected or completed (stream may finish before stop)
        self.assertIn(self.client.check_status(), [ConnectionStatus.DISCONNECTED, ConnectionStatus.COMPLETED])

    # Performance tests

    @unittest.skipIf(not test(LLMEndpoint()), "LLM server not available")
    def test_performance_metrics(self):
        """Test performance metric collection"""
        start = time.time()
        response = self.client.send_sync("What is 1+1?")
        duration = time.time() - start

        # Check response
        self.assertIsInstance(response, str)

        # Check metrics
        metrics = self.client.get_last_response()
        self.assertLessEqual(metrics.time_elapsed, duration + 0.5)  # Allow some overhead
        self.assertGreater(metrics.tokens_generated, 0)

    # Edge cases

    def test_empty_message(self):
        """Test handling of empty message"""
        if not self.server_available:
            self.skipTest("LLM server not available")

        # Empty string should still work
        response = self.client.send_sync("")
        self.assertIsInstance(response, str)

    def test_very_long_message(self):
        """Test handling of very long message"""
        if not self.server_available:
            self.skipTest("LLM server not available")

        # Create a long message
        long_message = "Please summarize: " + ("word " * 1000)
        response = self.client.send_sync(long_message)
        self.assertIsInstance(response, str)

    @unittest.skipIf(not test(LLMEndpoint()), "LLM server not available")
    def test_special_characters(self):
        """Test handling of special characters"""
        special_message = "What does this mean: 你好 🌍 \n\t\r"
        response = self.client.send_sync(special_message)
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)


class TestLLMEndpointConfiguration(unittest.TestCase):
    """Test LLMEndpoint configuration options"""

    def test_default_endpoint(self):
        """Test default endpoint creation"""
        endpoint = LLMEndpoint()
        self.assertEqual(endpoint.host, "localhost")
        self.assertEqual(endpoint.port, 8080)
        self.assertEqual(endpoint.path, "/v1/chat/completions")
        self.assertEqual(endpoint.url, "http://localhost:8080/v1/chat/completions")

    def test_custom_endpoint(self):
        """Test custom endpoint creation"""
        endpoint = LLMEndpoint(
            host="myserver.com",
            port=3000,
            path="/api/chat",
            model="custom-model",
            temperature=0.9,
            max_tokens=4096
        )
        self.assertEqual(endpoint.host, "myserver.com")
        self.assertEqual(endpoint.port, 3000)
        self.assertEqual(endpoint.model, "custom-model")
        self.assertEqual(endpoint.temperature, 0.9)
        self.assertEqual(endpoint.max_tokens, 4096)

    def test_from_url(self):
        """Test endpoint creation from URL"""
        endpoint = LLMEndpoint.from_url("http://api.example.com:8080/v1/chat")
        self.assertEqual(endpoint.host, "api.example.com")
        self.assertEqual(endpoint.port, 8080)
        self.assertEqual(endpoint.path, "/v1/chat")

    def test_with_model(self):
        """Test creating endpoint with different model"""
        endpoint = LLMEndpoint()
        new_endpoint = endpoint.with_model("gpt-4")

        self.assertEqual(new_endpoint.model, "gpt-4")
        self.assertEqual(new_endpoint.host, endpoint.host)
        self.assertEqual(new_endpoint.port, endpoint.port)
        self.assertIsNone(endpoint.model)  # Original unchanged


def run_tests(verbose=True):
    """Run all tests with optional verbosity"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add all test cases
    suite.addTests(loader.loadTestsFromTestCase(TestLLMStreamIntegration))
    suite.addTests(loader.loadTestsFromTestCase(TestLLMEndpointConfiguration))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2 if verbose else 1)
    result = runner.run(suite)

    return result.wasSuccessful()


if __name__ == "__main__":
    # Run with command line arguments support
    import argparse

    parser = argparse.ArgumentParser(description="Integration tests for llm_stream API")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("-q", "--quiet", action="store_true", help="Minimal output")
    args = parser.parse_args()

    success = run_tests(verbose=not args.quiet)
    sys.exit(0 if success else 1)