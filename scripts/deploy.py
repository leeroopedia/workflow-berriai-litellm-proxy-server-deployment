#!/usr/bin/env python3
"""
Deploy the LiteLLM Proxy Server.

End-to-end deployment script that validates configuration, optionally
sets up the database, and starts the proxy server.

Usage:
    python scripts/deploy.py --config config/examples/basic_config.yaml
    python scripts/deploy.py --config config/examples/production_config.yaml --port 8080
    python scripts/deploy.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config_loader.loader import ProxyConfigLoader
from src.config_loader.validator import ConfigValidator, ConfigValidationError
from src.database.setup import DatabaseSetup
from src.server.startup import ProxyServerLauncher, ServerConfig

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
        "--config", "-c",
        required=True,
        help="Path to the proxy YAML configuration file",
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host to bind the server to (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port", "-p",
        type=int,
        default=4000,
        help="Port to listen on (default: 4000)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of uvicorn worker processes (default: 1)",
    )
    parser.add_argument(
        "--skip-db",
        action="store_true",
        help="Skip database setup and migrations",
    )
    parser.add_argument(
        "--skip-validation",
        action="store_true",
        help="Skip configuration validation",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable detailed debug logging",
    )
    parser.add_argument(
        "--gunicorn",
        action="store_true",
        help="Use Gunicorn as the process manager",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate config and show the startup command without running",
    )
    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # Step 1: Load and validate configuration
    logger.info("Step 1/3: Loading configuration from %s", args.config)
    loader = ProxyConfigLoader(args.config)
    config = loader.load()

    if not args.skip_validation:
        try:
            validator = ConfigValidator(config)
            validator.validate()
            logger.info("Configuration validation passed")
        except ConfigValidationError as e:
            logger.error("Configuration validation failed:")
            for error in e.errors:
                logger.error("  - %s", error)
            sys.exit(1)

    logger.info(
        "Models configured: %s",
        ", ".join(loader.get_model_names()),
    )

    # Step 2: Database setup
    if not args.skip_db:
        logger.info("Step 2/3: Setting up database")
        db_url = loader.get_database_url()
        db = DatabaseSetup(database_url=db_url)
        db.print_status()

        try:
            db.check_connection()
        except ConnectionError as e:
            logger.error("Database connection failed: %s", e)
            sys.exit(1)

        try:
            db.run_migrations()
        except RuntimeError as e:
            logger.warning("Database migration skipped: %s", e)
    else:
        logger.info("Step 2/3: Database setup skipped (--skip-db)")

    # Step 3: Start the server
    logger.info("Step 3/3: Starting proxy server")
    server_config = ServerConfig(
        host=args.host,
        port=args.port,
        config_path=args.config,
        num_workers=args.workers,
        use_gunicorn=args.gunicorn,
        detailed_debug=args.debug,
    )

    launcher = ProxyServerLauncher(server_config)

    if args.dry_run:
        cmd = launcher.build_command()
        logger.info("Dry run - would execute: %s", " ".join(cmd))
        return

    try:
        launcher.check_prerequisites()
    except (EnvironmentError, FileNotFoundError) as e:
        logger.error("Prerequisites check failed: %s", e)
        sys.exit(1)

    logger.info(
        "Starting LiteLLM Proxy at %s:%d with %d worker(s)",
        args.host,
        args.port,
        args.workers,
    )
    launcher.start(blocking=True)


if __name__ == "__main__":
    main()
