"""LLM provider factory with an offline mock mode."""

from agent.config import load_llm_config
from agent.mock_provider import MockLLMClient


def create_llm_client():
    """Create the configured OpenAI-compatible or mock client.

    The OpenAI SDK is imported lazily so mock-mode tests and executions do
    not require the SDK to be imported or an API key to be configured.
    """
    config = load_llm_config()

    if config.provider == "mock":
        return MockLLMClient(), config.model

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError(
            "The OpenAI SDK is required for the openai/ollama providers. "
            "Install dependencies with: pip install -r requirements.txt"
        ) from exc

    options = {"api_key": config.api_key}
    if config.base_url:
        options["base_url"] = config.base_url

    return OpenAI(**options), config.model
