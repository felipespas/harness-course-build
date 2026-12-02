"""Shared Foundry connection settings for chat and embeddings."""

import os

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from openai import OpenAI


def azure_configured() -> bool:
    return any(name in os.environ for name in (
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_DEPLOYMENT",
        "AZURE_OPENAI_EMBEDDING_DEPLOYMENT",
    ))


def create_azure_client(deployment_setting: str) -> tuple[OpenAI, str]:
    for name in ("AZURE_OPENAI_ENDPOINT", deployment_setting):
        if not os.getenv(name, "").strip():
            raise ValueError(f"Set {name} in .env before running the harness.")

    token_provider = get_bearer_token_provider(
        DefaultAzureCredential(), "https://ai.azure.com/.default"
    )
    client = OpenAI(
        base_url=os.environ["AZURE_OPENAI_ENDPOINT"].strip().rstrip("/"),
        api_key=token_provider,
    )
    return client, os.environ[deployment_setting].strip()
