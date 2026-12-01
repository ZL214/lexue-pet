from __future__ import annotations

import asyncio
from typing import Any

from langchain_core.documents import Document
from langchain_milvus import Milvus
from langchain_milvus.function import BM25BuiltInFunction

from app.core.config import settings
from app.core.logging import get_logger
from . import AIUnavailable
from .embeddings import OllamaSyncEmbeddings

logger = get_logger(__name__)

MATERIALS_COLLECTION = f"{settings.rag.collection_prefix}materials"
_DENSE_FIELD = "dense"
_SPARSE_FIELD = "sparse"
_ANALYZER_PARAMS = {"type": "chinese"}
_INDEX_PARAMS = [
    {"metric_type": "COSINE", "index_type": "AUTOINDEX", "params": {}},
    {"metric_type": "BM25", "index_type": "AUTOINDEX", "params": {}},
]


def _connection_args() -> dict[str, Any]:
    args: dict[str, Any] = {
        "uri": settings.rag.milvus_uri,
        "db_name": settings.rag.milvus_db_name,
    }
    if settings.rag.milvus_token:
        args["token"] = settings.rag.milvus_token
    return args


def _guard_collection() -> None:
    if not MATERIALS_COLLECTION.startswith(settings.rag.collection_prefix):
        raise RuntimeError("拒绝操作非本项目前缀的 collection")


def _store(*, drop_old: bool = False) -> Milvus:
    _guard_collection()
    return Milvus(
        embedding_function=OllamaSyncEmbeddings(),
        collection_name=MATERIALS_COLLECTION,
        connection_args=_connection_args(),
        vector_field=[_DENSE_FIELD, _SPARSE_FIELD],
        builtin_function=BM25BuiltInFunction(analyzer_params=_ANALYZER_PARAMS),
        index_params=_INDEX_PARAMS,
        auto_id=True,
        enable_dynamic_field=True,
        drop_old=drop_old,
        consistency_level="Strong",
        timeout=10,
    )


def write_materials(documents: list[Document], *, recreate: bool = True) -> int:
    if not documents:
        return 0
    _guard_collection()
    Milvus.from_documents(
        documents=documents,
        embedding=OllamaSyncEmbeddings(),
        collection_name=MATERIALS_COLLECTION,
        connection_args=_connection_args(),
        vector_field=[_DENSE_FIELD, _SPARSE_FIELD],
        builtin_function=BM25BuiltInFunction(analyzer_params=_ANALYZER_PARAMS),
        index_params=_INDEX_PARAMS,
        drop_old=recreate,
        enable_dynamic_field=True,
        consistency_level="Strong",
    )
    return len(documents)


async def search_materials(
    query: str, limit: int = 3, knowledge_point_id: int | None = None
) -> list[dict[str, Any]]:
    try:
        return await asyncio.to_thread(_search_sync, query, limit, knowledge_point_id)
    except AIUnavailable:
        raise
    except Exception as exc:
        logger.warning(f"Milvus 混合检索失败：{exc}")
        raise AIUnavailable("学习资料检索不可用") from exc


def _search_sync(
    query: str, limit: int, knowledge_point_id: int | None
) -> list[dict[str, Any]]:
    store = _store()
    if store.col is None:
        raise AIUnavailable("学习资料索引尚未建立")
    kwargs: dict[str, Any] = {"k": limit}
    if knowledge_point_id:
        kwargs["expr"] = f"knowledge_point_id == {int(knowledge_point_id)}"
    hits = store.similarity_search_with_score(query, **kwargs)
    matches: list[dict[str, Any]] = []
    for document, score in hits:
        metadata = document.metadata
        matches.append(
            {
                "material_id": metadata.get("material_id"),
                "knowledge_point_id": metadata.get("knowledge_point_id"),
                "title": metadata.get("title"),
                "version": metadata.get("version"),
                "chunk_index": metadata.get("chunk_index"),
                "text": document.page_content,
                "score": float(score),
            }
        )
    return matches
