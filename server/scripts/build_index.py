"""把已审核学习资料写入 Milvus（Ollama 稠密嵌入 + Milvus BM25 中文稀疏向量）。

运行：
  cd server
  uv run python scripts/build_index.py
  uv run python scripts/build_index.py --no-recreate
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langchain_core.documents import Document
from sqlalchemy import select

from app.agents.milvus import MATERIALS_COLLECTION, write_materials
from app.common.utils import utcnow
from app.infra.database import AsyncSessionFactory, close_database
from app.modules.content.models import KnowledgeMaterial


def split_text(text: str, size: int = 400, overlap: int = 60) -> list[str]:
    text = text.strip()
    if not text:
        return []
    paragraphs = [part.strip() for part in text.split("\n\n") if part.strip()]
    pieces: list[str] = []
    buffer = ""
    for paragraph in paragraphs:
        if len(paragraph) > size:
            if buffer:
                pieces.append(buffer)
                buffer = ""
            start = 0
            while start < len(paragraph):
                pieces.append(paragraph[start : start + size])
                start += max(size - overlap, 1)
            continue
        if len(buffer) + len(paragraph) + 2 <= size:
            buffer = f"{buffer}\n\n{paragraph}" if buffer else paragraph
        else:
            pieces.append(buffer)
            buffer = paragraph
    if buffer:
        pieces.append(buffer)
    return pieces


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="构建 lexue_pet_materials 索引")
    parser.add_argument("--no-recreate", action="store_true", help="保留已有 collection 追加")
    return parser


async def main() -> None:
    args = build_parser().parse_args()
    async with AsyncSessionFactory() as session:
        materials = (
            await session.scalars(
                select(KnowledgeMaterial).where(
                    KnowledgeMaterial.status == "approved"
                )
            )
        ).all()

        if not materials:
            print("没有 approved 学习资料，跳过。")
            await close_database()
            return

        documents: list[Document] = []
        for material in materials:
            for index, piece in enumerate(split_text(material.content)):
                documents.append(
                    Document(
                        page_content=piece,
                        metadata={
                            "material_id": material.id,
                            "knowledge_point_id": material.knowledge_point_id,
                            "title": material.title,
                            "version": material.version,
                            "chunk_index": index,
                        },
                    )
                )

        inserted = write_materials(documents, recreate=not args.no_recreate)
        now = utcnow()
        for material in materials:
            material.index_status = "indexed"
            material.indexed_at = now
        await session.commit()
        print(
            f"已写入 {inserted} 个 chunks 到 {MATERIALS_COLLECTION} "
            f"（来自 {len(materials)} 篇资料，稠密+BM25 混合索引）"
        )

    await close_database()


if __name__ == "__main__":
    asyncio.run(main())
