"""
Server startup for LiteLLM Proxy.

Handles launching the LiteLLM Proxy server via CLI or programmatically,
configuring the FastAPI application, host, port, number of workers,
and optional TLS settings.
"""

import logging
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from typing import List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ServerConfig:
    """Configuration for the proxy server process.

    Attributes:
        host: Bind address for the server.
        port: Port number to listen on.
        config_path: Path to the YAML configuration file.
        num_workers: Number of uvicorn worker processes.
        use_gunicorn: Use Gunicorn as the process manager.
        detailed_debug: Enable verbose debug logging.
        ssl_keyfile: Path to SSL key file.
        ssl_certfile: Path to SSL certificate file.
    """

    host: str = "0.0.0.0"
    port: int = 4000
    config_path: Optional[str] = None
    num_workers: int = 1
    use_gunicorn: bool = False
    detailed_debug: bool = False
    ssl_keyfile: Optional[str] = None
    ssl_certfile: Optional[str] = None
    extra_args: List[str] = field(default_factory=list)


class ProxyServerLauncher:
    """Launches the LiteLLM Proxy server.

    Constructs the appropriate CLI command and starts the server process
    using either the `litellm` CLI, uvicorn, or gunicorn.

    Example:
        >>> config = ServerConfig(port=8080, config_path="config.yaml")
        >>> launcher = ProxyServerLauncher(config)
        >>> launcher.start()
    """

    def __init__(self, config: ServerConfig) -> None:
        self.config = config

    def build_command(self) -> List[str]:
        """Build the CLI command to start the proxy server.

        Returns:
            List of command parts suitable for subprocess.run().
        """
        cmd = ["litellm"]

        if self.config.config_path:
            cmd.extend(["--config", self.config.config_path])

        cmd.extend(["--host", self.config.host])
        cmd.extend(["--port", str(self.config.port)])
        cmd.extend(["--num_workers", str(self.config.num_workers)])

        if self.config.use_gunicorn:
            cmd.append("--run_gunicorn")

        if self.config.detailed_debug:
            cmd.append("--detailed_debug")

        if self.config.ssl_keyfile:
            cmd.extend(["--ssl_keyfile_path", self.config.ssl_keyfile])

        if self.config.ssl_certfile:
            cmd.extend(["--ssl_certfile_path", self.config.ssl_certfile])

        cmd.extend(self.config.extra_args)
        return cmd

    def check_prerequisites(self) -> bool:
        """Verify that required tools are installed.

        Returns:
            True if all prerequisites are met.

        Raises:
            EnvironmentError: If the litellm CLI is not found.
        """
        if shutil.which("litellm") is None:
            raise EnvironmentError(
                "litellm CLI not found. Install with: pip install 'litellm[proxy]'"
            )

        if self.config.config_path and not os.path.exists(self.config.config_path):
            raise FileNotFoundError(
                f"Config file not found: {self.config.config_path}"
            )

        if self.config.use_gunicorn and shutil.which("gunicorn") is None:
            raise EnvironmentError(
                "gunicorn not found. Install with: pip install gunicorn"
            )

        logger.info("Prerequisites check passed")
        return True

    def start(self, blocking: bool = True) -> Optional[subprocess.Popen]:
        """Start the proxy server.

        Args:
            blocking: If True, wait for the process to complete.
                      If False, return the Popen object.

        Returns:
            None if blocking, subprocess.Popen if non-blocking.
        """
        cmd = self.build_command()
        logger.info("Starting proxy server: %s", " ".join(cmd))

        if blocking:
            result = subprocess.run(cmd)
            if result.returncode != 0:
                logger.error(
                    "Proxy server exited with code %d", result.returncode
                )
                sys.exit(result.returncode)
            return None

        process = subprocess.Popen(cmd)
        logger.info("Proxy server started (PID: %d)", process.pid)
        return process

    def health_check(self, timeout: int = 10) -> bool:
        """Check if the proxy server is responding.

        Args:
            timeout: HTTP request timeout in seconds.

        Returns:
            True if the health endpoint responds successfully.
        """
        import urllib.request
        import urllib.error

        url = f"http://{self.config.host}:{self.config.port}/health/liveliness"
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.status == 200
        except (urllib.error.URLError, OSError) as e:
            logger.warning("Health check failed: %s", e)
            return False
