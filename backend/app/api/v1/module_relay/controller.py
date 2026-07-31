"""接口中转站 Controller"""

from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Request
from fastapi.responses import JSONResponse, Response

from app.api.v1.module_system.auth.schema import AuthSchema
from app.common.response import ResponseSchema, SuccessResponse
from app.core.base_params import PaginationQueryParam
from app.core.dependencies import AuthPermission
from app.core.exceptions import CustomException
from app.core.logger import log
from app.core.router_class import OperationLogRoute
from app.utils.excel_util import ExcelUtil

from .schema import (
    RelayConfigCreateSchema,
    RelayConfigOutSchema,
    RelayConfigQueryParam,
    RelayConfigToggleStatusSchema,
    RelayConfigUpdateSchema,
    RelayLogOutSchema,
    RelayLogQueryParam,
)
from .service import RelayConfigService, RelayLogService, RelayProxyService

# 接口配置路由
RelayConfigRouter = APIRouter(route_class=OperationLogRoute, prefix="/config", tags=["接口配置"])

# 调用日志路由
RelayLogRouter = APIRouter(route_class=OperationLogRoute, prefix="/log", tags=["调用日志"])

# 代理转发路由（直接放在 /relay 下，无需 /proxy 前缀）
RelayProxyRouter = APIRouter(tags=["接口代理"])


# ============ 接口配置 API ============

@RelayConfigRouter.get(
    "/list",
    summary="查询接口配置列表",
    response_model=ResponseSchema[list[RelayConfigOutSchema]],
)
async def get_config_list(
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[RelayConfigQueryParam, Depends()],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:config:query"]))],
) -> JSONResponse:
    """分页查询接口配置列表"""
    order_by = [{"created_time": "desc"}]
    if page.order_by:
        order_by = page.order_by
    result = await RelayConfigService.get_config_page_service(
        auth=auth,
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=order_by,
    )
    return SuccessResponse(data=result, msg="查询成功")


@RelayConfigRouter.get(
    "/detail/{id}",
    summary="查询接口配置详情",
    response_model=ResponseSchema[RelayConfigOutSchema],
)
async def get_config_detail(
    id: Annotated[int, Path(description="配置 ID")],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:config:detail"]))],
) -> JSONResponse:
    """查询接口配置详情"""
    result = await RelayConfigService.get_config_detail_service(auth=auth, id=id)
    return SuccessResponse(data=result, msg="查询成功")


@RelayConfigRouter.post(
    "/create",
    summary="创建接口配置",
    response_model=ResponseSchema[RelayConfigOutSchema],
)
async def create_config(
    data: RelayConfigCreateSchema,
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:config:create"]))],
) -> JSONResponse:
    """创建接口配置"""
    result = await RelayConfigService.create_config_service(auth=auth, data=data)
    log.info(f"创建接口配置成功：{data.name}")
    return SuccessResponse(data=result, msg="创建成功")


@RelayConfigRouter.put(
    "/update/{id}",
    summary="更新接口配置",
    response_model=ResponseSchema[RelayConfigOutSchema],
)
async def update_config(
    id: Annotated[int, Path(description="配置 ID")],
    data: RelayConfigUpdateSchema,
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:config:update"]))],
) -> JSONResponse:
    """更新接口配置"""
    result = await RelayConfigService.update_config_service(auth=auth, id=id, data=data)
    log.info(f"更新接口配置成功：{id}")
    return SuccessResponse(data=result, msg="更新成功")


@RelayConfigRouter.delete(
    "/delete",
    summary="删除接口配置",
    response_model=ResponseSchema[bool],
)
async def delete_config(
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:config:delete"]))],
    ids: list[int] = Body(..., description="配置 ID 列表"),
) -> JSONResponse:
    """删除接口配置"""
    result = await RelayConfigService.delete_config_service(auth=auth, ids=ids)
    log.info(f"删除接口配置成功：{ids}")
    return SuccessResponse(data=result, msg="删除成功")


@RelayConfigRouter.put(
    "/toggle-status",
    summary="切换接口状态",
    response_model=ResponseSchema[bool],
)
async def toggle_config_status(
    data: RelayConfigToggleStatusSchema,
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:config:update"]))],
) -> JSONResponse:
    """切换接口启用/禁用状态"""
    result = await RelayConfigService.toggle_status_service(
        auth=auth, id=data.id, status=data.status
    )
    log.info(f"切换接口状态成功：{data.id} -> {data.status}")
    return SuccessResponse(data=result, msg="操作成功")


@RelayConfigRouter.post(
    "/refresh-token/{id}",
    summary="刷新访问令牌",
    response_model=ResponseSchema[dict],
)
async def refresh_token(
    id: Annotated[int, Path(description="配置 ID")],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:config:update"]))],
) -> JSONResponse:
    """刷新接口访问令牌"""
    result = await RelayConfigService.refresh_token_service(auth=auth, id=id)
    log.info(f"刷新接口令牌成功：{id}")
    return SuccessResponse(data=result, msg="令牌已刷新")


@RelayConfigRouter.post(
    "/export",
    summary="导出接口配置",
)
async def export_config(
    search: Annotated[RelayConfigQueryParam, Depends()],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:config:export"]))],
) -> Response:
    """导出接口配置为 Excel"""
    result = await RelayConfigService.get_config_list_service(auth=auth, search=search)
    columns = [
        {"name": "接口名称", "key": "name"},
        {"name": "接口编码", "key": "code"},
        {"name": "请求方法", "key": "method"},
        {"name": "目标地址", "key": "target_url"},
        {"name": "中转路径", "key": "relay_path"},
        {"name": "状态", "key": "status"},
        {"name": "超时时间", "key": "timeout"},
        {"name": "日志记录", "key": "log_enabled"},
        {"name": "描述", "key": "description"},
        {"name": "创建时间", "key": "created_time"},
    ]
    return await ExcelUtil().export_excel(
        data=result, columns=columns, file_name="接口配置.xlsx"
    )


# ============ 调用日志 API ============

@RelayLogRouter.get(
    "/list",
    summary="查询调用日志列表",
    response_model=ResponseSchema[list[RelayLogOutSchema]],
)
async def get_log_list(
    page: Annotated[PaginationQueryParam, Depends()],
    search: Annotated[RelayLogQueryParam, Depends()],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:log:query"]))],
) -> JSONResponse:
    """分页查询调用日志列表"""
    order_by = [{"created_time": "desc"}]
    if page.order_by:
        order_by = page.order_by
    result = await RelayLogService.get_log_page_service(
        auth=auth,
        page_no=page.page_no,
        page_size=page.page_size,
        search=search,
        order_by=order_by,
    )
    return SuccessResponse(data=result, msg="查询成功")


@RelayLogRouter.get(
    "/detail/{id}",
    summary="查询调用日志详情",
    response_model=ResponseSchema[RelayLogOutSchema],
)
async def get_log_detail(
    id: Annotated[int, Path(description="日志 ID")],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:log:detail"]))],
) -> JSONResponse:
    """查询调用日志详情"""
    result = await RelayLogService.get_log_detail_service(auth=auth, id=id)
    return SuccessResponse(data=result, msg="查询成功")


@RelayLogRouter.delete(
    "/delete",
    summary="删除调用日志",
    response_model=ResponseSchema[bool],
)
async def delete_log(
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:log:delete"]))],
    ids: list[int] = Body(..., description="日志 ID 列表"),
) -> JSONResponse:
    """删除调用日志"""
    result = await RelayLogService.delete_log_service(auth=auth, ids=ids)
    log.info(f"删除调用日志成功：{ids}")
    return SuccessResponse(data=result, msg="删除成功")


@RelayLogRouter.post(
    "/export",
    summary="导出调用日志",
)
async def export_log(
    search: Annotated[RelayLogQueryParam, Depends()],
    auth: Annotated[AuthSchema, Depends(AuthPermission(["module_relay:log:export"]))],
) -> Response:
    """导出调用日志为 Excel"""
    # TODO: 实现日志导出
    return SuccessResponse(data=True, msg="导出成功")


# ============ 代理转发 API ============

@RelayProxyRouter.api_route(
    "/{config_id}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    summary="代理转发请求",
)
async def proxy_request(
    request: Request,
    config_id: str,
) -> Response:
    """代理转发请求到目标接口"""
    import json

    # 获取请求信息
    body = await request.body()
    headers = dict(request.headers)
    query_params = dict(request.query_params)
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")

    # 创建内部 auth 对象（代理接口暂不做权限校验）
    from app.api.v1.module_system.auth.schema import AuthSchema
    from app.core.database import async_db_session

    try:
        # 尝试将 config_id 转换为整数（ID）
        config_id_int = int(config_id)
    except (ValueError, TypeError):
        config_id_int = None

    async with async_db_session() as db:
        auth = AuthSchema(user=None, tenant_id=1, db=db)

        try:
            result = await RelayProxyService.proxy_request(
                auth=auth,
                config_id=config_id_int,
                config_code=config_id,  # 始终传递原始字符串，用于 code/name 查找
                method=request.method,
                headers=headers,
                query_params=query_params,
                body=body,
                client_ip=client_ip,
                user_agent=user_agent,
            )

            # 提交日志到数据库
            await db.commit()

            # 返回响应
            return Response(
                content=result["content"],
                status_code=result["status_code"],
                headers=result["headers"],
                media_type=result.get("content_type"),
            )
        except CustomException as e:
            # 提交错误日志到数据库
            await db.commit()
            error_response = {
                "error": True,
                "message": str(e.msg),
                "code": e.code,
                "config_id": config_id,
            }
            return Response(
                content=json.dumps(error_response, ensure_ascii=False),
                status_code=e.code or 500,
                media_type="application/json",
            )
        except Exception as e:
            # 提交异常日志到数据库
            await db.commit()
            error_response = {
                "error": True,
                "message": f"代理转发失败：{str(e)}",
                "code": 500,
                "config_id": config_id,
            }
            return Response(
                content=json.dumps(error_response, ensure_ascii=False),
                status_code=500,
                media_type="application/json",
            )
