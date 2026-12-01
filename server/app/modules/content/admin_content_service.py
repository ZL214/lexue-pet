from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.audit import write_audit
from app.common.utils import utcnow
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.modules.content.exceptions import InvalidStatusTransition

from .models import KnowledgeMaterial, KnowledgePoint

_MATERIAL_TRANSITIONS = {
    "draft": {"pending"},
    "pending": {"approved", "draft"},
    "approved": {"disabled"},
    "disabled": {"pending"},
}


class AdminContentService:
    def __init__(self, session: AsyncSession):
        self.session = session

    # ---------- 知识点 ----------
    async def list_knowledge_points(
        self, status: str | None, page: int, page_size: int
    ) -> dict:
        stmt = select(KnowledgePoint)
        if status:
            stmt = stmt.where(KnowledgePoint.status == status)
        total = int(
            (
                await self.session.scalar(
                    select(func.count()).select_from(stmt.subquery())
                )
            )
            or 0
        )
        rows = list(
            (
                await self.session.scalars(
                    stmt.order_by(
                        KnowledgePoint.sort_order.asc(), KnowledgePoint.id.asc()
                    )
                    .offset((page - 1) * page_size)
                    .limit(page_size)
                )
            ).all()
        )
        return {
            "items": [self._kp_dict(row) for row in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def create_knowledge_point(self, admin_id: int, payload) -> dict:
        existing = await self.session.scalar(
            select(KnowledgePoint).where(KnowledgePoint.code == payload.code)
        )
        if existing is not None:
            raise ConflictError("知识点编码已存在")

        point = KnowledgePoint(
            code=payload.code,
            name=payload.name,
            description=payload.description,
            sort_order=payload.sort_order,
            status="active",
        )
        self.session.add(point)
        await self.session.flush()
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="knowledge_point_create",
            target_type="knowledge_point",
            target_id=point.id,
            detail={"code": point.code},
        )
        await self.session.commit()
        await self.session.refresh(point)
        return self._kp_dict(point)

    async def update_knowledge_point(
        self, admin_id: int, point_id: int, payload
    ) -> dict:
        point = await self.session.scalar(
            select(KnowledgePoint).where(KnowledgePoint.id == point_id)
        )
        if point is None:
            raise NotFoundError("知识点不存在")

        data = payload.model_dump(exclude_unset=True)
        if not data:
            raise BadRequestError("至少提供一个要修改的字段")
        for key, value in data.items():
            setattr(point, key, value)
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="knowledge_point_update",
            target_type="knowledge_point",
            target_id=point.id,
            detail={"fields": sorted(data)},
        )
        await self.session.commit()
        await self.session.refresh(point)
        return self._kp_dict(point)

    # ---------- 学习资料 ----------
    async def list_materials(
        self,
        knowledge_point_id: int | None,
        status: str | None,
        index_status: str | None,
        page: int,
        page_size: int,
    ) -> dict:
        stmt = select(KnowledgeMaterial)
        if knowledge_point_id:
            stmt = stmt.where(
                KnowledgeMaterial.knowledge_point_id == knowledge_point_id
            )
        if status:
            stmt = stmt.where(KnowledgeMaterial.status == status)
        if index_status:
            stmt = stmt.where(KnowledgeMaterial.index_status == index_status)
        total = int(
            (
                await self.session.scalar(
                    select(func.count()).select_from(stmt.subquery())
                )
            )
            or 0
        )
        rows = list(
            (
                await self.session.scalars(
                    stmt.order_by(
                        KnowledgeMaterial.updated_at.desc(),
                        KnowledgeMaterial.id.desc(),
                    )
                    .offset((page - 1) * page_size)
                    .limit(page_size)
                )
            ).all()
        )
        return {
            "items": [self._material_dict(row) for row in rows],
            "page": page,
            "page_size": page_size,
            "total": total,
        }

    async def get_material(self, material_id: int) -> dict:
        material = await self.session.scalar(
            select(KnowledgeMaterial).where(KnowledgeMaterial.id == material_id)
        )
        if material is None:
            raise NotFoundError("学习资料不存在")
        return self._material_dict(material, include_content=True)

    async def create_material(self, admin_id: int, payload) -> dict:
        point = await self.session.scalar(
            select(KnowledgePoint).where(
                KnowledgePoint.id == payload.knowledge_point_id,
                KnowledgePoint.status == "active",
            )
        )
        if point is None:
            raise NotFoundError("知识点不存在或已停用")

        material = KnowledgeMaterial(
            knowledge_point_id=payload.knowledge_point_id,
            title=payload.title,
            content=payload.content,
            status="draft",
            version=1,
            reviewed_by_admin_id=None,
            reviewed_at=None,
            index_status="pending",
            indexed_at=None,
        )
        self.session.add(material)
        await self.session.flush()
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="knowledge_material_create",
            target_type="knowledge_material",
            target_id=material.id,
            detail={"knowledge_point_id": material.knowledge_point_id},
        )
        await self.session.commit()
        await self.session.refresh(material)
        return self._material_dict(material, include_content=True)

    async def update_material(self, admin_id: int, material_id: int, payload) -> dict:
        material = await self.session.scalar(
            select(KnowledgeMaterial).where(KnowledgeMaterial.id == material_id)
        )
        if material is None:
            raise NotFoundError("学习资料不存在")
        if material.status not in ("draft", "pending"):
            raise InvalidStatusTransition("只有草稿或待审核资料可以编辑")

        data = payload.model_dump(exclude_unset=True)
        if not data:
            raise BadRequestError("至少提供一个要修改的字段")
        for key, value in data.items():
            setattr(material, key, value)
        material.version += 1
        material.reviewed_by_admin_id = None
        material.reviewed_at = None
        material.index_status = "pending"
        material.indexed_at = None
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="knowledge_material_update",
            target_type="knowledge_material",
            target_id=material.id,
            detail={"version": material.version},
        )
        await self.session.commit()
        await self.session.refresh(material)
        return self._material_dict(material, include_content=True)

    async def transition_material(
        self, admin_id: int, material_id: int, to_status: str
    ) -> dict:
        material = await self.session.scalar(
            select(KnowledgeMaterial).where(KnowledgeMaterial.id == material_id)
        )
        if material is None:
            raise NotFoundError("学习资料不存在")
        if to_status not in _MATERIAL_TRANSITIONS.get(material.status, set()):
            raise InvalidStatusTransition(
                f"学习资料不允许 {material.status} → {to_status}"
            )

        material.status = to_status
        if to_status == "approved":
            material.reviewed_by_admin_id = admin_id
            material.reviewed_at = utcnow()
        else:
            material.reviewed_by_admin_id = None
            material.reviewed_at = None
        material.index_status = "pending"
        material.indexed_at = None

        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type=f"knowledge_material_{to_status}",
            target_type="knowledge_material",
            target_id=material.id,
            detail={"to_status": to_status},
        )
        await self.session.commit()
        await self.session.refresh(material)
        return self._material_dict(material, include_content=True)

    async def reindex_material(self, admin_id: int, material_id: int) -> dict:
        material = await self.session.scalar(
            select(KnowledgeMaterial).where(KnowledgeMaterial.id == material_id)
        )
        if material is None:
            raise NotFoundError("学习资料不存在")
        if material.status != "approved":
            raise InvalidStatusTransition("只有已上架资料可以重建索引")

        material.index_status = "pending"
        material.indexed_at = None
        await write_audit(
            self.session,
            actor_type="admin",
            actor_id=admin_id,
            action_type="knowledge_material_reindex",
            target_type="knowledge_material",
            target_id=material.id,
        )
        await self.session.commit()
        return {
            "id": str(material.id),
            "index_status": material.index_status,
            "indexed_at": material.indexed_at,
        }

    @staticmethod
    def _kp_dict(point: KnowledgePoint) -> dict:
        return {
            "id": str(point.id),
            "code": point.code,
            "name": point.name,
            "description": point.description,
            "sort_order": point.sort_order,
            "status": point.status,
            "created_at": point.created_at,
            "updated_at": point.updated_at,
        }

    @staticmethod
    def _material_dict(
        material: KnowledgeMaterial, *, include_content: bool = False
    ) -> dict:
        data = {
            "id": str(material.id),
            "knowledge_point_id": str(material.knowledge_point_id),
            "title": material.title,
            "status": material.status,
            "version": material.version,
            "reviewed_by_admin_id": str(material.reviewed_by_admin_id)
            if material.reviewed_by_admin_id
            else None,
            "reviewed_at": material.reviewed_at,
            "index_status": material.index_status,
            "indexed_at": material.indexed_at,
            "created_at": material.created_at,
            "updated_at": material.updated_at,
        }
        if include_content:
            data["content"] = material.content
        return data
