"""LLM helper utilities for worker processes."""

from edu_core.llm import create_chat_llm
from langchain_core.language_models.chat_models import BaseChatModel


def create_llm(
    azure_openai_chat_deployment: str,
    azure_openai_endpoint: str,
    azure_openai_api_version: str,
    streaming: bool = True,
    temperature: float = 0.25,
    gemini_api_key: str | None = None,
    gemini_model: str | None = None,
    gemini_base_url: str | None = None,
) -> BaseChatModel:
    """Create a chat LLM instance for worker processes."""
    return create_chat_llm(
        azure_openai_chat_deployment=azure_openai_chat_deployment,
        azure_openai_endpoint=azure_openai_endpoint,
        azure_openai_api_version=azure_openai_api_version,
        gemini_api_key=gemini_api_key,
        gemini_model=gemini_model,
        gemini_base_url=gemini_base_url,
        streaming=streaming,
        temperature=temperature,
    )


def create_llm_non_streaming(
    azure_openai_chat_deployment: str,
    azure_openai_endpoint: str,
    azure_openai_api_version: str,
    temperature: float = 0.25,
    gemini_api_key: str | None = None,
    gemini_model: str | None = None,
    gemini_base_url: str | None = None,
) -> BaseChatModel:
    """Create a non-streaming chat LLM instance for worker processes."""
    return create_llm(
        azure_openai_chat_deployment,
        azure_openai_endpoint,
        azure_openai_api_version,
        streaming=False,
        temperature=temperature,
        gemini_api_key=gemini_api_key,
        gemini_model=gemini_model,
        gemini_base_url=gemini_base_url,
    )
