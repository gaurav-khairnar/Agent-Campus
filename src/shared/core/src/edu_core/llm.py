"""Shared LLM and embedding factories supporting Azure OpenAI and Gemini."""

import os

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import (
    AzureChatOpenAI,
    AzureOpenAIEmbeddings,
    ChatOpenAI,
    OpenAIEmbeddings,
)

DEFAULT_GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_GEMINI_MODEL = "gemini-4-hydrogen"
DEFAULT_GEMINI_EMBEDDING_MODEL = "gemini-embedding-001"


def _resolve_gemini_config(
    gemini_api_key: str | None = None,
    gemini_model: str | None = None,
    gemini_embedding_model: str | None = None,
    gemini_base_url: str | None = None,
) -> tuple[str, str, str, str]:
    """Resolve Gemini settings from explicit arguments or environment variables."""
    api_key = gemini_api_key or os.getenv("GEMINI_API_KEY", "")
    model = gemini_model or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    embedding_model = gemini_embedding_model or os.getenv(
        "GEMINI_EMBEDDING_MODEL", DEFAULT_GEMINI_EMBEDDING_MODEL
    )
    base_url = gemini_base_url or os.getenv("GEMINI_BASE_URL", DEFAULT_GEMINI_BASE_URL)
    return api_key, model, embedding_model, base_url


def create_chat_llm(
    azure_openai_chat_deployment: str = "",
    azure_openai_endpoint: str = "",
    azure_openai_api_version: str = "",
    *,
    gemini_api_key: str | None = None,
    gemini_model: str | None = None,
    gemini_base_url: str | None = None,
    streaming: bool = False,
    temperature: float = 0.25,
    azure_ad_token_provider=None,
) -> BaseChatModel:
    """Create a chat model using Gemini when configured, otherwise Azure OpenAI."""
    api_key, model, _, base_url = _resolve_gemini_config(
        gemini_api_key=gemini_api_key,
        gemini_model=gemini_model,
        gemini_base_url=gemini_base_url,
    )
    if api_key and not (azure_openai_endpoint and azure_openai_chat_deployment):
        return ChatOpenAI(
            model=model,
            api_key=api_key,
            base_url=base_url,
            temperature=temperature,
            streaming=streaming,
        )

    token_provider = azure_ad_token_provider
    if not token_provider:
        token_provider = get_bearer_token_provider(
            DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"
        )

    llm_kwargs = {
        "azure_deployment": azure_openai_chat_deployment,
        "azure_endpoint": azure_openai_endpoint,
        "azure_ad_token_provider": token_provider,
        "temperature": temperature,
        "streaming": streaming,
    }
    if azure_openai_api_version:
        llm_kwargs["api_version"] = azure_openai_api_version

    return AzureChatOpenAI(**llm_kwargs)


def create_embeddings(
    azure_openai_embedding_deployment: str = "",
    azure_openai_endpoint: str = "",
    azure_openai_api_version: str = "",
    *,
    gemini_api_key: str | None = None,
    gemini_embedding_model: str | None = None,
    gemini_base_url: str | None = None,
    dimensions: int = 3072,
) -> Embeddings:
    """Create an embeddings model using Gemini when configured, otherwise Azure OpenAI."""
    api_key, _, embedding_model, base_url = _resolve_gemini_config(
        gemini_api_key=gemini_api_key,
        gemini_embedding_model=gemini_embedding_model,
        gemini_base_url=gemini_base_url,
    )
    if api_key and not (azure_openai_endpoint and azure_openai_embedding_deployment):
        return OpenAIEmbeddings(
            model=embedding_model,
            api_key=api_key,
            base_url=base_url,
            dimensions=dimensions,
            check_embedding_ctx_length=False,
        )

    token_provider = get_bearer_token_provider(
        DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"
    )
    return AzureOpenAIEmbeddings(
        azure_deployment=azure_openai_embedding_deployment,
        azure_endpoint=azure_openai_endpoint,
        api_version=azure_openai_api_version,
        azure_ad_token_provider=token_provider,
    )
