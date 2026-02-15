"""
Health checking for LiteLLM Proxy deployments.

Provides utilities to verify proxy server liveness, check individual
model availability, and run comprehensive health audits of the
deployed proxy and its configured models.
"""

import json
import logging
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class HealthChecker:
    """Runs health checks against a deployed LiteLLM Proxy.

    Checks server liveness, model availability, and optionally
    database and cache connectivity.

    Example:
        >>> checker = HealthChecker("http://localhost:4000", "sk-1234")
        >>> report = checker.full_health_check()
        >>> print(report["server_status"])
    """

    def __init__(
        self,
        proxy_url: str,
        master_key: str,
        timeout: int = 15,
    ) -> None:
        self.proxy_url = proxy_url.rstrip("/")
        self.master_key = master_key
        self.timeout = timeout

    def _request(
        self, method: str, path: str
    ) -> Tuple[int, Dict[str, Any]]:
        """Make an authenticated request and return status + body.

        Args:
            method: HTTP method.
            path: API endpoint path.

        Returns:
            Tuple of (HTTP status code, parsed JSON body).
        """
        url = f"{self.proxy_url}{path}"
        headers = {
            "Authorization": f"Bearer {self.master_key}",
        }
        req = urllib.request.Request(url, headers=headers, method=method)

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                return resp.status, body
        except urllib.error.HTTPError as e:
            try:
                body = json.loads(e.read().decode("utf-8"))
            except Exception:
                body = {"error": str(e)}
            return e.code, body
        except urllib.error.URLError as e:
            return 0, {"error": f"Connection failed: {e.reason}"}

    def check_liveness(self) -> bool:
        """Check if the proxy server is alive.

        Returns:
            True if the /health/liveliness endpoint responds 200.
        """
        status, _ = self._request("GET", "/health/liveliness")
        alive = status == 200
        logger.info("Liveness check: %s", "PASS" if alive else "FAIL")
        return alive

    def check_models(self) -> Dict[str, Any]:
        """Check health of all configured models.

        Returns:
            Dictionary with 'healthy_endpoints' and 'unhealthy_endpoints'
            lists from the proxy's /health endpoint.
        """
        status, body = self._request("GET", "/health")
        if status != 200:
            logger.warning("Health check returned status %d", status)
        return body

    def check_model(self, model_name: str) -> Dict[str, Any]:
        """Check health of a specific model.

        Args:
            model_name: The model name to check.

        Returns:
            Health status for the specified model.
        """
        status, body = self._request(
            "GET", f"/health?model={model_name}"
        )
        return body

    def full_health_check(self) -> Dict[str, Any]:
        """Run a comprehensive health check.

        Returns:
            Dictionary with server_status, model_health, and overall
            healthy boolean.
        """
        report: Dict[str, Any] = {
            "server_status": "unknown",
            "model_health": {},
            "healthy": False,
        }

        # Check server liveness
        is_alive = self.check_liveness()
        report["server_status"] = "up" if is_alive else "down"

        if not is_alive:
            logger.error("Server is not responding")
            return report

        # Check model health
        model_health = self.check_models()
        report["model_health"] = model_health

        healthy = model_health.get("healthy_endpoints", [])
        unhealthy = model_health.get("unhealthy_endpoints", [])
        report["healthy_count"] = len(healthy)
        report["unhealthy_count"] = len(unhealthy)
        report["healthy"] = len(unhealthy) == 0 and is_alive

        logger.info(
            "Health report: server=%s, healthy_models=%d, unhealthy_models=%d",
            report["server_status"],
            report["healthy_count"],
            report["unhealthy_count"],
        )
        return report

    def check_cache(self) -> Dict[str, Any]:
        """Check cache backend connectivity.

        Returns:
            Cache ping response from /cache/ping.
        """
        status, body = self._request("GET", "/cache/ping")
        return body
