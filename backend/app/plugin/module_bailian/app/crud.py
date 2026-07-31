from collections.abc import Sequence

from sqlalchemy import select

from app.api.v1.module_system.auth.schema import AuthSchema
from app.core.base_crud import CRUDBase

from .model import BailianAppModel
from .schema import BailianAppCreateSchema, BailianAppOutSchema, BailianAppUpdateSchema


class BailianAppCRUD(CRUDBase[BailianAppModel, BailianAppCreateSchema, BailianAppUpdateSchema]):
    """百炼应用配置数据层"""

    def __init__(self, auth: AuthSchema) -> None:
        super().__init__(model=BailianAppModel, auth=auth)

    async def get_by_id_crud(
        self, id: int, preload: list[str] | None = None
    ) -> BailianAppModel | None:
        return await self.get(id=id, preload=preload)

    async def get_by_access_token_crud(self, access_token: str) -> BailianAppModel | None:
        sql = select(self.model).where(
            self.model.access_token == access_token,
            self.model.is_deleted.is_(False),
            self.model.status == "0",
        )
        result = await self.auth.db.execute(sql)
        return result.scalars().first()

    async def list_crud(
        self,
        search: dict | None = None,
        order_by: list[dict] | None = None,
        preload: list[str] | None = None,
    ) -> Sequence[BailianAppModel]:
        return await self.list(search=search, order_by=order_by, preload=preload)

    async def create_crud(self, data: BailianAppCreateSchema) -> BailianAppModel | None:
        return await self.create(data=data)

    async def update_crud(self, id: int, data: BailianAppUpdateSchema) -> BailianAppModel | None:
        return await self.update(id=id, data=data)

    async def delete_crud(self, ids: list[int]) -> None:
        return await self.delete(ids=ids)

    async def set_available_crud(self, ids: list[int], status: str) -> None:
        return await self.set(ids=ids, status=status)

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
            out_schema=BailianAppOutSchema,
            preload=preload,
        )
