#!/usr/bin/env python3
"""
Test client connection to a LiteLLM Proxy.

Sends a test chat completion request and verifies the proxy is
functioning correctly end-to-end.

Usage:
    python scripts/test_connection.py
    python scripts/test_connection.py --proxy-url http://my-proxy:8080 --api-key sk-my-key
    python scripts/test_connection.py --model claude-sonnet
    python scripts/test_connection.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.client.integration import ProxyClient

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
        "--api-key",
        default="sk-1234",
        help="API key for authentication (default: sk-1234)",
    )
    parser.add_argument(
        "--model",
        default="gpt-4o",
        help="Model to test (default: gpt-4o)",
    )
    parser.add_argument(
        "--message",
        default="Say 'hello' in one word.",
        help="Test message to send",
    )
    args = parser.parse_args()

    client = ProxyClient(
        proxy_url=args.proxy_url,
        api_key=args.api_key,
    )

    # Step 1: Health check
    logger.info("Checking proxy health...")
    if not client.health_check():
        logger.error("Proxy is not responding at %s", args.proxy_url)
        sys.exit(1)
    logger.info("Proxy is healthy")

    # Step 2: List models
    logger.info("Listing available models...")
    try:
        models = client.list_models()
        model_ids = [m["id"] for m in models.get("data", [])]
        logger.info("Available models: %s", ", ".join(model_ids))
    except RuntimeError as e:
        logger.warning("Could not list models: %s", e)

    # Step 3: Send test completion
    logger.info(
        "Sending test completion (model=%s)...", args.model
    )
    try:
        response = client.chat_completion(
            model=args.model,
            messages=[{"role": "user", "content": args.message}],
            max_tokens=50,
        )
        print("\nResponse:")
        print(json.dumps(response, indent=2))

        content = (
            response.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )
        logger.info("Response content: %s", content)
        logger.info("Test completed successfully!")

    except RuntimeError as e:
        logger.error("Test completion failed: %s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
