"""
Metrics collection and display for LiteLLM Proxy.

Provides utilities to fetch and parse Prometheus metrics and spend
data from the proxy's monitoring endpoints.
"""

import json
import logging
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


PROMETHEUS_METRICS = [
    "litellm_requests_metric",
    "litellm_spend_metric",
    "litellm_total_tokens_metric",
    "litellm_proxy_total_requests_metric",
    "litellm_deployment_latency_per_output_token",
]


class MetricsCollector:
    """Collects and parses metrics from a running LiteLLM Proxy.

    Fetches data from the /metrics endpoint (Prometheus format)
    and the management spend endpoints.

    Example:
        >>> collector = MetricsCollector("http://localhost:4000", "sk-1234")
        >>> metrics = collector.fetch_prometheus_metrics()
        >>> print(metrics[:500])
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
        self, path: str, accept: str = "application/json"
    ) -> str:
        """Make an authenticated GET request.

        Args:
            path: API endpoint path.
            accept: Accept header value.

        Returns:
            Raw response body as string.
        """
        url = f"{self.proxy_url}{path}"
        headers = {
            "Authorization": f"Bearer {self.master_key}",
            "Accept": accept,
        }
        req = urllib.request.Request(url, headers=headers, method="GET")

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {e.code} from {path}: {body}") from e
        except urllib.error.URLError as e:
            raise RuntimeError(
                f"Connection failed to {url}: {e.reason}"
            ) from e

    def fetch_prometheus_metrics(self) -> str:
        """Fetch raw Prometheus metrics from /metrics.

        Returns:
            Raw Prometheus exposition format text.
        """
        logger.info("Fetching Prometheus metrics")
        return self._request("/metrics", accept="text/plain")

    def parse_metric_lines(
        self, raw_metrics: str, metric_name: str
    ) -> List[str]:
        """Extract lines for a specific metric from Prometheus output.

        Args:
            raw_metrics: Raw Prometheus exposition text.
            metric_name: Name of the metric to extract.

        Returns:
            List of metric lines matching the name.
        """
        return [
            line
            for line in raw_metrics.splitlines()
            if line.startswith(metric_name)
            and not line.startswith(f"{metric_name}_")
            or line.startswith(f"{metric_name}{{")
        ]

    def get_spend_report(self) -> Dict[str, Any]:
        """Fetch the spend report from the management API.

        Returns:
            Parsed JSON spend data.
        """
        raw = self._request("/spend/logs")
        return json.loads(raw)

    def print_summary(self) -> None:
        """Print a human-readable metrics summary."""
        try:
            raw = self.fetch_prometheus_metrics()
        except RuntimeError as e:
            logger.error("Failed to fetch metrics: %s", e)
            return

        print("=" * 60)
        print("LiteLLM Proxy Metrics Summary")
        print("=" * 60)

        for metric in PROMETHEUS_METRICS:
            lines = self.parse_metric_lines(raw, metric)
            if lines:
                print(f"\n{metric}:")
                for line in lines[:10]:
                    print(f"  {line}")
            else:
                print(f"\n{metric}: (no data)")

        print("=" * 60)
