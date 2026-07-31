from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.module_system.auth.schema import AuthSchema
from app.core.dependencies import db_getter
from app.core.exceptions import CustomException
from app.core.tenant import set_current_tenant


async def verify_app_token(
    request: Request,
    x_app_token: Annotated[str | None, Header(alias="X-App-Token")] = None,
) -> str:
    """验证对外调用令牌（机器人/第三方系统）。"""
    token = x_app_token
    if not token:
        authorization = request.headers.get("Authorization", "")
        if authorization.lower().startswith("bearer "):
            token = authorization[7:].strip()
    if not token:
        raise CustomException(msg="缺少调用令牌 X-App-Token", code=10401, status_code=401)
    return token


async def get_open_auth(
    token: Annotated[str, Depends(verify_app_token)],
    db: AsyncSession = Depends(db_getter),
) -> AuthSchema:
    """为对外接口构建认证上下文（无登录用户，按应用租户隔离）。"""
    from ..app.crud import BailianAppCRUD

    auth = AuthSchema(db=db, check_data_scope=False)
    app_config = await BailianAppCRUD(auth).get_by_access_token_crud(access_token=token)
    if not app_config:
        raise CustomException(msg="无效的调用令牌", code=10401, status_code=401)
    set_current_tenant(app_config.tenant_id, False)
    auth.tenant_id = app_config.tenant_id
    return auth
