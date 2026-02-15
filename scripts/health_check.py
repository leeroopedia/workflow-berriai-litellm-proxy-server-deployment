#!/usr/bin/env python3
"""
Run health checks against a deployed LiteLLM Proxy.

Verifies server liveness, model availability, and optionally
displays Prometheus metrics summary.

Usage:
    python scripts/health_check.py
    python scripts/health_check.py --proxy-url http://my-proxy:8080 --master-key sk-prod
    python scripts/health_check.py --metrics
    python scripts/health_check.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.monitoring.health import HealthChecker
from src.monitoring.metrics import MetricsCollector

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--proxy-url",
        default="http://localhost:4000",
        help="URL of the LiteLLM Proxy (default: http://localhost:4000)",
    )
    parser.add_argument(
        "--master-key",
        default="sk-1234",
        help="Master key for authentication (default: sk-1234)",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Check a specific model (default: check all)",
    )
    parser.add_argument(
        "--metrics",
        action="store_true",
        help="Also display Prometheus metrics summary",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Output results as JSON",
    )
    args = parser.parse_args()

    checker = HealthChecker(
        proxy_url=args.proxy_url,
        master_key=args.master_key,
    )

    if args.model:
        result = checker.check_model(args.model)
        if args.json_output:
            print(json.dumps(result, indent=2))
        else:
            print(f"Model '{args.model}' health check:")
            print(json.dumps(result, indent=2))
        return

    report = checker.full_health_check()

    if args.json_output:
        print(json.dumps(report, indent=2))
    else:
        print("=" * 50)
        print("LiteLLM Proxy Health Report")
        print("=" * 50)
        print(f"Server: {report['server_status']}")
        print(f"Healthy models: {report.get('healthy_count', 'N/A')}")
        print(f"Unhealthy models: {report.get('unhealthy_count', 'N/A')}")
        print(f"Overall healthy: {report['healthy']}")

        unhealthy = report.get("model_health", {}).get(
            "unhealthy_endpoints", []
        )
        if unhealthy:
            print("\nUnhealthy endpoints:")
            for ep in unhealthy:
                print(f"  - {ep.get('model', 'unknown')}: {ep.get('error', 'unknown error')}")

        print("=" * 50)

    if args.metrics:
        print()
        collector = MetricsCollector(
            proxy_url=args.proxy_url,
            master_key=args.master_key,
        )
        collector.print_summary()

    if not report["healthy"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
