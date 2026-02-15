"""Tests for the key management module."""

from src.key_management.manager import KeyCreateRequest


class TestKeyCreateRequest:
    def test_default_to_dict(self):
        req = KeyCreateRequest()
        assert req.to_dict() == {}

    def test_full_to_dict(self):
        req = KeyCreateRequest(
            models=["gpt-4o"],
            max_budget=50.0,
            duration="30d",
            team_id="team-1",
            key_alias="my-key",
            metadata={"env": "prod"},
        )
        data = req.to_dict()

        assert data["models"] == ["gpt-4o"]
        assert data["max_budget"] == 50.0
        assert data["duration"] == "30d"
        assert data["team_id"] == "team-1"
        assert data["key_alias"] == "my-key"
        assert data["metadata"] == {"env": "prod"}

    def test_partial_to_dict(self):
        req = KeyCreateRequest(models=["gpt-4o"], rpm_limit=100)
        data = req.to_dict()

        assert data["models"] == ["gpt-4o"]
        assert data["rpm_limit"] == 100
        assert "max_budget" not in data
        assert "duration" not in data

    def test_empty_models_excluded(self):
        req = KeyCreateRequest(max_budget=10.0)
        data = req.to_dict()

        assert "models" not in data
        assert data["max_budget"] == 10.0
