import json
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.background import BackgroundTask

from app.api.v1.module_system.auth.schema import AuthSchema
from app.common.response import ResponseSchema, SuccessResponse
from app.core.logger import log

from ..record.service import BailianRelayService
from .dependencies import get_open_auth, verify_app_token
from .schema import BailianOpenAskResponseSchema, BailianOpenAskSchema

BailianOpenRouter = APIRouter(prefix="/open", tags=["百炼对外接口"])


@BailianOpenRouter.post(
    "/ask",
    summary="对外问答接口",
    description="机器人/第三方系统通过 X-App-Token 调用，平台中转至百炼",
    response_model=ResponseSchema[BailianOpenAskResponseSchema],
)
async def open_ask_controller(
    data: BailianOpenAskSchema,
    token: Annotated[str, Depends(verify_app_token)],
    auth: Annotated[AuthSchema, Depends(get_open_auth)],
) -> JSONResponse:
    result = await BailianRelayService.ask_by_token(
        auth=auth,
        access_token=token,
        question=data.question,
        session_id=data.session_id,
        caller=data.caller,
        biz_params=data.biz_params,
    )
    log.info(f"对外百炼问答: caller={data.caller}, agent={result.get('agent_name')}")
    return SuccessResponse(data=BailianOpenAskResponseSchema(**result), msg="对话成功")


@BailianOpenRouter.post(
    "/stream",
    summary="对外流式问答（SSE）",
    description="与 /ask 相同鉴权，以 SSE 返回 start/delta/done/error",
)
async def open_stream_controller(
    data: BailianOpenAskSchema,
    token: Annotated[str, Depends(verify_app_token)],
    auth: Annotated[AuthSchema, Depends(get_open_auth)],
) -> StreamingResponse:
    generator = BailianRelayService.stream_by_token(
        auth=auth,
        access_token=token,
        question=data.question,
        session_id=data.session_id,
        caller=data.caller,
        biz_params=data.biz_params,
    )

    async def event_generator():
        try:
            async for event in generator:
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        except Exception as exc:
            log.error(f"对外百炼流式异常: {exc!s}")
            yield f"data: {json.dumps({'event': 'error', 'message': '流式响应失败'}, ensure_ascii=False)}\n\n"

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