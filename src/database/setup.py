"""
Database setup and migration for LiteLLM Proxy.

Manages PostgreSQL/SQLite database initialization and Prisma ORM
migrations for persisting API keys, teams, users, spend logs, and
model configurations used by the proxy server.
"""

import logging
import os
import shutil
import subprocess
from typing import Optional

logger = logging.getLogger(__name__)


class DatabaseSetup:
    """Handles database initialization and Prisma migration.

    Supports both PostgreSQL (recommended for production) and SQLite
    (for local development). Runs Prisma migrations to create the
    required schema tables.

    Example:
        >>> db = DatabaseSetup(database_url="postgresql://user:pass@localhost:5432/litellm")
        >>> db.check_connection()
        >>> db.run_migrations()
    """

    REQUIRED_TABLES = [
        "LiteLLM_VerificationToken",
        "LiteLLM_Config",
        "LiteLLM_SpendLogs",
        "LiteLLM_TeamTable",
        "LiteLLM_UserTable",
    ]

    def __init__(self, database_url: Optional[str] = None) -> None:
        self.database_url = database_url or os.environ.get("DATABASE_URL", "")
        self._is_postgres = self.database_url.startswith("postgresql")
        self._is_sqlite = self.database_url.startswith("sqlite") or not self.database_url

    @property
    def backend_type(self) -> str:
        """Return the database backend type as a string."""
        if self._is_postgres:
            return "postgresql"
        return "sqlite"

    def check_connection(self) -> bool:
        """Verify the database is reachable.

        Returns:
            True if the database connection succeeds.

        Raises:
            ConnectionError: If the database is not reachable.
        """
        if not self.database_url:
            logger.warning(
                "No DATABASE_URL set. SQLite will be used for local development."
            )
            return True

        logger.info("Checking database connection (%s)...", self.backend_type)

        if self._is_postgres:
            return self._check_postgres_connection()

        return True

    def _check_postgres_connection(self) -> bool:
        """Test PostgreSQL connectivity using psycopg2 or pg_isready."""
        try:
            import psycopg2

            conn = psycopg2.connect(self.database_url)
            conn.close()
            logger.info("PostgreSQL connection successful")
            return True
        except ImportError:
            logger.info("psycopg2 not installed, trying pg_isready CLI...")
        except Exception as e:
            raise ConnectionError(
                f"Failed to connect to PostgreSQL: {e}"
            ) from e

        # Fallback: use pg_isready if psycopg2 not available
        if shutil.which("pg_isready") is None:
            logger.warning(
                "Cannot verify PostgreSQL connection: "
                "neither psycopg2 nor pg_isready available"
            )
            return True

        result = subprocess.run(
            ["pg_isready", "-d", self.database_url],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise ConnectionError(
                f"PostgreSQL not ready: {result.stderr.strip()}"
            )

        logger.info("PostgreSQL is ready (via pg_isready)")
        return True

    def run_migrations(self) -> bool:
        """Run Prisma migrations to set up the database schema.

        Returns:
            True if migrations succeed.

        Raises:
            RuntimeError: If Prisma commands fail.
        """
        if not self.database_url:
            logger.info("Skipping migrations: no DATABASE_URL configured")
            return True

        logger.info("Running Prisma migrations...")

        env = {**os.environ, "DATABASE_URL": self.database_url}

        # Run prisma generate
        result = subprocess.run(
            ["prisma", "generate"],
            capture_output=True,
            text=True,
            env=env,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"'prisma generate' failed: {result.stderr.strip()}"
            )
        logger.info("prisma generate: OK")

        # Run prisma migrate deploy
        result = subprocess.run(
            ["prisma", "migrate", "deploy"],
            capture_output=True,
            text=True,
            env=env,
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"'prisma migrate deploy' failed: {result.stderr.strip()}"
            )
        logger.info("prisma migrate deploy: OK")

        return True

    def print_status(self) -> None:
        """Print the current database configuration status."""
        logger.info("Database backend: %s", self.backend_type)
        if self.database_url:
            # Mask password in URL for logging
            masked = self._mask_url(self.database_url)
            logger.info("Database URL: %s", masked)
        else:
            logger.info("Database URL: (not configured, using SQLite)")

    @staticmethod
    def _mask_url(url: str) -> str:
        """Mask password in a database URL for safe logging."""
        import re

        return re.sub(r"://([^:]+):([^@]+)@", r"://\1:****@", url)
