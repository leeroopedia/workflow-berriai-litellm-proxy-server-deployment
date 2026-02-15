"""
Configuration validator for LiteLLM Proxy configs.

Validates the structure and content of a proxy configuration,
checking for required fields, valid model definitions, and
consistent settings before deployment.
"""

import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class ConfigValidationError(Exception):
    """Raised when configuration validation fails."""

    def __init__(self, errors: List[str]) -> None:
        self.errors = errors
        super().__init__(f"Config validation failed: {'; '.join(errors)}")


class ConfigValidator:
    """Validates LiteLLM Proxy configuration dictionaries.

    Checks for structural correctness, required fields in model
    definitions, and consistency across settings sections.

    Example:
        >>> validator = ConfigValidator(config_dict)
        >>> validator.validate()  # raises ConfigValidationError on failure
    """

    REQUIRED_MODEL_FIELDS = {"model_name", "litellm_params"}
    REQUIRED_LITELLM_PARAMS = {"model"}

    def __init__(self, config: Dict[str, Any]) -> None:
        self.config = config
        self.errors: List[str] = []

    def validate(self) -> bool:
        """Run all validation checks.

        Returns:
            True if the configuration is valid.

        Raises:
            ConfigValidationError: If any validation check fails.
        """
        self.errors = []
        self._validate_model_list()
        self._validate_general_settings()
        self._validate_router_settings()

        if self.errors:
            raise ConfigValidationError(self.errors)

        logger.info("Configuration validation passed")
        return True

    def _validate_model_list(self) -> None:
        """Validate the model_list section."""
        model_list = self.config.get("model_list")

        if not model_list:
            self.errors.append("model_list is required and must not be empty")
            return

        if not isinstance(model_list, list):
            self.errors.append("model_list must be a list")
            return

        seen_names: Dict[str, int] = {}
        for i, model in enumerate(model_list):
            if not isinstance(model, dict):
                self.errors.append(f"model_list[{i}] must be a dictionary")
                continue

            missing = self.REQUIRED_MODEL_FIELDS - set(model.keys())
            if missing:
                self.errors.append(
                    f"model_list[{i}] missing required fields: {missing}"
                )
                continue

            name = model["model_name"]
            seen_names[name] = seen_names.get(name, 0) + 1

            litellm_params = model.get("litellm_params", {})
            if not isinstance(litellm_params, dict):
                self.errors.append(
                    f"model_list[{i}].litellm_params must be a dictionary"
                )
                continue

            param_missing = self.REQUIRED_LITELLM_PARAMS - set(
                litellm_params.keys()
            )
            if param_missing:
                self.errors.append(
                    f"model_list[{i}].litellm_params missing: {param_missing}"
                )

        logger.info(
            "Validated %d model(s): %s",
            len(model_list),
            list(seen_names.keys()),
        )

    def _validate_general_settings(self) -> None:
        """Validate the general_settings section."""
        settings = self.config.get("general_settings", {})
        if not isinstance(settings, dict):
            self.errors.append("general_settings must be a dictionary")
            return

        master_key = settings.get("master_key")
        if master_key and isinstance(master_key, str):
            if master_key == "sk-1234":
                logger.warning(
                    "Using default master_key 'sk-1234'. "
                    "Change this for production deployments!"
                )

    def _validate_router_settings(self) -> None:
        """Validate the router_settings section, if present."""
        settings = self.config.get("router_settings")
        if settings is None:
            return

        if not isinstance(settings, dict):
            self.errors.append("router_settings must be a dictionary")
            return

        valid_strategies = {
            "simple-shuffle",
            "least-busy",
            "usage-based-routing",
            "latency-based-routing",
            "cost-based-routing",
            "usage-based-routing-v2",
        }
        strategy = settings.get("routing_strategy")
        if strategy and strategy not in valid_strategies:
            self.errors.append(
                f"Invalid routing_strategy '{strategy}'. "
                f"Must be one of: {valid_strategies}"
            )

        num_retries = settings.get("num_retries")
        if num_retries is not None and (
            not isinstance(num_retries, int) or num_retries < 0
        ):
            self.errors.append("num_retries must be a non-negative integer")
