from collections.abc import Sequence
from datetime import datetime, timedelta

from sqlalchemy import func, select

from app.api.v1.module_system.auth.schema import AuthSchema
from app.core.base_crud import CRUDBase

from .model import BailianRecordModel
from .schema import BailianRecordCreateSchema, BailianRecordOutSchema


class BailianRecordCRUD(CRUDBase[BailianRecordModel, BailianRecordCreateSchema, dict]):
    """问答记录数据层"""

    def __init__(self, auth: AuthSchema) -> None:
        super().__init__(model=BailianRecordModel, auth=auth)

    async def get_by_id_crud(
        self, id: int, preload: list[str] | None = None
    ) -> BailianRecordModel | None:
        return await self.get(id=id, preload=preload)

    async def list_crud(
        self,
        search: dict | None = None,
        order_by: list[dict] | None = None,
        preload: list[str] | None = None,
    ) -> Sequence[BailianRecordModel]:
        return await self.list(search=search, order_by=order_by, preload=preload)

    async def create_crud(self, data: BailianRecordCreateSchema | dict) -> BailianRecordModel | None:
        return await self.create(data=data)

    async def delete_crud(self, ids: list[int]) -> None:
        return await self.delete(ids=ids)

    async def page_crud(
        self,
        offset: int,
        limit: int,
        order_by: list[dict] | None = None,
        search: dict | None = None,
        preload: list | None = None,
    ) -> dict:
        return await self.page(
            offset=offset,
            limit=limit,
            order_by=order_by or [{"id": "desc"}],
            search=search or {},
            out_schema=BailianRecordOutSchema,
            preload=preload,
        )

    async def count_total_crud(self) -> int:
        sql = select(func.count()).select_from(self.model).where(self.model.is_deleted.is_(False))
        result = await self.auth.db.execute(sql)
        return result.scalar() or 0

    async def count_by_agent_crud(self, days: int = 30) -> list[dict]:
        since = datetime.now() - timedelta(days=days)
        sql = (
            select(
                self.model.agent_name,
                self.model.app_config_id,
                func.count(self.model.id).label("count"),
            )
            .where(
                self.model.is_deleted.is_(False),
                self.model.created_time >= since,
            )
            .group_by(self.model.agent_name, self.model.app_config_id)
            .order_by(func.count(self.model.id).desc())
        )
        result = await self.auth.db.execute(sql)
        return [
            {"agent_name": row.agent_name, "app_config_id": row.app_config_id, "count": row.count}
            for row in result.all()
        ]

    async def count_by_date_crud(self, days: int = 30) -> list[dict]:
        since = datetime.now() - timedelta(days=days)
        sql = (
            select(
                func.date(self.model.created_time).label("date"),
                func.count(self.model.id).label("count"),
            )
            .where(
                self.model.is_deleted.is_(False),
                self.model.created_time >= since,
            )
            .group_by(func.date(self.model.created_time))
            .order_by(func.date(self.model.created_time))
        )
        result = await self.auth.db.execute(sql)
        return [{"date": str(row.date), "count": row.count} for row in result.all()]

    async def get_latest_bailian_session_crud(
        self, session_id: str, app_config_id: int
    ) -> str | None:
        """获取同一会话最近一次成功调用的百炼 session_id，用于多轮对话。"""
        sql = (
            select(self.model.bailian_session_id)
            .where(
                self.model.is_deleted.is_(False),
                self.model.session_id == session_id,
                self.model.app_config_id == app_config_id,
                self.model.call_status == "success",
                self.model.bailian_session_id.isnot(None),
            )
            .order_by(self.model.id.desc())
            .limit(1)
        )
        result = await self.auth.db.execute(sql)
        return result.scalar()

    async def count_by_source_crud(self, days: int = 30) -> list[dict]:
        since = datetime.now() - timedelta(days=days)
        sql = (
            select(self.model.source, func.count(self.model.id).label("count"))
            .where(
                self.model.is_deleted.is_(False),
                self.model.created_time >= since,
            )
            .group_by(self.model.source)
        )
        result = await self.auth.db.execute(sql)
        return [{"source": row.source, "count": row.count} for row in result.all()]

    async def count_by_status_crud(self, days: int = 30) -> list[dict]:
        since = datetime.now() - timedelta(days=days)
        sql = (
            select(self.model.call_status, func.count(self.model.id).label("count"))
            .where(
                self.model.is_deleted.is_(False),
                self.model.created_time >= since,
            )
            .group_by(self.model.call_status)
        )
        result = await self.auth.db.execute(sql)
        return [{"call_status": row.call_status, "count": row.count} for row in result.all()]

    async def avg_response_time_crud(self, days: int = 30) -> int:
        since = datetime.now() - timedelta(days=days)
        sql = select(func.avg(self.model.response_time_ms)).where(
            self.model.is_deleted.is_(False),
            self.model.created_time >= since,
            self.model.call_status == "success",
            self.model.response_time_ms.isnot(None),
        )
        result = await self.auth.db.execute(sql)
        avg_value = result.scalar()
        return int(avg_value or 0)
