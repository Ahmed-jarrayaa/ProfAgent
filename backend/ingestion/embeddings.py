"""Génération des embeddings via Gemini (gratuit, même clé API que la transcription)."""

import time
from google import genai
from google.genai import types
from ingestion.config import settings

client = genai.Client(api_key=settings.GOOGLE_API_KEY)

MAX_RETRIES = 6
BASE_DELAY_SECONDS = 5


def _embed_with_retry(texts: list[str], task_type: str) -> list[list[float]]:
    for attempt in range(MAX_RETRIES):
        try:
            response = client.models.embed_content(
                model=settings.GEMINI_EMBEDDING_MODEL,
                contents=texts,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=settings.EMBEDDING_DIM,
                ),
            )
            return [embedding.values for embedding in response.embeddings]
        except Exception as e:
            error_str = str(e)
            is_retryable = (
                "429" in error_str
                or "503" in error_str
                or "RESOURCE_EXHAUSTED" in error_str
                or "UNAVAILABLE" in error_str
                or "quota" in error_str.lower()
            )
            if is_retryable:
                wait_time = BASE_DELAY_SECONDS * (2 ** attempt)
                print(f"    Limite de débit atteinte (embeddings), nouvelle tentative dans {wait_time}s...")
                time.sleep(wait_time)
            else:
                raise
    raise RuntimeError("Échec de la génération d'embeddings après plusieurs tentatives.")


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Embeddings pour des chunks de documents (à indexer)."""
    return _embed_with_retry(texts, task_type="RETRIEVAL_DOCUMENT")


def embed_query(text: str) -> list[float]:
    """Embedding pour une question posée par un élève (recherche)."""
    return _embed_with_retry([text], task_type="RETRIEVAL_QUERY")[0]