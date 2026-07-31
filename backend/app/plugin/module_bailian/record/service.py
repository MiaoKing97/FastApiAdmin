import time
import uuid
from collections.abc import AsyncGenerator
from typing import Any

from app.api.v1.module_system.auth.schema import AuthSchema
from app.core.exceptions import CustomException
from app.core.logger import log

from ..biz_params import merge_runtime_biz_params
from ..app.crud import BailianAppCRUD
from ..app.model import BailianAppModel
from ..client import BailianClient
from .crud import BailianRecordCRUD
from .schema import BailianRecordCreateSchema, BailianRecordOutSchema, BailianRecordQueryParam


async def _persist_call_record(auth: AuthSchema, record_crud: BailianRecordCRUD, record_data: dict) -> None:
    """写入调用记录并立即提交，避免请求因 CustomException 回滚时丢失失败统计。"""
    await record_crud.create_crud(data=record_data)
    await auth.db.commit()


class BailianRecordService:
    """问答记录服务层"""

    @classmethod
    async def detail_service(cls, auth: AuthSchema, id: int) -> dict:
        obj = await BailianRecordCRUD(auth).get_by_id_crud(id=id)
        if not obj:
            raise CustomException(msg="该问答记录不存在")
        return BailianRecordOutSchema.model_validate(obj).model_dump()

    @classmethod
    async def page_service(
        cls,
        auth: AuthSchema,
        page_no: int,
        page_size: int,
        search: BailianRecordQueryParam | None = None,
        order_by: list[dict[str, str]] | None = None,
    ) -> dict:
        search_dict = search.__dict__ if search else {}
        offset = (page_no - 1) * page_size
        return await BailianRecordCRUD(auth).page_crud(
            offset=offset,
            limit=page_size,
            order_by=order_by or [{"id": "desc"}],
            search=search_dict,
        )

    @classmethod
    async def delete_service(cls, auth: AuthSchema, ids: list[int]) -> None:
        if not ids:
            raise CustomException(msg="删除失败，删除对象不能为空")
        crud = BailianRecordCRUD(auth)
        for item_id in ids:
            if not await crud.get_by_id_crud(id=item_id):
                raise CustomException(msg=f"删除失败，ID为{item_id}的数据不存在")
        await crud.delete_crud(ids=ids)

    @classmethod
    async def statistics_service(cls, auth: AuthSchema, days: int = 30) -> dict:
        crud = BailianRecordCRUD(auth)
        by_date = await crud.count_by_date_crud(days=days)
        by_status = await crud.count_by_status_crud(days=days)
        recent_total = sum(item["count"] for item in by_date)
        success_total = sum(
            item["count"] for item in by_status if item.get("call_status") == "success"
        )
        failed_total = sum(
            item["count"] for item in by_status if item.get("call_status") == "failed"
        )
        return {
            "total": await crud.count_total_crud(),
            "recent_total": recent_total,
            "success_total": success_total,
            "failed_total": failed_total,
            "success_rate": round(success_total / recent_total * 100, 2) if recent_total else 0,
            "avg_response_time_ms": await crud.avg_response_time_crud(days=days),
            "days": days,
            "by_agent": await crud.count_by_agent_crud(days=days),
            "by_date": by_date,
            "by_source": await crud.count_by_source_crud(days=days),
            "by_status": by_status,
        }


class BailianRelayService:
    """百炼问答中转核心服务"""

    @classmethod
    async def ask(
        cls,
        *,
        auth: AuthSchema,
        app_config_id: int | None = None,
        app_config: BailianAppModel | None = None,
        question: str,
        session_id: str | None = None,
        source: str = "web",
        caller: str | None = None,
        parameters: dict[str, Any] | None = None,
    ) -> dict:
        question = question.strip()
        if not question:
            raise CustomException(msg="问题不能为空")

        if app_config is None:
            if not app_config_id:
                raise CustomException(msg="请指定智能体")
            app_config = await BailianAppCRUD(auth).get_by_id_crud(id=app_config_id)
            if not app_config:
                raise CustomException(msg="智能体配置不存在")
            if app_config.status != "0":
                raise CustomException(msg="该智能体已停用")

        local_session_id = session_id or str(uuid.uuid4())
        record_data = {
            "app_config_id": app_config.id,
            "agent_name": app_config.name,
            "question": question,
            "session_id": local_session_id,
            "source": source,
            "caller": caller,
            "tenant_id": app_config.tenant_id,
        }

        record_crud = BailianRecordCRUD(auth)
        bailian_session_id: str | None = None
        if session_id:
            try:
                bailian_session_id = await record_crud.get_latest_bailian_session_crud(
                    session_id=local_session_id,
                    app_config_id=app_config.id,
                )
            except Exception as exc:
                log.warning(f"获取百炼历史会话失败，已降级为新会话: {exc!s}")
                bailian_session_id = None

        merged_biz_params = merge_runtime_biz_params(
            app_config.default_parameters, parameters
        )

        try:
            result = await BailianClient.call_completion(
                app_id=app_config.app_id,
                api_key=app_config.api_key,
                prompt=question,
                session_id=bailian_session_id,
                parameters={},
                biz_params=merged_biz_params,
                retry_times=getattr(app_config, "retry_times", 2),
                read_timeout=getattr(app_config, "request_timeout", 120),
            )
            record_data["answer"] = result["answer"]
            record_data["bailian_session_id"] = result.get("session_id")
            record_data["response_time_ms"] = result.get("response_time_ms")
            record_data["call_status"] = "success"
        except CustomException as exc:
            record_data["call_status"] = "failed"
            record_data["error_message"] = exc.msg
            await _persist_call_record(auth, record_crud, record_data)
            raise

        record = await record_crud.create_crud(data=record_data)
        return {
            "answer": result["answer"],
            "session_id": local_session_id,
            "bailian_session_id": result.get("session_id"),
            "request_id": result.get("request_id"),
            "response_time_ms": result.get("response_time_ms"),
            "record_id": record.id if record else None,
            "agent_name": app_config.name,
        }

    @classmethod
    async def stream(
        cls,
        *,
        auth: AuthSchema,
        app_config_id: int,
        question: str,
        session_id: str | None = None,
        source: str = "web",
        caller: str | None = None,
        parameters: dict[str, Any] | None = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        question = question.strip()
        if not question:
            raise CustomException(msg="问题不能为空")

        app_config = await BailianAppCRUD(auth).get_by_id_crud(id=app_config_id)
        if not app_config:
            raise CustomException(msg="智能体配置不存在")
        if app_config.status != "0":
            raise CustomException(msg="该智能体已停用")
        if not getattr(app_config, "stream_enabled", True):
            raise CustomException(msg="该智能体未启用流式响应")

        local_session_id = session_id or str(uuid.uuid4())
        record_crud = BailianRecordCRUD(auth)
        bailian_session_id: str | None = None
        if session_id:
            try:
                bailian_session_id = await record_crud.get_latest_bailian_session_crud(
                    session_id=local_session_id,
                    app_config_id=app_config.id,
                )
            except Exception as exc:
                log.warning(f"获取百炼历史流式会话失败，已降级为新会话: {exc!s}")
                bailian_session_id = None

        merged_biz_params = merge_runtime_biz_params(
            app_config.default_parameters, parameters
        )
        record_data = {
            "app_config_id": app_config.id,
            "agent_name": app_config.name,
            "question": question,
            "session_id": local_session_id,
            "source": source,
            "caller": caller,
            "tenant_id": app_config.tenant_id,
        }
        answer_parts: list[str] = []
        latest_bailian_session_id: str | None = None
        latest_request_id: str | None = None
        start = time.perf_counter()

        yield {
            "event": "start",
            "session_id": local_session_id,
            "agent_name": app_config.name,
        }

        try:
            async for data in BailianClient.stream_completion(
                app_id=app_config.app_id,
                api_key=app_config.api_key,
                prompt=question,
                session_id=bailian_session_id,
                parameters={},
                biz_params=merged_biz_params,
                read_timeout=max(getattr(app_config, "request_timeout", 120), 180),
            ):
                output = data.get("output") or {}
                delta = str(output.get("text") or "")
                if delta:
                    answer_parts.append(delta)
                    yield {"event": "delta", "answer": delta}
                latest_bailian_session_id = output.get("session_id") or latest_bailian_session_id
                latest_request_id = data.get("request_id") or latest_request_id

            elapsed_ms = int((time.perf_counter() - start) * 1000)
            answer = "".join(answer_parts)
            record_data.update(
                {
                    "answer": answer,
                    "bailian_session_id": latest_bailian_session_id,
                    "response_time_ms": elapsed_ms,
                    "call_status": "success",
                }
            )
            record = await record_crud.create_crud(data=record_data)
            yield {
                "event": "done",
                "answer": answer,
                "session_id": local_session_id,
                "bailian_session_id": latest_bailian_session_id,
                "request_id": latest_request_id,
                "response_time_ms": elapsed_ms,
                "record_id": record.id if record else None,
                "agent_name": app_config.name,
            }
        except CustomException as exc:
            record_data["call_status"] = "failed"
            record_data["answer"] = "".join(answer_parts) or None
            record_data["error_message"] = exc.msg
            await _persist_call_record(auth, record_crud, record_data)
            yield {"event": "error", "message": exc.msg}

    @classmethod
    async def ask_by_token(
        cls,
        *,
        auth: AuthSchema,
        access_token: str,
        question: str,
        session_id: str | None = None,
        caller: str | None = None,
        biz_params: dict[str, Any] | None = None,
    ) -> dict:
        app_config = await BailianAppCRUD(auth).get_by_access_token_crud(access_token=access_token)
        if not app_config:
            raise CustomException(msg="无效的调用令牌", code=10401, status_code=401)
        return await cls.ask(
            auth=auth,
            app_config=app_config,
            question=question,
            session_id=session_id,
            source="api",
            caller=caller,
            parameters=biz_params,
        )

    @classmethod
    async def stream_by_token(
        cls,
        *,
        auth: AuthSchema,
        access_token: str,
        question: str,
        session_id: str | None = None,
        caller: str | None = None,
        biz_params: dict[str, Any] | None = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        app_config = await BailianAppCRUD(auth).get_by_access_token_crud(access_token=access_token)
        if not app_config:
            raise CustomException(msg="无效的调用令牌", code=10401, status_code=401)
        async for event in cls.stream(
            auth=auth,
            app_config_id=app_config.id,
            question=question,
            session_id=session_id,
            source="api",
            caller=caller,
            parameters=biz_params,
        ):
            yield event
