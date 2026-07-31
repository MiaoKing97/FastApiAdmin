"""接口中转站 Pydantic Schema"""

from typing import Annotated

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field

from app.common.enums import QueueEnum
from app.core.base_schema import BaseSchema
from app.core.validator import DateTimeStr


# ============ 接口配置 ============

class RelayConfigCreateSchema(BaseModel):
    """接口配置创建"""
    name: str = Field(..., max_length=100, description="接口名称")
    code: str | None = Field(None, max_length=50, description="接口编码")
    target_url: str = Field(..., max_length=500, description="目标接口地址")
    headers: str | None = Field(None, description="自定义请求头(JSON数组:[{key,value,description}])")
    request_body: str | None = Field(None, description="请求体(JSON字符串)")
    method: str | None = Field("ALL", max_length=20, description="请求方法")
    status: int = Field(1, description="状态(1启用 0禁用)")
    timeout: int = Field(30, ge=1, le=300, description="超时时间(秒)")
    log_enabled: int = Field(1, description="是否记录日志(1是 0否)")
    token_enabled: int = Field(0, description="是否启用令牌验证(1是 0否)")
    access_token: str | None = Field(None, max_length=64, description="访问令牌")
    description: str | None = Field(None, max_length=500, description="描述")


class RelayConfigUpdateSchema(RelayConfigCreateSchema):
    """接口配置更新"""
    pass


class RelayConfigOutSchema(RelayConfigCreateSchema, BaseSchema):
    """接口配置响应"""
    model_config = ConfigDict(from_attributes=True)
    relay_path: str | None = None


class RelayConfigQueryParam:
    """接口配置查询参数"""
    def __init__(
        self,
        name: str | None = Query(None, description="接口名称"),
        target_url: str | None = Query(None, description="目标地址"),
        method: str | None = Query(None, description="请求方法"),
        status: int | None = Query(None, description="状态"),
        created_time: list[DateTimeStr] | None = Query(None, description="创建时间范围"),
    ) -> None:
        if name:
            self.name = (QueueEnum.like.value, name)
        if target_url:
            self.target_url = (QueueEnum.like.value, target_url)
        if method:
            self.method = (QueueEnum.eq.value, method)
        if status is not None:
            self.status = (QueueEnum.eq.value, status)
        if created_time and len(created_time) == 2:
            self.created_time = (QueueEnum.between.value, (created_time[0], created_time[1]))


class RelayConfigToggleStatusSchema(BaseModel):
    """切换状态"""
    id: int
    status: int


# ============ 调用日志 ============

class RelayLogOutSchema(BaseSchema):
    """调用日志响应"""
    model_config = ConfigDict(from_attributes=True)
    config_id: int | None = None
    config_name: str | None = None
    relay_path: str | None = None
    target_url: str | None = None
    request_method: str | None = None
    request_headers: str | None = None
    request_query: str | None = None
    request_body: str | None = None
    caller_ip: str | None = None
    caller_ua: str | None = None
    response_code: int | None = None
    response_body: str | None = None
    response_time: str | None = None
    status: str | None = None
    error_message: str | None = None


class RelayLogQueryParam:
    """调用日志查询参数"""
    def __init__(
        self,
        config_name: str | None = Query(None, description="接口名称"),
        request_method: str | None = Query(None, description="请求方法"),
        response_code: int | None = Query(None, description="响应状态码"),
        caller_ip: str | None = Query(None, description="调用方IP"),
        status: str | None = Query(None, description="状态"),
        created_time: list[DateTimeStr] | None = Query(None, description="调用时间范围"),
    ) -> None:
        if config_name:
            self.config_name = (QueueEnum.like.value, config_name)
        if request_method:
            self.request_method = (QueueEnum.eq.value, request_method)
        if response_code is not None:
            self.response_code = (QueueEnum.eq.value, response_code)
        if caller_ip:
            self.caller_ip = (QueueEnum.like.value, caller_ip)
        if status:
            self.status = (QueueEnum.eq.value, status)
        if created_time and len(created_time) == 2:
            self.created_time = (QueueEnum.between.value, (created_time[0], created_time[1]))
