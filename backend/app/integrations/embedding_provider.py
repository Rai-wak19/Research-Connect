import logging
from typing import List, Optional
import httpx
import numpy as np

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

_local_model_cache = {}


class EmbeddingUnavailableError(Exception):
    """Raised when embedding service is not configured or unavailable."""


def _normalize_vector(vec: List[float], target_dim: int) -> List[float]:
    arr = np.array(vec, dtype=np.float32)
    if arr.shape[0] > target_dim:
        arr = arr[:target_dim]
    elif arr.shape[0] < target_dim:
        arr = np.pad(arr, (0, target_dim - arr.shape[0]))
    norm = float(np.linalg.norm(arr))
    if norm > 0:
        arr = arr / norm
    return arr.tolist()


class EmbeddingProvider:
    """
    Configurable semantic embedding provider.
    Supports:
    - huggingface: Hugging Face Router / Inference API (sentence-transformers/all-MiniLM-L6-v2)
    - openai: OpenAI Embeddings API (with dimensions=384)
    - gemini: Google Gemini text-embedding-004 (with outputDimensionality=384)
    - local: Optional local sentence-transformers (development only)
    """

    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or get_settings()

    @property
    def provider_name(self) -> str:
        return (self.settings.EMBEDDING_PROVIDER or "none").lower().strip()

    @property
    def model_name(self) -> str:
        return self.settings.EMBEDDING_MODEL or "sentence-transformers/all-MiniLM-L6-v2"

    @property
    def target_dim(self) -> int:
        return self.settings.EMBEDDING_DIM

    def is_available(self) -> bool:
        return self.settings.is_embedding_configured

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        if not self.is_available():
            raise EmbeddingUnavailableError("Embedding provider is not configured.")

        cleaned = [t.strip()[:4000] if t and t.strip() else " " for t in texts]
        provider = self.provider_name

        if provider == "huggingface":
            return await self._embed_huggingface(cleaned)
        if provider == "openai":
            return await self._embed_openai(cleaned)
        if provider == "gemini":
            return await self._embed_gemini(cleaned)
        if provider == "local":
            return self._embed_local(cleaned)

        raise EmbeddingUnavailableError(f"Unsupported EMBEDDING_PROVIDER '{provider}'.")

    async def embed_text(self, text: str) -> List[float]:
        vectors = await self.embed_texts([text])
        return vectors[0]

    async def _embed_huggingface(self, texts: List[str]) -> List[List[float]]:
        model = self.model_name
        url = f"https://router.huggingface.co/hf-inference/models/{model}/pipeline/feature-extraction"
        headers = {"Authorization": f"Bearer {self.settings.EMBEDDING_API_KEY}"}
        try:
            async with httpx.AsyncClient(timeout=self.settings.EMBEDDING_TIMEOUT_SECONDS) as client:
                resp = await client.post(url, headers=headers, json={"inputs": texts})
            if resp.status_code >= 400:
                logger.warning("HuggingFace embedding HTTP %s", resp.status_code)
                raise EmbeddingUnavailableError(f"Hugging Face embedding error (HTTP {resp.status_code}).")
            raw = resp.json()
        except httpx.HTTPError as exc:
            raise EmbeddingUnavailableError(f"Hugging Face embedding network error: {type(exc).__name__}")

        vectors: List[List[float]] = []
        for item in raw:
            # Handle token-level output [[...]] by mean pooling if needed
            if item and isinstance(item[0], list):
                pooled = np.mean(np.array(item, dtype=np.float32), axis=0).tolist()
                vectors.append(_normalize_vector(pooled, self.target_dim))
            else:
                vectors.append(_normalize_vector(item, self.target_dim))
        return vectors

    async def _embed_openai(self, texts: List[str]) -> List[List[float]]:
        model = self.model_name or "text-embedding-3-small"
        url = "https://api.openai.com/v1/embeddings"
        headers = {
            "Authorization": f"Bearer {self.settings.EMBEDDING_API_KEY}",
            "Content-Type": "application/json",
        }
        body = {"model": model, "input": texts, "dimensions": self.target_dim}
        try:
            async with httpx.AsyncClient(timeout=self.settings.EMBEDDING_TIMEOUT_SECONDS) as client:
                resp = await client.post(url, headers=headers, json=body)
            if resp.status_code >= 400:
                raise EmbeddingUnavailableError(f"OpenAI embedding error (HTTP {resp.status_code}).")
            data = resp.json().get("data") or []
            return [_normalize_vector(row["embedding"], self.target_dim) for row in data]
        except httpx.HTTPError as exc:
            raise EmbeddingUnavailableError(f"OpenAI embedding network error: {type(exc).__name__}")

    async def _embed_gemini(self, texts: List[str]) -> List[List[float]]:
        model = self.model_name or "gemini-embedding-001"
        vectors: List[List[float]] = []
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:embedContent"
            f"?key={self.settings.EMBEDDING_API_KEY}"
        )
        try:
            async with httpx.AsyncClient(timeout=self.settings.EMBEDDING_TIMEOUT_SECONDS) as client:
                for text in texts:
                    body = {
                        "model": f"models/{model}",
                        "content": {"parts": [{"text": text}]},
                        "outputDimensionality": self.target_dim,
                    }
                    resp = await client.post(url, json=body)
                    if resp.status_code >= 400:
                        raise EmbeddingUnavailableError(f"Gemini embedding error (HTTP {resp.status_code}).")
                    values = (resp.json().get("embedding") or {}).get("values") or []
                    vectors.append(_normalize_vector(values, self.target_dim))
            return vectors
        except httpx.HTTPError as exc:
            raise EmbeddingUnavailableError(f"Gemini embedding network error: {type(exc).__name__}")

    def _embed_local(self, texts: List[str]) -> List[List[float]]:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            raise EmbeddingUnavailableError(
                "Local sentence-transformers is not installed. Use EMBEDDING_PROVIDER=huggingface or install sentence-transformers."
            )
        model_id = self.model_name
        if model_id not in _local_model_cache:
            _local_model_cache[model_id] = SentenceTransformer(model_id)
        model = _local_model_cache[model_id]
        encoded = model.encode(texts, normalize_embeddings=True)
        return [_normalize_vector(row.tolist(), self.target_dim) for row in encoded]


def get_embedding_provider() -> EmbeddingProvider:
    return EmbeddingProvider(get_settings())

