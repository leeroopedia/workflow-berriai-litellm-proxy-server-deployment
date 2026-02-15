"""
API Key management for LiteLLM Proxy.

Provides a client for creating, listing, updating, and deleting
virtual API keys via the proxy's `/key/*` management endpoints.
Each key can have associated budgets, rate limits, model access
restrictions, and team membership.
"""

import json
import logging
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class KeyCreateRequest:
    """Parameters for creating a new API key.

    Attributes:
        models: List of model names this key can access. Empty means all.
        max_budget: Maximum spend limit for this key.
        duration: Key expiry duration (e.g., '30d', '24h').
        team_id: Team to associate this key with.
        user_id: User to associate this key with.
        key_alias: Human-readable alias for the key.
        metadata: Custom metadata dictionary.
        max_parallel_requests: Max concurrent requests allowed.
        tpm_limit: Tokens-per-minute limit.
        rpm_limit: Requests-per-minute limit.
    """

    models: List[str] = field(default_factory=list)
    max_budget: Optional[float] = None
    duration: Optional[str] = None
    team_id: Optional[str] = None
    user_id: Optional[str] = None
    key_alias: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    max_parallel_requests: Optional[int] = None
    tpm_limit: Optional[int] = None
    rpm_limit: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to request body dictionary, omitting None values."""
        data: Dict[str, Any] = {}
        if self.models:
            data["models"] = self.models
        if self.max_budget is not None:
            data["max_budget"] = self.max_budget
        if self.duration is not None:
            data["duration"] = self.duration
        if self.team_id is not None:
            data["team_id"] = self.team_id
        if self.user_id is not None:
            data["user_id"] = self.user_id
        if self.key_alias is not None:
            data["key_alias"] = self.key_alias
        if self.metadata:
            data["metadata"] = self.metadata
        if self.max_parallel_requests is not None:
            data["max_parallel_requests"] = self.max_parallel_requests
        if self.tpm_limit is not None:
            data["tpm_limit"] = self.tpm_limit
        if self.rpm_limit is not None:
            data["rpm_limit"] = self.rpm_limit
        return data


class KeyManager:
    """Client for managing LiteLLM Proxy virtual API keys.

    Communicates with the proxy's management endpoints to create,
    list, update, and delete keys.

    Example:
        >>> manager = KeyManager(
        ...     proxy_url="http://localhost:4000",
        ...     master_key="sk-1234"
        ... )
        >>> key_info = manager.create_key(
        ...     KeyCreateRequest(models=["gpt-4o"], max_budget=10.0)
        ... )
        >>> print(key_info["key"])
    """

    def __init__(
        self, proxy_url: str, master_key: str, timeout: int = 30
    ) -> None:
        self.proxy_url = proxy_url.rstrip("/")
        self.master_key = master_key
        self.timeout = timeout

    def _request(
        self,
        method: str,
        path: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Make an authenticated HTTP request to the proxy.

        Args:
            method: HTTP method (GET, POST, DELETE).
            path: API path (e.g., '/key/generate').
            data: Request body as a dictionary.

        Returns:
            Parsed JSON response.

        Raises:
            RuntimeError: On HTTP errors or connection failures.
        """
        url = f"{self.proxy_url}{path}"
        headers = {
            "Authorization": f"Bearer {self.master_key}",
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
                f"Connection error to {url}: {e.reason}"
            ) from e

    def create_key(self, request: KeyCreateRequest) -> Dict[str, Any]:
        """Create a new virtual API key.

        Args:
            request: Key creation parameters.

        Returns:
            Response containing the generated key, token hash, and info.
        """
        logger.info("Creating API key (alias=%s)", request.key_alias)
        result = self._request("POST", "/key/generate", request.to_dict())
        logger.info("Key created: %s", result.get("key_alias", "unnamed"))
        return result

    def list_keys(self) -> Dict[str, Any]:
        """List all virtual API keys.

        Returns:
            Response containing the list of keys.
        """
        return self._request("GET", "/key/list")

    def get_key_info(self, key: str) -> Dict[str, Any]:
        """Get information about a specific key.

        Args:
            key: The API key string.

        Returns:
            Key metadata including spend, models, limits.
        """
        return self._request("GET", f"/key/info?key={key}")

    def update_key(
        self, key: str, updates: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update an existing API key.

        Args:
            key: The API key to update.
            updates: Dictionary of fields to update.

        Returns:
            Updated key information.
        """
        updates["key"] = key
        return self._request("POST", "/key/update", updates)

    def delete_key(self, key: str) -> Dict[str, Any]:
        """Delete a virtual API key.

        Args:
            key: The API key to delete.

        Returns:
            Deletion confirmation.
        """
        return self._request("POST", "/key/delete", {"keys": [key]})
