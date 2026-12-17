
from agent.config import load_llm_config
from agent.provider import create_llm_client
from agent.mock_provider import MockLLMClient


def test_mock_provider_configuration(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")

    config = load_llm_config()

    assert config.provider == "mock"
    assert config.model == "mock-navigation-agent"
    assert config.api_key == ""
    assert config.base_url is None


def test_mock_provider_creates_client(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")

    client, model = create_llm_client()

    assert isinstance(client, MockLLMClient)
    assert model == "mock-navigation-agent"


def test_mock_provider_does_not_require_api_key(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    client, model = create_llm_client()

    assert client is not None
    assert model


def test_mock_provider_rejects_empty_model(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("MOCK_MODEL", "")

    try:
        load_llm_config()
        assert False, "Expected ValueError"
    except ValueError as exc:
        assert "model cannot be empty" in str(exc)
