from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path
from fastapi.responses import JSONResponse

from app.api.v1.module_system.auth.schema import AuthSchema
from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_params import PaginationQueryParam
from app.core.base_schema import BatchSetAvailable
from app.core.dependencies import AuthPermission
from app.core.logger import log
from app.core.router_class import OperationLogRoute

from .schema import (
    BailianAppCreateSchema,
    BailianAppDetailSchema,
    BailianAppOutSchema,
    BailianAppQueryParam,
    BailianAppSimpleSchema,
    BailianAppUpdateSchema,
)
from .service import BailianAppService

BailianAppRouter = APIRouter(
    route_class=OperationLogRoute, prefix="/app", tags=["百炼应用配置"]
)


@BailianAppRouter.get(
    "/detail/{id}",
    summary="获取百炼应用配置详情",
    response_model=ResponseSchema[BailianAppDetailSchema],
)
async def get_app_detail_controller(
    id: Annotated[int, Path(description="配置ID")],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:app:detail"]))],
) -> JSONResponse:
    result = await BailianAppService.detail_service(id=id, auth=auth)
    return SuccessResponse(data=result, msg="获取成功")


@BailianAppRouter.get(
    "/list",
    summary="查询百炼应用配置列表",
    response_model=ResponseSchema[list[BailianAppOutSchema]],
)
async def get_app_list_controller(
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[BailianAppQueryParam, Depends()],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:app:query"]))],
) -> JSONResponse:
    result = await BailianAppService.page_service(
        auth=auth,
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=page.order_by,
    )
    return SuccessResponse(data=result, msg="查询成功")


@BailianAppRouter.get(
    "/available",
    summary="获取可用智能体列表",
    response_model=ResponseSchema[list[BailianAppSimpleSchema]],
)
async def get_available_apps_controller(
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:chat:query"]))],
) -> JSONResponse:
    result = await BailianAppService.available_list_service(auth=auth)
    return SuccessResponse(data=result, msg="查询成功")


@BailianAppRouter.post(
    "/create",
    summary="创建百炼应用配置",
    response_model=ResponseSchema[BailianAppDetailSchema],
)
async def create_app_controller(
    data: BailianAppCreateSchema,
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:app:create"]))],
) -> JSONResponse:
    result = await BailianAppService.create_service(auth=auth, data=data)
    log.info(f"创建百炼应用配置成功: {result.get('name')}")
    return SuccessResponse(data=result, msg="创建成功")


@BailianAppRouter.put(
    "/update/{id}",
    summary="修改百炼应用配置",
    response_model=ResponseSchema[BailianAppDetailSchema],
)
async def update_app_controller(
    data: BailianAppUpdateSchema,
    id: Annotated[int, Path(description="配置ID")],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:app:update"]))],
) -> JSONResponse:
    result = await BailianAppService.update_service(auth=auth, id=id, data=data)
    return SuccessResponse(data=result, msg="修改成功")


@BailianAppRouter.delete(
    "/delete",
    summary="删除百炼应用配置",
    response_model=ResponseSchema[None],
)
async def delete_app_controller(
    ids: Annotated[list[int], Body(description="ID列表")],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:app:delete"]))],
) -> JSONResponse:
    await BailianAppService.delete_service(auth=auth, ids=ids)
    return SuccessResponse(msg="删除成功")


@BailianAppRouter.patch(
    "/available/setting",
    summary="批量修改百炼应用状态",
    response_model=ResponseSchema[None],
)
async def batch_set_available_app_controller(
    data: BatchSetAvailable,
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:app:patch"]))],
) -> JSONResponse:
    await BailianAppService.set_available_service(auth=auth, data=data)
    return SuccessResponse(msg="修改成功")


@BailianAppRouter.post(
    "/regenerate-token/{id}",
    summary="重新生成对外调用令牌",
    response_model=ResponseSchema[BailianAppDetailSchema],
)
async def regenerate_token_controller(
    id: Annotated[int, Path(description="配置ID")],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:app:update"]))],
) -> JSONResponse:
    result = await BailianAppService.regenerate_token_service(auth=auth, id=id)
    return SuccessResponse(data=result, msg="令牌已重新生成")


@BailianAppRouter.post(
    "/test-connection/{id}",
    summary="测试百炼连接",
    response_model=ResponseSchema[dict],
)
async def test_connection_controller(
    id: Annotated[int, Path(description="配置ID")],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_bailian:app:detail"]))],
) -> JSONResponse:
    result = await BailianAppService.test_connection_service(auth=auth, id=id)
    return SuccessResponse(data=result, msg="连接成功")
