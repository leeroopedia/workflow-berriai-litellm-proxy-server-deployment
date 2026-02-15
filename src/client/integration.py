"""
Client integration for LiteLLM Proxy.

Demonstrates how to connect client applications to the proxy using the
OpenAI-compatible SDK. Clients point their base URL to the proxy server
and use a virtual API key for authentication.
"""

import json
import logging
import urllib.error
import urllib.request
from typing import Any, Dict, Iterator, List, Optional

logger = logging.getLogger(__name__)


class ProxyClient:
    """Lightweight client for interacting with a LiteLLM Proxy.

    Uses the standard OpenAI-compatible REST API. For production use,
    the official `openai` Python SDK is recommended with `base_url`
    pointed at the proxy.

    Example:
        >>> client = ProxyClient("http://localhost:4000", api_key="sk-my-key")
        >>> response = client.chat_completion(
        ...     model="gpt-4o",
        ...     messages=[{"role": "user", "content": "Hello!"}]
        ... )
        >>> print(response["choices"][0]["message"]["content"])
    """

    def __init__(
        self,
        proxy_url: str,
        api_key: str,
        timeout: int = 60,
    ) -> None:
        self.proxy_url = proxy_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def _request(
        self,
        method: str,
        path: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Make an authenticated request to the proxy.

        Args:
            method: HTTP method.
            path: API path (e.g., '/v1/chat/completions').
            data: Request body.

        Returns:
            Parsed JSON response.
        """
        url = f"{self.proxy_url}{path}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        body = json.dumps(data).encode("utf-8") if data else None
        req = urllib.request.Request(
            url, data=body, headers=headers, method=method
        )

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"HTTP {e.code} from {method} {path}: {error_body}"
            ) from e
        except urllib.error.URLError as e:
            raise RuntimeError(
                f"Connection failed to {url}: {e.reason}"
            ) from e

    def chat_completion(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        """Send a chat completion request.

        Args:
            model: Model name as configured in the proxy.
            messages: List of message dicts with 'role' and 'content'.
            temperature: Sampling temperature.
            max_tokens: Maximum tokens in the response.
            stream: Enable streaming (not supported by this lightweight client).
            **kwargs: Additional OpenAI-compatible parameters.

        Returns:
            OpenAI-compatible chat completion response.
        """
        data: Dict[str, Any] = {
            "model": model,
            "messages": messages,
        }
        if temperature is not None:
            data["temperature"] = temperature
        if max_tokens is not None:
            data["max_tokens"] = max_tokens
        if stream:
            data["stream"] = True
        data.update(kwargs)

        logger.info("Chat completion request: model=%s", model)
        return self._request("POST", "/v1/chat/completions", data)

    def embeddings(
        self,
        model: str,
        input_text: str,
    ) -> Dict[str, Any]:
        """Send an embeddings request.

        Args:
            model: Embedding model name.
            input_text: Text to embed.

        Returns:
            OpenAI-compatible embeddings response.
        """
        data = {"model": model, "input": input_text}
        return self._request("POST", "/v1/embeddings", data)

    def list_models(self) -> Dict[str, Any]:
        """List all models available on the proxy.

        Returns:
            OpenAI-compatible model list response.
        """
        return self._request("GET", "/v1/models")

    def health_check(self) -> bool:
        """Check if the proxy is healthy.

        Returns:
            True if the proxy health endpoint responds successfully.
        """
        try:
            self._request("GET", "/health/liveliness")
            return True
        except Exception:
            return False


def create_openai_client(
    proxy_url: str,
    api_key: str,
) -> Any:
    """Create an OpenAI SDK client configured for the proxy.

    This is the recommended approach for production use.

    Args:
        proxy_url: URL of the LiteLLM Proxy (e.g., 'http://localhost:4000').
        api_key: Virtual API key for authentication.

    Returns:
        openai.OpenAI client instance.

    Raises:
        ImportError: If the openai package is not installed.

    Example:
        >>> client = create_openai_client("http://localhost:4000", "sk-my-key")
        >>> response = client.chat.completions.create(
        ...     model="gpt-4o",
        ...     messages=[{"role": "user", "content": "Hello!"}]
        ... )
    """
    try:
        import openai
    except ImportError:
        raise ImportError(
            "openai package required. Install with: pip install openai"
        )

    return openai.OpenAI(
        api_key=api_key,
        base_url=f"{proxy_url.rstrip('/')}/v1",
    )
