#!/usr/bin/env python3
"""
Mock integration test for llm_stream API

Tests the llm_stream library without requiring a live LLM server.
Uses mock responses to validate the API behavior.
"""

import sys
import json
import time
import unittest
import threading
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from typing import List

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from libs.llm_stream import (
    LLMClient,
    LLMEndpoint,
    ConnectionStatus,
    LLMResponse,
    send,
    stream,
    test
)


class MockSSEClient:
    """Mock SSE client for testing"""

    def __init__(self, response):
        self.response = response
        self.tokens = [
            '{"choices": [{"delta": {"content": "Hello"}}]}',
            '{"choices": [{"delta": {"content": " "}}]}',
            '{"choices": [{"delta": {"content": "world"}}]}',
            '[DONE]'
        ]

    def events(self):
        """Generate mock SSE events"""
        for token in self.tokens:
            event = Mock()
            event.data = token
            yield event


class TestLLMStreamMocked(unittest.TestCase):
    """Test llm_stream API with mocked responses"""

    def setUp(self):
        """Set up test fixtures"""
        self.endpoint = LLMEndpoint(
            host="localhost",
            port=8080,
            model="test-model",
            temperature=0.5,
            max_tokens=1024
        )
        self.client = LLMClient(self.endpoint)

    def tearDown(self):
        """Clean up"""
        if hasattr(self, 'client'):
            self.client.stop()

    @patch('libs.llm_stream.api.requests.Session')
    def test_test_connection_success(self, mock_session):
        """Test successful connection check"""
        # Mock successful response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_session.return_value.get.return_value = mock_response

        client = LLMClient(self.endpoint)
        result = client.test_connection()

        self.assertTrue(result)
        mock_session.return_value.get.assert_called_once()

    @patch('libs.llm_stream.api.requests.Session')
    def test_test_connection_failure(self, mock_session):
        """Test failed connection check"""
        # Mock connection error
        mock_session.return_value.get.side_effect = Exception("Connection refused")

        client = LLMClient(self.endpoint)
        result = client.test_connection()

        self.assertFalse(result)

    @patch('libs.llm_stream.api.sseclient')
    @patch('libs.llm_stream.api.requests.Session')
    def test_send_sync_with_mock(self, mock_session, mock_sse):
        """Test synchronous send with mocked response"""
        # Mock successful streaming response
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_session.return_value.post.return_value = mock_response

        # Mock SSE client
        mock_sse.SSEClient.return_value = MockSSEClient(mock_response)

        client = LLMClient(self.endpoint)
        response = client.send_sync("Test message")

        self.assertEqual(response, "Hello world")
        mock_session.return_value.post.assert_called_once()

    @patch('libs.llm_stream.api.sseclient')
    @patch('libs.llm_stream.api.requests.Session')
    def test_streaming_with_callbacks(self, mock_session, mock_sse):
        """Test streaming with callbacks"""
        # Mock successful streaming response
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_session.return_value.post.return_value = mock_response

        # Mock SSE client
        mock_sse.SSEClient.return_value = MockSSEClient(mock_response)

        # Tracking variables
        received_tokens = []
        status_updates = []
        complete_event = threading.Event()

        def token_callback(token: str, is_complete: bool):
            if not is_complete:
                received_tokens.append(token)
            else:
                complete_event.set()

        def status_callback(status: ConnectionStatus):
            status_updates.append(status)

        client = LLMClient(self.endpoint)
        client.send("Test", token_callback, status_callback)

        # Wait for completion
        self.assertTrue(complete_event.wait(timeout=5))

        # Verify callbacks were called
        self.assertEqual(received_tokens, ["Hello", " ", "world"])
        self.assertIn(ConnectionStatus.CONNECTING, status_updates)
        self.assertIn(ConnectionStatus.STREAMING, status_updates)
        self.assertIn(ConnectionStatus.COMPLETED, status_updates)

    @patch('libs.llm_stream.api.sseclient')
    @patch('libs.llm_stream.api.requests.Session')
    def test_response_metadata(self, mock_session, mock_sse):
        """Test response metadata collection"""
        # Mock successful streaming response
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_session.return_value.post.return_value = mock_response

        # Mock SSE client
        mock_sse.SSEClient.return_value = MockSSEClient(mock_response)

        client = LLMClient(self.endpoint)
        response = client.send_sync("Test")

        # Check metadata
        metadata = client.get_last_response()
        self.assertTrue(metadata.is_complete)
        self.assertEqual(metadata.content, "Hello world")
        self.assertEqual(metadata.tokens_generated, 3)  # Hello, space, world
        self.assertGreater(metadata.time_elapsed, 0)

    @patch('libs.llm_stream.api.requests.Session')
    def test_error_handling(self, mock_session):
        """Test error handling in streaming"""
        # Mock request exception
        mock_session.return_value.post.side_effect = Exception("Network error")

        error_received = threading.Event()
        error_message = []

        def error_callback(token: str, is_complete: bool):
            if is_complete and "Error" in token:
                error_message.append(token)
                error_received.set()

        client = LLMClient(self.endpoint)
        client.send("Test", error_callback)

        # Should receive error
        self.assertTrue(error_received.wait(timeout=5))
        self.assertTrue(any("Network error" in msg for msg in error_message))

    def test_stop_functionality(self):
        """Test stop method"""
        client = LLMClient(self.endpoint)

        # Initial status
        self.assertEqual(client.check_status(), ConnectionStatus.DISCONNECTED)

        # Stop should set disconnected status
        client.stop()
        self.assertEqual(client.check_status(), ConnectionStatus.DISCONNECTED)
        self.assertTrue(client._stop_flag.is_set())

    @patch('libs.llm_stream.api.sseclient')
    @patch('libs.llm_stream.api.requests.Session')
    def test_message_formatting(self, mock_session, mock_sse):
        """Test message formatting for different input types"""
        # Mock successful response
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_session.return_value.post.return_value = mock_response
        mock_sse.SSEClient.return_value = MockSSEClient(mock_response)

        client = LLMClient(self.endpoint)

        # Test string input
        client.send_sync("Simple string")
        call_args = mock_session.return_value.post.call_args
        payload = call_args[1]['json']
        self.assertEqual(payload['messages'][0]['role'], 'user')
        self.assertEqual(payload['messages'][0]['content'], 'Simple string')

        # Test message list input
        messages = [
            {"role": "system", "content": "System prompt"},
            {"role": "user", "content": "User message"}
        ]
        client.send_sync(messages)
        call_args = mock_session.return_value.post.call_args
        payload = call_args[1]['json']
        self.assertEqual(len(payload['messages']), 2)
        self.assertEqual(payload['messages'][0]['role'], 'system')

    @patch('libs.llm_stream.api.sseclient')
    @patch('libs.llm_stream.api.requests.Session')
    def test_endpoint_configuration(self, mock_session, mock_sse):
        """Test endpoint configuration in requests"""
        # Mock successful response
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_session.return_value.post.return_value = mock_response
        mock_sse.SSEClient.return_value = MockSSEClient(mock_response)

        # Custom endpoint
        custom_endpoint = LLMEndpoint(
            host="custom.host",
            port=9999,
            path="/custom/path",
            model="custom-model",
            temperature=0.9,
            max_tokens=2048
        )
        client = LLMClient(custom_endpoint)
        client.send_sync("Test")

        # Verify request configuration
        call_args = mock_session.return_value.post.call_args
        self.assertEqual(call_args[0][0], "http://custom.host:9999/custom/path")

        payload = call_args[1]['json']
        self.assertEqual(payload['model'], 'custom-model')
        self.assertEqual(payload['temperature'], 0.9)
        self.assertEqual(payload['max_tokens'], 2048)
        self.assertTrue(payload['stream'])

    @patch('libs.llm_stream.api.sseclient')
    @patch('libs.llm_stream.api.requests.Session')
    def test_json_parsing_errors(self, mock_session, mock_sse):
        """Test handling of malformed JSON in SSE stream"""
        # Mock response with bad JSON
        mock_response = Mock()
        mock_response.raise_for_status = Mock()
        mock_session.return_value.post.return_value = mock_response

        # Create mock SSE client with invalid JSON
        class BadSSEClient:
            def events(self):
                yield Mock(data='{"invalid json')
                yield Mock(data='[DONE]')

        mock_sse.SSEClient.return_value = BadSSEClient()

        client = LLMClient(self.endpoint)
        response = client.send_sync("Test")

        # Should handle error gracefully
        self.assertEqual(response, "")  # No valid tokens parsed


class TestConvenienceFunctions(unittest.TestCase):
    """Test convenience functions"""

    @patch('libs.llm_stream.api.LLMClient')
    def test_send_function(self, mock_client_class):
        """Test send convenience function"""
        # Mock client instance
        mock_client = Mock()
        mock_client.send_sync.return_value = "Test response"
        mock_client_class.return_value = mock_client

        # Test basic send
        response = send("Test message")
        self.assertEqual(response, "Test response")
        mock_client.send_sync.assert_called_once_with("Test message")

        # Test with callback
        callback_called = []

        def callback(resp):
            callback_called.append(resp)

        response = send("Test", on_complete=callback)
        self.assertEqual(response, "Test response")
        self.assertEqual(callback_called, ["Test response"])

    @patch('libs.llm_stream.api.LLMClient')
    def test_stream_function(self, mock_client_class):
        """Test stream convenience function"""
        # Mock client instance
        mock_client = Mock()
        mock_client_class.return_value = mock_client

        # Callbacks
        def token_cb(token, done):
            pass

        def status_cb(status):
            pass

        # Test stream
        stream("Test message", token_cb, on_status=status_cb)

        mock_client.send.assert_called_once_with("Test message", token_cb, status_cb)

    @patch('libs.llm_stream.api.LLMClient')
    def test_test_function(self, mock_client_class):
        """Test test convenience function"""
        # Mock client instance
        mock_client = Mock()
        mock_client.test_connection.return_value = True
        mock_client_class.return_value = mock_client

        # Test connection check
        result = test()
        self.assertTrue(result)
        mock_client.test_connection.assert_called_once()

        # Test with custom endpoint
        endpoint = LLMEndpoint(host="custom", port=1234)
        result = test(endpoint)
        self.assertTrue(result)


class TestLLMEndpoint(unittest.TestCase):
    """Test LLMEndpoint configuration"""

    def test_default_values(self):
        """Test default endpoint values"""
        endpoint = LLMEndpoint()
        self.assertEqual(endpoint.host, "localhost")
        self.assertEqual(endpoint.port, 8080)
        self.assertEqual(endpoint.path, "/v1/chat/completions")
        self.assertEqual(endpoint.temperature, 0.7)
        self.assertEqual(endpoint.max_tokens, 2048)
        self.assertEqual(endpoint.timeout, 60)
        self.assertEqual(endpoint.retry_attempts, 3)

    def test_url_property(self):
        """Test URL generation"""
        endpoint = LLMEndpoint(host="api.test", port=443, path="/chat")
        self.assertEqual(endpoint.url, "http://api.test:443/chat")

    def test_from_url(self):
        """Test creating endpoint from URL"""
        endpoint = LLMEndpoint.from_url(
            "http://api.example.com:8888/v2/completions",
            temperature=0.8,
            max_tokens=1024
        )
        self.assertEqual(endpoint.host, "api.example.com")
        self.assertEqual(endpoint.port, 8888)
        self.assertEqual(endpoint.path, "/v2/completions")
        self.assertEqual(endpoint.temperature, 0.8)
        self.assertEqual(endpoint.max_tokens, 1024)

    def test_with_model(self):
        """Test creating endpoint with model"""
        original = LLMEndpoint(temperature=0.5)
        modified = original.with_model("gpt-4")

        # Check modified endpoint
        self.assertEqual(modified.model, "gpt-4")
        self.assertEqual(modified.temperature, 0.5)

        # Check original unchanged
        self.assertIsNone(original.model)


def run_tests(verbose=True):
    """Run all mocked tests"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestLLMStreamMocked))
    suite.addTests(loader.loadTestsFromTestCase(TestConvenienceFunctions))
    suite.addTests(loader.loadTestsFromTestCase(TestLLMEndpoint))

    # Run tests
    runner = unittest.TextTestRunner(verbosity=2 if verbose else 1)
    result = runner.run(suite)

    return result.wasSuccessful()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Mock tests for llm_stream API")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    parser.add_argument("-q", "--quiet", action="store_true", help="Minimal output")
    args = parser.parse_args()

    success = run_tests(verbose=not args.quiet)
    sys.exit(0 if success else 1)