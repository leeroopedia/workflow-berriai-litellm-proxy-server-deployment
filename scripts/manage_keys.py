#!/usr/bin/env python3
"""
Manage LiteLLM Proxy virtual API keys.

Create, list, and delete virtual API keys for the proxy server.
Requires a running proxy server and the master key for authentication.

Usage:
    python scripts/manage_keys.py create --alias my-app --models gpt-4o --budget 50.0
    python scripts/manage_keys.py list
    python scripts/manage_keys.py info --key sk-...
    python scripts/manage_keys.py delete --key sk-...
    python scripts/manage_keys.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.key_management.manager import KeyCreateRequest, KeyManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def cmd_create(manager: KeyManager, args: argparse.Namespace) -> None:
    """Handle the 'create' subcommand."""
    request = KeyCreateRequest(
        models=args.models or [],
        max_budget=args.budget,
        duration=args.duration,
        team_id=args.team_id,
        key_alias=args.alias,
        tpm_limit=args.tpm_limit,
        rpm_limit=args.rpm_limit,
    )

    result = manager.create_key(request)
    print(json.dumps(result, indent=2))

    key = result.get("key")
    if key:
        print(f"\nGenerated API Key: {key}")
        print("Store this key securely - it cannot be retrieved later.")


def cmd_list(manager: KeyManager, args: argparse.Namespace) -> None:
    """Handle the 'list' subcommand."""
    result = manager.list_keys()
    print(json.dumps(result, indent=2))


def cmd_info(manager: KeyManager, args: argparse.Namespace) -> None:
    """Handle the 'info' subcommand."""
    result = manager.get_key_info(args.key)
    print(json.dumps(result, indent=2))


def cmd_delete(manager: KeyManager, args: argparse.Namespace) -> None:
    """Handle the 'delete' subcommand."""
    result = manager.delete_key(args.key)
    print(json.dumps(result, indent=2))
    print(f"\nKey deleted: {args.key}")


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

    subparsers = parser.add_subparsers(dest="command", help="Command to run")

    # Create subcommand
    create_parser = subparsers.add_parser("create", help="Create a new API key")
    create_parser.add_argument("--alias", help="Human-readable key alias")
    create_parser.add_argument(
        "--models", nargs="+", help="Models this key can access"
    )
    create_parser.add_argument(
        "--budget", type=float, help="Max spend budget"
    )
    create_parser.add_argument("--duration", help="Key expiry (e.g., '30d')")
    create_parser.add_argument("--team-id", help="Team ID to associate")
    create_parser.add_argument("--tpm-limit", type=int, help="Tokens/min limit")
    create_parser.add_argument("--rpm-limit", type=int, help="Requests/min limit")

    # List subcommand
    subparsers.add_parser("list", help="List all API keys")

    # Info subcommand
    info_parser = subparsers.add_parser("info", help="Get key info")
    info_parser.add_argument("--key", required=True, help="API key to look up")

    # Delete subcommand
    delete_parser = subparsers.add_parser("delete", help="Delete an API key")
    delete_parser.add_argument("--key", required=True, help="API key to delete")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    manager = KeyManager(
        proxy_url=args.proxy_url,
        master_key=args.master_key,
    )

    commands = {
        "create": cmd_create,
        "list": cmd_list,
        "info": cmd_info,
        "delete": cmd_delete,
    }
    commands[args.command](manager, args)


if __name__ == "__main__":
    main()
