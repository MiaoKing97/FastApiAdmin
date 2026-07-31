from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query
from fastapi.responses import JSONResponse

from app.api.v1.module_system.auth.schema import AuthSchema
from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_params import PaginationQueryParam
from app.core.dependencies import AuthPermission
from app.core.router_class import OperationLogRoute

from .schema import BailianRecordOutSchema, BailianRecordQueryParam
from .service import BailianRecordService

BailianRecordRouter = APIRouter(
    route_class=OperationLogRoute, prefix="/record", tags=["百炼问答记录"]
)


@BailianRecordRouter.get(
    "/detail/{id}",
    summary="获取问答记录详情",
    response_model=ResponseSchema[BailianRecordOutSchema],
)
async def get_record_detail_controller(
    id: Annotated[int, Path(description="记录ID")],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:record:detail"]))],
) -> JSONResponse:
    result = await BailianRecordService.detail_service(id=id, auth=auth)
    return SuccessResponse(data=result, msg="获取成功")


@BailianRecordRouter.get(
    "/list",
    summary="查询问答记录列表",
    response_model=ResponseSchema[list[BailianRecordOutSchema]],
)
async def get_record_list_controller(
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[BailianRecordQueryParam, Depends()],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:record:query"]))],
) -> JSONResponse:
    result = await BailianRecordService.page_service(
        auth=auth,
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result, msg="查询成功")


@BailianRecordRouter.delete(
    "/delete",
    summary="删除问答记录",
    response_model=ResponseSchema[None],
)
async def delete_record_controller(
    ids: Annotated[list[int], Body(description="ID列表")],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:record:delete"]))],
) -> JSONResponse:
    await BailianRecordService.delete_service(auth=auth, ids=ids)
    return SuccessResponse(msg="删除成功")


@BailianRecordRouter.get(
    "/statistics",
    summary="问答统计",
    response_model=ResponseSchema[dict],
)
async def get_statistics_controller(
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:statistics:query"]))],
    days: Annotated[int, Query(ge=1, le=365, description="统计天数")] = 30,
) -> JSONResponse:
    result = await BailianRecordService.statistics_service(auth=auth, days=days)
    return SuccessResponse(data=result, msg="查询成功")
