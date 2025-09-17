"""
LLM Client for llama.cpp Server Communication

This module provides a client for communicating with llama.cpp-based servers
with support for Server-Sent Events (SSE) streaming.
"""

import json
import requests
try:
    import sseclient
except ImportError:
    sseclient = None
from typing import Optional, Dict, Any, Generator, Callable, List
from dataclasses import dataclass, field
from enum import Enum
import time
import threading
from queue import Queue
import logging
from pathlib import Path


class ResponseFormat(Enum):
    """Response format types"""
    COMPLETION = "completion"
    CHAT = "chat"


@dataclass
class LLMConfig:
    """Configuration for LLM client"""
    host: str = "localhost"
    port: int = 8080
    endpoint: str = "/v1/chat/completions"
    completion_endpoint: str = "/completion"
    model: str = "default"
    temperature: float = 0.7
    max_tokens: int = 2048
    top_p: float = 0.95
    top_k: int = 40
    repeat_penalty: float = 1.1
    stream: bool = True
    timeout: int = 60
    retry_attempts: int = 3
    retry_delay: float = 1.0
    system_prompt_file: Optional[str] = None
    system_prompt: Optional[str] = None
    
    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> 'LLMConfig':
        """Create config from dictionary"""
        return cls(**{k: v for k, v in config_dict.items() if k in cls.__dataclass_fields__})


@dataclass
class Message:
    """Chat message"""
    role: str  # "system", "user", "assistant"
    content: str
    
    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary"""
        return {"role": self.role, "content": self.content}


class LLMClient:
    """
    Client for communicating with llama.cpp server
    
    Supports both completion and chat endpoints with SSE streaming.
    """
    
    def __init__(self, config: Optional[LLMConfig] = None):
        """
        Initialize LLM client
        
        Args:
            config: LLM configuration (will load from config.json if not provided)
        """
        if config is None:
            config = self._load_config_from_file()
        
        self.config = config
        self.base_url = f"http://{config.host}:{config.port}"
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "text/event-stream" if config.stream else "application/json"
        })
        
        # For managing streaming
        self._stop_streaming = threading.Event()
        self._current_stream = None
        
        # Setup logging with logs folder
        self._setup_logger()
        
        # Load system prompt if configured
        self._load_system_prompt()
        
    def _load_system_prompt(self):
        """Load system prompt from markdown file if configured"""
        if self.config.system_prompt_file:
            prompt_file = Path(self.config.system_prompt_file)
            if prompt_file.exists():
                try:
                    self.config.system_prompt = prompt_file.read_text(encoding='utf-8')
                    self.logger.info(f"Loaded system prompt from {prompt_file}")
                except Exception as e:
                    self.logger.error(f"Failed to load system prompt from {prompt_file}: {e}")
            else:
                self.logger.warning(f"System prompt file not found: {prompt_file}")
        
    def _setup_logger(self):
        """Setup logger to write to logs folder"""
        # Create logs directory if it doesn't exist
        log_dir = Path("logs")
        log_dir.mkdir(exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger(__name__)
        
        # Only add handler if logger doesn't have one already
        if not self.logger.handlers:
            self.logger.setLevel(logging.INFO)
            
            # Create file handler
            log_file = log_dir / "llm_client.log"
            file_handler = logging.FileHandler(log_file)
            file_handler.setLevel(logging.INFO)
            
            # Create formatter
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(formatter)
            
            # Add handler to logger
            self.logger.addHandler(file_handler)
            
            # Log initialization
            self.logger.info(f"LLM Client initialized - Server: {self.config.host}:{self.config.port}")
        
    def _load_config_from_file(self) -> LLMConfig:
        """Load configuration from config.json"""
        try:
            from base import Config
            config = Config()
            
            # Get LLM server settings from config
            llm_settings = config.get_section("llm_server") or {}
            
            # Create LLMConfig from settings
            return LLMConfig(
                host=llm_settings.get("host", "localhost"),
                port=llm_settings.get("port", 8080),
                endpoint=llm_settings.get("endpoint", "/v1/chat/completions"),
                completion_endpoint=llm_settings.get("completion_endpoint", "/completion"),
                model=llm_settings.get("model", "default"),
                temperature=llm_settings.get("temperature", 0.7),
                max_tokens=llm_settings.get("max_tokens", 2048),
                top_p=llm_settings.get("top_p", 0.95),
                top_k=llm_settings.get("top_k", 40),
                repeat_penalty=llm_settings.get("repeat_penalty", 1.1),
                stream=llm_settings.get("stream", True),
                timeout=llm_settings.get("timeout", 60),
                retry_attempts=llm_settings.get("retry_attempts", 3),
                retry_delay=llm_settings.get("retry_delay", 1.0),
                system_prompt_file=llm_settings.get("system_prompt_file", "system_prompt.md")
            )
        except ImportError:
            # Fallback to default config if base module not available
            return LLMConfig()
        except Exception as e:
            self.logger.warning(f"Failed to load config from file: {e}")
            return LLMConfig()
    
    def test_connection(self) -> bool:
        """
        Test connection to the LLM server
        
        Returns:
            True if server is reachable, False otherwise
        """
        try:
            response = self.session.get(
                f"{self.base_url}/health",
                timeout=5
            )
            if response.status_code == 200:
                self.logger.info("Successfully connected to LLM server")
                return True
        except:
            try:
                # Try alternative health endpoint
                response = self.session.get(
                    f"{self.base_url}/",
                    timeout=5
                )
                if response.status_code == 200:
                    self.logger.info("Successfully connected to LLM server (alternative endpoint)")
                    return True
            except Exception as e:
                self.logger.error(f"Failed to connect to LLM server: {e}")
                return False
        
        self.logger.warning(f"Failed to connect to LLM server at {self.base_url}")
        return False
    
    def complete(
        self,
        prompt: str,
        stream_callback: Optional[Callable[[str], None]] = None,
        **kwargs
    ) -> str:
        """
        Generate completion for a prompt
        
        Args:
            prompt: The prompt text
            stream_callback: Optional callback for streaming tokens
            **kwargs: Additional parameters to override config
            
        Returns:
            Complete generated text
        """
        # Prepare request payload
        payload = {
            "prompt": prompt,
            "temperature": kwargs.get("temperature", self.config.temperature),
            "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
            "top_p": kwargs.get("top_p", self.config.top_p),
            "top_k": kwargs.get("top_k", self.config.top_k),
            "repeat_penalty": kwargs.get("repeat_penalty", self.config.repeat_penalty),
            "stream": kwargs.get("stream", self.config.stream and stream_callback is not None)
        }
        
        # Add stop sequences if provided
        if "stop" in kwargs:
            payload["stop"] = kwargs["stop"]
        
        url = f"{self.base_url}{self.config.completion_endpoint}"
        
        if payload["stream"] and stream_callback:
            return self._stream_completion(url, payload, stream_callback)
        else:
            return self._complete_sync(url, payload)
    
    def chat(
        self,
        messages: List[Message],
        stream_callback: Optional[Callable[[str], None]] = None,
        **kwargs
    ) -> str:
        """
        Generate chat completion
        
        Args:
            messages: List of chat messages
            stream_callback: Optional callback for streaming tokens
            **kwargs: Additional parameters to override config
            
        Returns:
            Generated assistant message
        """
        # Prepare request payload
        payload = {
            "messages": [msg.to_dict() for msg in messages],
            "model": kwargs.get("model", self.config.model),
            "temperature": kwargs.get("temperature", self.config.temperature),
            "max_tokens": kwargs.get("max_tokens", self.config.max_tokens),
            "top_p": kwargs.get("top_p", self.config.top_p),
            "stream": kwargs.get("stream", self.config.stream and stream_callback is not None)
        }
        
        # Add optional parameters
        if "stop" in kwargs:
            payload["stop"] = kwargs["stop"]
        if "presence_penalty" in kwargs:
            payload["presence_penalty"] = kwargs["presence_penalty"]
        if "frequency_penalty" in kwargs:
            payload["frequency_penalty"] = kwargs["frequency_penalty"]
        
        url = f"{self.base_url}{self.config.endpoint}"
        
        if payload["stream"] and stream_callback:
            return self._stream_chat(url, payload, stream_callback)
        else:
            return self._chat_sync(url, payload)
    
    def _complete_sync(self, url: str, payload: Dict[str, Any]) -> str:
        """Synchronous completion request"""
        for attempt in range(self.config.retry_attempts):
            try:
                response = self.session.post(
                    url,
                    json=payload,
                    timeout=self.config.timeout
                )
                response.raise_for_status()
                
                data = response.json()
                return data.get("content", "")
                
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Request failed (attempt {attempt + 1}): {e}")
                if attempt < self.config.retry_attempts - 1:
                    time.sleep(self.config.retry_delay)
                else:
                    raise
    
    def _chat_sync(self, url: str, payload: Dict[str, Any]) -> str:
        """Synchronous chat request"""
        for attempt in range(self.config.retry_attempts):
            try:
                response = self.session.post(
                    url,
                    json=payload,
                    timeout=self.config.timeout
                )
                response.raise_for_status()
                
                data = response.json()
                # Handle OpenAI-style response
                if "choices" in data and data["choices"]:
                    return data["choices"][0]["message"]["content"]
                # Handle direct response
                elif "content" in data:
                    return data["content"]
                else:
                    return ""
                    
            except requests.exceptions.RequestException as e:
                self.logger.warning(f"Request failed (attempt {attempt + 1}): {e}")
                if attempt < self.config.retry_attempts - 1:
                    time.sleep(self.config.retry_delay)
                else:
                    raise
    
    def _stream_completion(
        self,
        url: str,
        payload: Dict[str, Any],
        stream_callback: Callable[[str], None]
    ) -> str:
        """Stream completion with SSE"""
        self._stop_streaming.clear()
        full_response = []

        try:
            # Use tuple for (connection_timeout, read_timeout)
            # Connection timeout: 30s, Read timeout: None (no timeout while streaming)
            response = self.session.post(
                url,
                json=payload,
                stream=True,
                timeout=(30, None)
            )
            response.raise_for_status()
            
            # Create SSE client
            client = sseclient.SSEClient(response)
            self._current_stream = client
            
            for event in client.events():
                if self._stop_streaming.is_set():
                    break
                    
                if event.data:
                    try:
                        data = json.loads(event.data)
                        
                        # Handle llama.cpp completion format
                        if "content" in data:
                            token = data["content"]
                            full_response.append(token)
                            stream_callback(token)
                            
                        # Check for stop condition
                        if data.get("stop", False):
                            break
                            
                    except json.JSONDecodeError:
                        # Handle raw text events
                        if event.data != "[DONE]":
                            full_response.append(event.data)
                            stream_callback(event.data)
                            
        except Exception as e:
            self.logger.error(f"Streaming error: {e}")
            raise
        finally:
            self._current_stream = None
            
        return "".join(full_response)
    
    def _stream_chat(
        self,
        url: str,
        payload: Dict[str, Any],
        stream_callback: Callable[[str], None]
    ) -> str:
        """Stream chat completion with SSE"""
        self._stop_streaming.clear()
        full_response = []

        self.logger.info(f"Starting streaming chat request to {url}")

        try:
            # Use tuple for (connection_timeout, read_timeout)
            # Connection timeout: 30s, Read timeout: None (no timeout while streaming)
            response = self.session.post(
                url,
                json=payload,
                stream=True,
                timeout=(30, None)
            )
            response.raise_for_status()
            
            # Create SSE client
            client = sseclient.SSEClient(response)
            self._current_stream = client
            
            for event in client.events():
                if self._stop_streaming.is_set():
                    break
                    
                if event.data:
                    try:
                        # Skip [DONE] marker
                        if event.data == "[DONE]":
                            break
                            
                        data = json.loads(event.data)
                        
                        # Handle OpenAI-style streaming format
                        if "choices" in data and data["choices"]:
                            choice = data["choices"][0]
                            if "delta" in choice:
                                delta = choice["delta"]
                                if "content" in delta and delta["content"]:
                                    token = delta["content"]
                                    full_response.append(token)
                                    stream_callback(token)
                            
                            # Check for finish reason
                            if choice.get("finish_reason"):
                                break
                                
                        # Handle llama.cpp direct format
                        elif "content" in data:
                            token = data["content"]
                            full_response.append(token)
                            stream_callback(token)
                            
                    except json.JSONDecodeError as e:
                        self.logger.debug(f"Failed to parse SSE data: {e}")
                        
        except Exception as e:
            self.logger.error(f"Streaming error: {e}")
            raise
        finally:
            self._current_stream = None
        
        response_text = "".join(full_response)
        self.logger.info(f"Streaming completed. Response length: {len(response_text)} chars")
        return response_text
    
    def stop_streaming(self):
        """Stop current streaming operation"""
        self._stop_streaming.set()
        if self._current_stream:
            try:
                self._current_stream.close()
            except:
                pass
    
    def get_system_prompt(self) -> Optional[str]:
        """Get the configured system prompt"""
        return self.config.system_prompt
    
    def create_messages(
        self,
        user_prompt: str,
        system_prompt: Optional[str] = None,
        history: Optional[List[Message]] = None
    ) -> List[Message]:
        """
        Helper to create message list for chat
        
        Args:
            user_prompt: The user's message
            system_prompt: Optional system prompt (uses configured prompt if not provided)
            history: Optional conversation history
            
        Returns:
            List of messages ready for chat endpoint
        """
        messages = []
        
        # Use provided system prompt or fall back to configured one
        prompt = system_prompt if system_prompt is not None else self.config.system_prompt
        
        if prompt:
            messages.append(Message("system", prompt))
            
        if history:
            messages.extend(history)
            
        messages.append(Message("user", user_prompt))
        
        return messages
    
    def close(self):
        """Close the client session"""
        self.session.close()
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()


# Convenience function for quick testing
def test_llm_server(host: str = "localhost", port: int = 8080) -> bool:
    """
    Test if LLM server is accessible
    
    Args:
        host: Server host
        port: Server port
        
    Returns:
        True if server is accessible
    """
    config = LLMConfig(host=host, port=port)
    client = LLMClient(config)
    return client.test_connection()