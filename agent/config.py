
import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class LLMConfig:
    provider: str
    model: str
    api_key: str
    base_url: str | None = None


def load_llm_config() -> LLMConfig:
    """
    Load LLM settings from environment variables or .env.
    Supports OpenAI, Ollama, and mock providers.
    """

    load_dotenv()

    provider = os.getenv(
        "LLM_PROVIDER",
        "openai"
    ).strip().lower()

    if provider not in {"openai", "ollama", "mock"}:
        raise ValueError(
            "LLM_PROVIDER must be 'openai', 'ollama', or 'mock'."
        )

    # Local mock provider: no API key or external endpoint required.
    if provider == "mock":
        model = os.getenv(
            "MOCK_MODEL",
            "mock-navigation-agent"
        ).strip()

        api_key = ""
        base_url = None

    elif provider == "ollama":
        model = os.getenv(
            "OLLAMA_MODEL",
            "qwen2.5:7b"
        ).strip()

        base_url = os.getenv(
            "OLLAMA_BASE_URL",
            "http://localhost:11434/v1"
        ).strip()

        api_key = "ollama"

    else:
        model = os.getenv(
            "LLM_MODEL",
            "gpt-4o-mini"
        ).strip()

        api_key = os.getenv(
            "LLM_API_KEY",
            ""
        ).strip()

        base_url = os.getenv(
            "LLM_BASE_URL",
            ""
        ).strip() or None

        if not api_key:
            raise ValueError(
                "LLM_API_KEY is required when using OpenAI."
            )

    if not model:
        raise ValueError("LLM model cannot be empty.")

    return LLMConfig(
        provider=provider,
        model=model,
        api_key=api_key,
        base_url=base_url
    )
