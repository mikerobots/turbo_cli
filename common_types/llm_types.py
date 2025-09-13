"""
Common LLM endpoint configuration type

Provides shared configuration type for LLM endpoints across the system.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class LLMEndpoint:
    """
    Configuration for an LLM endpoint

    This is a common type used across the system for configuring
    connections to LLM servers.

    Attributes:
        host: Server hostname
        port: Server port
        path: API endpoint path
        model: Optional model name
        temperature: Generation temperature (0.0-1.0)
        max_tokens: Maximum tokens to generate
        timeout: Connection timeout in seconds
        retry_attempts: Number of retry attempts on failure

    Example:
        >>> endpoint = LLMEndpoint(
        ...     host="localhost",
        ...     port=8080,
        ...     path="/v1/chat/completions"
        ... )
        >>> print(endpoint.url)  # http://localhost:8080/v1/chat/completions
    """
    host: str = "localhost"
    port: int = 8080
    path: str = "/v1/chat/completions"

    # Optional model configuration
    model: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 2048

    # Connection settings
    timeout: int = 60
    retry_attempts: int = 3

    @property
    def url(self) -> str:
        """Get the full endpoint URL"""
        return f"http://{self.host}:{self.port}{self.path}"

    @classmethod
    def from_url(cls, url: str, **kwargs) -> 'LLMEndpoint':
        """
        Create endpoint from URL

        Args:
            url: Full URL to parse
            **kwargs: Additional configuration parameters

        Returns:
            LLMEndpoint instance

        Example:
            >>> endpoint = LLMEndpoint.from_url("http://localhost:8080/v1/chat")
            >>> print(endpoint.host)  # localhost
            >>> print(endpoint.port)  # 8080
            >>> print(endpoint.path)  # /v1/chat
        """
        from urllib.parse import urlparse
        parsed = urlparse(url)
        return cls(
            host=parsed.hostname or "localhost",
            port=parsed.port or 8080,
            path=parsed.path or "/",
            **kwargs
        )

    def with_model(self, model: str) -> 'LLMEndpoint':
        """
        Create a copy with a different model

        Args:
            model: Model name to use

        Returns:
            New LLMEndpoint instance with updated model

        Example:
            >>> endpoint = LLMEndpoint()
            >>> gpt4_endpoint = endpoint.with_model("gpt-4")
        """
        return LLMEndpoint(
            host=self.host,
            port=self.port,
            path=self.path,
            model=model,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            timeout=self.timeout,
            retry_attempts=self.retry_attempts
        )