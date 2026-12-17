
import pytest

from agent.config import load_llm_config


def test_load_openai_config(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.delenv("LLM_BASE_URL", raising=False)

    config = load_llm_config()

    assert config.provider == "openai"
    assert config.model == "test-model"
    assert config.api_key == "test-key"
    assert config.base_url is None


def test_load_custom_openai_endpoint(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "custom-model")
    monkeypatch.setenv(
        "LLM_BASE_URL",
        "https://example.com/v1"
    )

    config = load_llm_config()

    assert config.base_url == "https://example.com/v1"


def test_load_ollama_config(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:7b")
    monkeypatch.setenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434/v1"
    )

    config = load_llm_config()

    assert config.provider == "ollama"
    assert config.model == "qwen2.5:7b"
    assert config.api_key == "ollama"
    assert config.base_url == "http://localhost:11434/v1"


def test_invalid_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "unknown")

    with pytest.raises(ValueError):
        load_llm_config()

def test_openai_requires_api_key(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_API_KEY", "")

    with pytest.raises(ValueError):
        load_llm_config()


def test_empty_model_is_rejected(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("OLLAMA_MODEL", " ")

    with pytest.raises(ValueError):
        load_llm_config()
