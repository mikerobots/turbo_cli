"""
Simplified LLM API

Core functionality: send data, check status, receive responses with callbacks.
"""

from typing import Optional, List, Dict, Any, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
import threading
import time
import requests
import json
try:
    import sseclient
except ImportError:
    # SSE client not installed, streaming will be limited
    sseclient = None

from libs.common_types.llm_types import LLMEndpoint
from base import get_logger


# Response types

class ConnectionStatus(Enum):
    """Status of LLM connection"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    STREAMING = "streaming"
    ERROR = "error"
    COMPLETED = "completed"


@dataclass
class LLMResponse:
    """
    Response from LLM with metadata

    Attributes:
        content: The response text
        is_complete: Whether the response is complete
        tokens_generated: Number of tokens generated
        time_elapsed: Time taken in seconds
        metadata: Additional response metadata
    """
    content: str = ""
    is_complete: bool = False
    tokens_generated: int = 0
    time_elapsed: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


# Type aliases for callbacks
ResponseCallback = Callable[[str, bool], None]
"""
Callback for handling responses
Args:
    token: The token/chunk received
    is_complete: Whether this is the final token
"""

CompletionCallback = Callable[[str], None]
"""
Callback for handling complete response
Args:
    full_response: The complete assembled response text
"""

StatusCallback = Callable[[ConnectionStatus], None]
"""
Callback for status updates
Args:
    status: Current connection status
"""


class LLMClient:
    """
    Simplified LLM client with callback-based responses

    Example:
        >>> def on_token(token: str, is_complete: bool):
        ...     print(token, end="" if not is_complete else "\n")
        ...     if is_complete:
        ...         print("Done!")
        ...
        >>> def on_status(status: ConnectionStatus):
        ...     print(f"Status: {status.value}")
        ...
        >>> client = LLMClient()
        >>> client.send("Hello!", on_token, on_status)
    """

    def __init__(self, endpoint: Optional[LLMEndpoint] = None):
        """
        Initialize LLM client

        Args:
            endpoint: LLM endpoint configuration (uses defaults if None)
        """
        self.endpoint = endpoint or LLMEndpoint()
        self.status = ConnectionStatus.DISCONNECTED
        self.logger = get_logger()
        self._current_response = LLMResponse()
        self._session = requests.Session()
        self._stop_flag = threading.Event()

    def send(
        self,
        data: Union[str, List[Dict[str, str]]],
        response_callback: ResponseCallback,
        status_callback: Optional[StatusCallback] = None,
        completion_callback: Optional[CompletionCallback] = None
    ) -> None:
        """
        Send data to LLM and receive response via callbacks

        Args:
            data: Message string or list of message dicts
            response_callback: Called for each token (token, is_complete)
            status_callback: Optional callback for status updates
            completion_callback: Optional callback for complete response

        Example:
            >>> # Simple string message
            >>> client.send(
            ...     "What is 2+2?",
            ...     lambda token, done: print(token)
            ... )

            >>> # Full conversation
            >>> messages = [
            ...     {"role": "system", "content": "You are helpful"},
            ...     {"role": "user", "content": "Hello!"}
            ... ]
            >>> client.send(messages, on_token, on_status)
        """
        # Start in a thread to not block
        thread = threading.Thread(
            target=self._send_internal,
            args=(data, response_callback, status_callback, completion_callback)
        )
        thread.daemon = True
        thread.start()

    def _send_internal(
        self,
        data: Union[str, List[Dict[str, str]]],
        response_callback: ResponseCallback,
        status_callback: Optional[StatusCallback],
        completion_callback: Optional[CompletionCallback]
    ) -> None:
        """Internal method to handle sending and streaming"""
        try:
            # Update status
            self._update_status(ConnectionStatus.CONNECTING, status_callback)

            # Prepare messages
            if isinstance(data, str):
                messages = [{"role": "user", "content": data}]
            else:
                messages = data

            # Prepare request
            payload = {
                "messages": messages,
                "stream": True,
                "temperature": self.endpoint.temperature,
                "max_tokens": self.endpoint.max_tokens
            }
            if self.endpoint.model:
                payload["model"] = self.endpoint.model

            # Start streaming
            self._update_status(ConnectionStatus.STREAMING, status_callback)
            start_time = time.time()

            # Use tuple for (connection_timeout, read_timeout)
            # Connection timeout: 30s, Read timeout: None (no timeout while streaming)
            response = self._session.post(
                self.endpoint.url,
                json=payload,
                stream=True,
                timeout=(30, None),
                headers={"Accept": "text/event-stream"}
            )
            response.raise_for_status()

            # Process SSE stream
            client = sseclient.SSEClient(response)
            tokens = []

            for event in client.events():
                if self._stop_flag.is_set():
                    break

                if event.data == "[DONE]":
                    break

                try:
                    data = json.loads(event.data)

                    # Extract token based on format
                    token = None
                    if "choices" in data and len(data["choices"]) > 0:
                        # OpenAI format
                        delta = data["choices"][0].get("delta", {})
                        token = delta.get("content", "")
                    elif "content" in data:
                        # Simple format
                        token = data["content"]

                    if token:
                        tokens.append(token)
                        response_callback(token, False)

                except json.JSONDecodeError:
                    self.logger.log_error(f"Failed to parse SSE data: {event.data}")

            # Complete response
            full_response = "".join(tokens)
            self._current_response = LLMResponse(
                content=full_response,
                is_complete=True,
                tokens_generated=len(tokens),
                time_elapsed=time.time() - start_time
            )

            # Send completion callbacks
            response_callback("", True)  # For backward compatibility
            if completion_callback:
                completion_callback(full_response)
            self._update_status(ConnectionStatus.COMPLETED, status_callback)

        except requests.exceptions.RequestException as e:
            self.logger.log_error(f"Request failed: {e}")
            self._update_status(ConnectionStatus.ERROR, status_callback)
            response_callback(f"Error: {str(e)}", True)

        except Exception as e:
            self.logger.log_error(f"Unexpected error: {e}")
            self._update_status(ConnectionStatus.ERROR, status_callback)
            response_callback(f"Error: {str(e)}", True)

    def send_sync(
        self,
        data: Union[str, List[Dict[str, str]]]
    ) -> str:
        """
        Send data synchronously and return complete response

        Args:
            data: Message string or list of message dicts

        Returns:
            Complete response string

        Example:
            >>> response = client.send_sync("What is 2+2?")
            >>> print(response)  # "2+2 equals 4"
        """
        result = []
        complete = threading.Event()

        def callback(token: str, is_complete: bool):
            if not is_complete:
                result.append(token)
            else:
                complete.set()

        self.send(data, callback)
        complete.wait(timeout=self.endpoint.timeout)

        return "".join(result)

    def check_status(self) -> ConnectionStatus:
        """
        Get current connection status

        Returns:
            Current ConnectionStatus

        Example:
            >>> status = client.check_status()
            >>> if status == ConnectionStatus.STREAMING:
            ...     print("Currently streaming...")
        """
        return self.status

    def test_connection(self) -> bool:
        """
        Test if the LLM endpoint is reachable

        Returns:
            True if connection successful

        Example:
            >>> if client.test_connection():
            ...     print("Server is ready!")
        """
        try:
            # Try to get server info
            test_url = f"http://{self.endpoint.host}:{self.endpoint.port}/v1/models"
            response = self._session.get(test_url, timeout=5)
            return response.status_code == 200
        except:
            return False

    def stop(self) -> None:
        """
        Stop any ongoing streaming

        Example:
            >>> client.stop()  # Interrupts current streaming
        """
        self._stop_flag.set()
        self.status = ConnectionStatus.DISCONNECTED

    def get_last_response(self) -> LLMResponse:
        """
        Get metadata about the last response

        Returns:
            LLMResponse object with details about last response

        Example:
            >>> response = client.get_last_response()
            >>> print(f"Generated {response.tokens_generated} tokens")
            >>> print(f"Took {response.time_elapsed:.2f} seconds")
        """
        return self._current_response

    def _update_status(
        self,
        status: ConnectionStatus,
        callback: Optional[StatusCallback]
    ) -> None:
        """Update status and call callback if provided"""
        self.status = status
        if callback:
            callback(status)


# Convenience functions for simple use cases

def send(
    message: str,
    endpoint: Optional[LLMEndpoint] = None,
    on_complete: Optional[Callable[[str], None]] = None
) -> str:
    """
    Simple one-shot send with optional completion callback

    Args:
        message: Message to send
        endpoint: Optional endpoint configuration
        on_complete: Optional callback when complete

    Returns:
        Complete response string

    Example:
        >>> response = send("What is 2+2?")
        >>> print(response)

        >>> # With callback
        >>> send(
        ...     "Tell me a joke",
        ...     on_complete=lambda r: print(f"Got: {r}")
        ... )
    """
    client = LLMClient(endpoint)
    response = client.send_sync(message)

    if on_complete:
        on_complete(response)

    return response


def stream(
    message: str,
    on_token: ResponseCallback,
    endpoint: Optional[LLMEndpoint] = None,
    on_status: Optional[StatusCallback] = None,
    on_complete: Optional[CompletionCallback] = None
) -> None:
    """
    Stream a response with callbacks

    Args:
        message: Message to send
        on_token: Callback for each token (token, is_complete)
        endpoint: Optional endpoint configuration
        on_status: Optional status callback
        on_complete: Optional callback for complete response

    Example:
        >>> def print_token(token: str, done: bool):
        ...     print(token, end="" if not done else "\n")
        ...     if done:
        ...         print("Finished!")
        ...
        >>> stream("Tell me a story", print_token)
    """
    client = LLMClient(endpoint)
    client.send(message, on_token, on_status, on_complete)


def test(endpoint: Optional[LLMEndpoint] = None) -> bool:
    """
    Test if an LLM endpoint is available

    Args:
        endpoint: Optional endpoint to test

    Returns:
        True if endpoint is reachable

    Example:
        >>> if test():
        ...     print("Default endpoint is available")
        ...
        >>> custom = LLMEndpoint(host="myserver", port=8080)
        >>> if test(custom):
        ...     print("Custom endpoint is available")
    """
    client = LLMClient(endpoint)
    return client.test_connection()


# Export the simplified interface
__all__ = [
    # Core client
    'LLMClient',

    # Simple functions
    'send',
    'stream',
    'test',

    # Types (re-exported from libs.common_types)
    'LLMEndpoint',
    'ConnectionStatus',
    'LLMResponse',
    'ResponseCallback',
    'CompletionCallback',
    'StatusCallback'
]