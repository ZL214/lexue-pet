import httpx
from langchain_core.embeddings import Embeddings

from app.core.config import settings
from app.core.logging import get_logger
from . import AIUnavailable

logger = get_logger(__name__)


class OllamaSyncEmbeddings(Embeddings):
    """供 langchain-milvus 同步调用的本地嵌入适配器。"""

    def _embed(self, text: str) -> list[float]:
        if not text.strip():
            raise AIUnavailable("待嵌入文本为空")
        try:
            with httpx.Client(trust_env=False, timeout=30.0) as client:
                response = client.post(
                    f"{settings.embedding.ollama_base_url.rstrip('/')}/api/embeddings",
                    json={"model": settings.embedding.model, "prompt": text},
                )
                response.raise_for_status()
                data = response.json()
        except Exception as exc:
            logger.warning(f"Ollama 嵌入失败：{exc}")
            raise AIUnavailable("Ollama 嵌入服务不可用") from exc

        vector = data.get("embedding")
        if not vector:
            raise AIUnavailable("Ollama 未返回向量")
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


async def embed_text(text: str) -> list[float]:
    if not text.strip():
        raise AIUnavailable("待嵌入文本为空")
    try:
        async with httpx.AsyncClient(trust_env=False, timeout=30.0) as client:
            response = await client.post(
                f"{settings.embedding.ollama_base_url.rstrip('/')}/api/embeddings",
                json={"model": settings.embedding.model, "prompt": text},
            )
            response.raise_for_status()
            data = response.json()
    except Exception as exc:
        logger.warning(f"Ollama 嵌入失败：{exc}")
        raise AIUnavailable("Ollama 嵌入服务不可用") from exc

    vector = data.get("embedding")
    if not vector:
        raise AIUnavailable("Ollama 未返回向量")
    return vector
