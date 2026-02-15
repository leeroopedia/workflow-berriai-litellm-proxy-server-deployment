"""Tests for the configuration loader and validator."""

import os
import tempfile
from pathlib import Path

import pytest
import yaml

from src.config_loader.loader import ProxyConfigLoader
from src.config_loader.validator import ConfigValidator, ConfigValidationError


@pytest.fixture
def basic_config_dict():
    return {
        "model_list": [
            {
                "model_name": "gpt-4o",
                "litellm_params": {
                    "model": "openai/gpt-4o",
                    "api_key": "sk-test-key",
                },
            }
        ],
        "general_settings": {
            "master_key": "sk-1234",
        },
    }


@pytest.fixture
def config_file(basic_config_dict):
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".yaml", delete=False
    ) as f:
        yaml.dump(basic_config_dict, f)
        f.flush()
        yield f.name
    os.unlink(f.name)


class TestProxyConfigLoader:
    def test_load_valid_config(self, config_file):
        loader = ProxyConfigLoader(config_file)
        config = loader.load()

        assert "model_list" in config
        assert len(config["model_list"]) == 1
        assert config["model_list"][0]["model_name"] == "gpt-4o"

    def test_model_names(self, config_file):
        loader = ProxyConfigLoader(config_file)
        loader.load()

        assert loader.get_model_names() == ["gpt-4o"]

    def test_master_key(self, config_file):
        loader = ProxyConfigLoader(config_file)
        loader.load()

        assert loader.get_master_key() == "sk-1234"

    def test_file_not_found(self):
        loader = ProxyConfigLoader("/nonexistent/config.yaml")
        with pytest.raises(FileNotFoundError):
            loader.load()

    def test_env_var_resolution(self):
        os.environ["TEST_API_KEY"] = "resolved-key-value"
        config = {
            "model_list": [
                {
                    "model_name": "test",
                    "litellm_params": {
                        "model": "openai/gpt-4o",
                        "api_key": "os.environ/TEST_API_KEY",
                    },
                }
            ],
        }

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(config, f)
            f.flush()
            path = f.name

        try:
            loader = ProxyConfigLoader(path)
            result = loader.load()
            assert result["model_list"][0]["litellm_params"]["api_key"] == "resolved-key-value"
        finally:
            os.unlink(path)
            del os.environ["TEST_API_KEY"]


class TestConfigValidator:
    def test_valid_config(self, basic_config_dict):
        validator = ConfigValidator(basic_config_dict)
        assert validator.validate() is True

    def test_missing_model_list(self):
        validator = ConfigValidator({"general_settings": {}})
        with pytest.raises(ConfigValidationError) as exc_info:
            validator.validate()
        assert "model_list" in str(exc_info.value)

    def test_empty_model_list(self):
        validator = ConfigValidator({"model_list": []})
        with pytest.raises(ConfigValidationError):
            validator.validate()

    def test_missing_litellm_params_model(self):
        config = {
            "model_list": [
                {
                    "model_name": "test",
                    "litellm_params": {},
                }
            ]
        }
        validator = ConfigValidator(config)
        with pytest.raises(ConfigValidationError) as exc_info:
            validator.validate()
        assert "model" in str(exc_info.value)

    def test_invalid_routing_strategy(self, basic_config_dict):
        basic_config_dict["router_settings"] = {
            "routing_strategy": "invalid-strategy"
        }
        validator = ConfigValidator(basic_config_dict)
        with pytest.raises(ConfigValidationError) as exc_info:
            validator.validate()
        assert "routing_strategy" in str(exc_info.value)

    def test_valid_routing_strategy(self, basic_config_dict):
        basic_config_dict["router_settings"] = {
            "routing_strategy": "simple-shuffle",
            "num_retries": 3,
        }
        validator = ConfigValidator(basic_config_dict)
        assert validator.validate() is True
