import json
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.background import BackgroundTask

from app.api.v1.module_system.auth.schema import AuthSchema
from app.common.response import ResponseSchema, SuccessResponse
from app.core.dependencies import AuthPermission
from app.core.logger import log
from app.core.router_class import OperationLogRoute

from ..record.service import BailianRelayService
from .schema import BailianChatRequestSchema, BailianChatResponseSchema

BailianChatRouter = APIRouter(
    route_class=OperationLogRoute, prefix="/chat", tags=["百炼智能对话"]
)


@BailianChatRouter.post(
    "/ask",
    summary="智能对话（前端）",
    description="管理端聊天界面调用，中转至阿里云百炼",
    response_model=ResponseSchema[BailianChatResponseSchema],
)
async def chat_ask_controller(
    data: BailianChatRequestSchema,
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:chat:ask"]))],
) -> JSONResponse:
    caller = auth.user.username if auth.user else None
    result = await BailianRelayService.ask(
        auth=auth,
        app_config_id=data.app_config_id,
        question=data.question,
        session_id=data.session_id,
        source="web",
        caller=caller,
        parameters=data.parameters,
    )
    log.info(f"百炼对话成功: agent={result.get('agent_name')}")
    return SuccessResponse(data=BailianChatResponseSchema(**result), msg="对话成功")


@BailianChatRouter.post(
    "/stream",
    summary="智能对话流式输出（前端）",
    description="管理端聊天界面调用，通过 SSE 逐步返回百炼回答",
)
async def chat_stream_controller(
    data: BailianChatRequestSchema,
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:chat:ask"]))],
) -> StreamingResponse:
    caller = auth.user.username if auth.user else None
    generator = BailianRelayService.stream(
        auth=auth,
        app_config_id=data.app_config_id,
        question=data.question,
        session_id=data.session_id,
        source="web",
        caller=caller,
        parameters=data.parameters,
    )

    async def event_generator():
        try:
            async for event in generator:
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as exc:
            log.error(f"百炼流式响应异常: {exc!s}")
            yield f"data: {json.dumps({'event': 'error', 'message': '流式响应失败，请重试'}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
        background=BackgroundTask(generator.aclose),
    )
