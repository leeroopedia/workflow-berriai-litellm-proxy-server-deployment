"""Tests for the server startup module."""

from src.server.startup import ProxyServerLauncher, ServerConfig


class TestServerConfig:
    def test_defaults(self):
        config = ServerConfig()
        assert config.host == "0.0.0.0"
        assert config.port == 4000
        assert config.num_workers == 1
        assert config.use_gunicorn is False
        assert config.detailed_debug is False
        assert config.config_path is None

    def test_custom_values(self):
        config = ServerConfig(
            host="127.0.0.1",
            port=8080,
            config_path="my_config.yaml",
            num_workers=4,
        )
        assert config.host == "127.0.0.1"
        assert config.port == 8080
        assert config.config_path == "my_config.yaml"
        assert config.num_workers == 4


class TestProxyServerLauncher:
    def test_build_basic_command(self):
        config = ServerConfig(config_path="config.yaml")
        launcher = ProxyServerLauncher(config)
        cmd = launcher.build_command()

        assert cmd[0] == "litellm"
        assert "--config" in cmd
        assert "config.yaml" in cmd
        assert "--host" in cmd
        assert "--port" in cmd

    def test_build_command_with_gunicorn(self):
        config = ServerConfig(
            config_path="config.yaml",
            use_gunicorn=True,
        )
        launcher = ProxyServerLauncher(config)
        cmd = launcher.build_command()

        assert "--run_gunicorn" in cmd

    def test_build_command_with_debug(self):
        config = ServerConfig(
            config_path="config.yaml",
            detailed_debug=True,
        )
        launcher = ProxyServerLauncher(config)
        cmd = launcher.build_command()

        assert "--detailed_debug" in cmd

    def test_build_command_with_ssl(self):
        config = ServerConfig(
            config_path="config.yaml",
            ssl_keyfile="/path/to/key.pem",
            ssl_certfile="/path/to/cert.pem",
        )
        launcher = ProxyServerLauncher(config)
        cmd = launcher.build_command()

        assert "--ssl_keyfile_path" in cmd
        assert "/path/to/key.pem" in cmd
        assert "--ssl_certfile_path" in cmd
        assert "/path/to/cert.pem" in cmd

    def test_build_command_with_workers(self):
        config = ServerConfig(config_path="config.yaml", num_workers=4)
        launcher = ProxyServerLauncher(config)
        cmd = launcher.build_command()

        idx = cmd.index("--num_workers")
        assert cmd[idx + 1] == "4"
