import secrets

from app.api.v1.module_system.auth.schema import AuthSchema
from app.core.base_schema import BatchSetAvailable
from app.core.exceptions import CustomException

from ..biz_params import biz_params_enabled, list_biz_fields, merge_runtime_biz_params
from ..client import BailianClient
from .crud import BailianAppCRUD
from .schema import (
    BailianAppCreateSchema,
    BailianAppDetailSchema,
    BailianAppOutSchema,
    BailianAppQueryParam,
    BailianAppSimpleSchema,
    BailianAppUpdateSchema,
)


class BailianAppService:
    """百炼应用配置服务层"""

    @classmethod
    async def detail_service(cls, auth: AuthSchema, id: int) -> dict:
        obj = await BailianAppCRUD(auth).get_by_id_crud(id=id)
        if not obj:
            raise CustomException(msg="该应用配置不存在")
        return BailianAppDetailSchema.model_validate(obj).model_dump()

    @classmethod
    async def list_service(
        cls,
        auth: AuthSchema,
        search: BailianAppQueryParam | None = None,
        order_by: list[dict[str, str]] | None = None,
    ) -> list[dict]:
        search_dict = search.__dict__ if search else None
        obj_list = await BailianAppCRUD(auth).list_crud(search=search_dict, order_by=order_by)
        return [BailianAppOutSchema.model_validate(obj).model_dump() for obj in obj_list]

    @classmethod
    async def page_service(
        cls,
        auth: AuthSchema,
        page_no: int,
        page_size: int,
        search: BailianAppQueryParam | None = None,
        order_by: list[dict[str, str]] | None = None,
    ) -> dict:
        search_dict = search.__dict__ if search else {}
        offset = (page_no - 1) * page_size
        return await BailianAppCRUD(auth).page_crud(
            offset=offset,
            limit=page_size,
            order_by=order_by or [{"id": "desc"}],
            search=search_dict,
        )

    @classmethod
    async def available_list_service(cls, auth: AuthSchema) -> list[dict]:
        """获取启用的智能体列表（聊天页使用）"""
        search = {"status": ("eq", "0")}
        obj_list = await BailianAppCRUD(auth).list_crud(
            search=search, order_by=[{"id": "asc"}]
        )
        result: list[dict] = []
        for obj in obj_list:
            item = BailianAppSimpleSchema.model_validate(obj).model_dump()
            item["biz_params_enabled"] = biz_params_enabled(obj.default_parameters)
            item["biz_param_fields"] = (
                list_biz_fields(obj.default_parameters) if item["biz_params_enabled"] else []
            )
            result.append(item)
        return result

    @classmethod
    async def create_service(cls, auth: AuthSchema, data: BailianAppCreateSchema) -> dict:
        crud = BailianAppCRUD(auth)
        if await crud.get(name=data.name):
            raise CustomException(msg="创建失败，智能体名称已存在")
        create_data = data.model_dump()
        create_data["access_token"] = secrets.token_urlsafe(32)
        obj = await crud.create(data=create_data)
        return BailianAppDetailSchema.model_validate(obj).model_dump()

    @classmethod
    async def update_service(
        cls, auth: AuthSchema, id: int, data: BailianAppUpdateSchema
    ) -> dict:
        crud = BailianAppCRUD(auth)
        obj = await crud.get_by_id_crud(id=id)
        if not obj:
            raise CustomException(msg="更新失败，该应用配置不存在")
        exist = await crud.get(name=data.name)
        if exist and exist.id != id:
            raise CustomException(msg="更新失败，智能体名称重复")
        update_data = data.model_dump(exclude_unset=True)
        if not update_data.get("api_key"):
            update_data.pop("api_key", None)
        # 管理端保存时始终整表覆盖 JSON，否则删掉 isJqr/jqbh 等键后数据库仍保留旧值
        update_data["default_parameters"] = (
            data.default_parameters if data.default_parameters is not None else {}
        )
        obj = await crud.update_crud(id=id, data=update_data)
        return BailianAppDetailSchema.model_validate(obj).model_dump()

    @classmethod
    async def delete_service(cls, auth: AuthSchema, ids: list[int]) -> None:
        if not ids:
            raise CustomException(msg="删除失败，删除对象不能为空")
        crud = BailianAppCRUD(auth)
        missing: list[int] = []
        for item_id in ids:
            if not await crud.get_by_id_crud(id=item_id):
                missing.append(item_id)
        if missing:
            raise CustomException(
                msg=f"删除失败，ID为{','.join(str(i) for i in missing)}的数据不存在或已删除"
            )
        await crud.delete_crud(ids=ids)

    @classmethod
    async def set_available_service(cls, auth: AuthSchema, data: BatchSetAvailable) -> None:
        await BailianAppCRUD(auth).set_available_crud(ids=data.ids, status=data.status)

    @classmethod
    async def regenerate_token_service(cls, auth: AuthSchema, id: int) -> dict:
        crud = BailianAppCRUD(auth)
        obj = await crud.get_by_id_crud(id=id)
        if not obj:
            raise CustomException(msg="该应用配置不存在")
        new_token = secrets.token_urlsafe(32)
        obj = await crud.update_crud(id=id, data={"access_token": new_token})
        return BailianAppDetailSchema.model_validate(obj).model_dump()

    @classmethod
    async def test_connection_service(cls, auth: AuthSchema, id: int) -> dict:
        """向百炼发送最小 completion 请求，验证 App ID / API Key 与网络。"""
        crud = BailianAppCRUD(auth)
        obj = await crud.get_by_id_crud(id=id)
        if not obj:
            raise CustomException(msg="该应用配置不存在")
        biz = merge_runtime_biz_params(obj.default_parameters, None)
        result = await BailianClient.call_completion(
            app_id=obj.app_id,
            api_key=obj.api_key,
            prompt="ping",
            parameters={},
            biz_params=biz,
            retry_times=0,
            read_timeout=min(getattr(obj, "request_timeout", 120), 60),
        )
        return {
            "ok": True,
            "response_time_ms": result.get("response_time_ms"),
            "agent_name": obj.name,
            "answer_preview": (result.get("answer") or "")[:200],
        }
