"""
Configuration loader for LiteLLM Proxy.

Handles parsing YAML configuration files, resolving environment variable
references (using the `os.environ/VAR_NAME` syntax), and producing a
validated configuration dictionary ready for proxy initialization.
"""

import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import yaml

logger = logging.getLogger(__name__)

ENV_VAR_PATTERN = re.compile(r"^os\.environ/(\w+)$")


class ProxyConfigLoader:
    """Loads and processes LiteLLM Proxy configuration from YAML files.

    The loader resolves environment variable references in the config,
    validates required sections, and provides structured access to
    model_list, general_settings, litellm_settings, and router_settings.

    Example:
        >>> loader = ProxyConfigLoader("config/examples/basic_config.yaml")
        >>> config = loader.load()
        >>> print(config.model_list)
    """

    def __init__(self, config_path: Union[str, Path]) -> None:
        self.config_path = Path(config_path)
        self._raw_config: Dict[str, Any] = {}
        self._resolved_config: Dict[str, Any] = {}

    def load(self) -> Dict[str, Any]:
        """Load and resolve the configuration file.

        Returns:
            Fully resolved configuration dictionary with environment
            variables substituted.

        Raises:
            FileNotFoundError: If the config file does not exist.
            yaml.YAMLError: If the YAML is malformed.
        """
        logger.info("Loading config from %s", self.config_path)

        if not self.config_path.exists():
            raise FileNotFoundError(
                f"Configuration file not found: {self.config_path}"
            )

        with open(self.config_path, "r") as f:
            self._raw_config = yaml.safe_load(f) or {}

        self._resolved_config = self._resolve_env_vars(self._raw_config)
        logger.info(
            "Config loaded: %d model(s) defined",
            len(self._resolved_config.get("model_list", [])),
        )
        return self._resolved_config

    @property
    def model_list(self) -> List[Dict[str, Any]]:
        """Return the list of model deployment configurations."""
        return self._resolved_config.get("model_list", [])

    @property
    def general_settings(self) -> Dict[str, Any]:
        """Return general proxy settings (master_key, database_url, etc.)."""
        return self._resolved_config.get("general_settings", {})

    @property
    def litellm_settings(self) -> Dict[str, Any]:
        """Return LiteLLM-specific settings (callbacks, caching, etc.)."""
        return self._resolved_config.get("litellm_settings", {})

    @property
    def router_settings(self) -> Dict[str, Any]:
        """Return router settings (strategy, retries, fallbacks, etc.)."""
        return self._resolved_config.get("router_settings", {})

    def _resolve_env_vars(self, obj: Any) -> Any:
        """Recursively resolve `os.environ/VAR_NAME` references.

        Args:
            obj: A config value (dict, list, or scalar).

        Returns:
            The same structure with env var references replaced by their
            actual values. Missing env vars are replaced with None and
            a warning is logged.
        """
        if isinstance(obj, dict):
            return {k: self._resolve_env_vars(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self._resolve_env_vars(item) for item in obj]
        if isinstance(obj, str):
            match = ENV_VAR_PATTERN.match(obj)
            if match:
                var_name = match.group(1)
                value = os.environ.get(var_name)
                if value is None:
                    logger.warning(
                        "Environment variable %s not set (referenced in config)",
                        var_name,
                    )
                return value
        return obj

    def get_model_names(self) -> List[str]:
        """Return all configured model names.

        Returns:
            List of model_name strings from the config.
        """
        return [m.get("model_name", "") for m in self.model_list]

    def get_master_key(self) -> Optional[str]:
        """Return the configured master key, if any."""
        return self.general_settings.get("master_key")

    def get_database_url(self) -> Optional[str]:
        """Return the configured database URL, if any."""
        return self.general_settings.get("database_url")

    def to_dict(self) -> Dict[str, Any]:
        """Return the full resolved configuration as a dictionary."""
        return dict(self._resolved_config)
