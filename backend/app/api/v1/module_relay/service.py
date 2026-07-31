"""接口中转站 Service"""

import json
import secrets
import time
from urllib.parse import urlencode

import httpx

from app.api.v1.module_system.auth.schema import AuthSchema
from app.core.exceptions import CustomException

from .crud import RelayConfigCRUD, RelayLogCRUD, RelayLogModel
from .schema import (
    RelayConfigCreateSchema,
    RelayConfigOutSchema,
    RelayConfigQueryParam,
    RelayConfigUpdateSchema,
    RelayLogOutSchema,
    RelayLogQueryParam,
)


def generate_access_token() -> str:
    """生成访问令牌"""
    return f"rt_{secrets.token_hex(16)}"


class RelayConfigService:
    """接口配置服务层"""

    @classmethod
    async def get_config_page_service(
        cls,
        auth: AuthSchema,
        page_no: int,
        page_size: int,
        search: RelayConfigQueryParam | None = None,
        order_by: list[dict[str, str]] | None = None,
    ) -> dict:
        offset = (page_no - 1) * page_size
        result = await RelayConfigCRUD(auth).page(
            offset=offset,
            limit=page_size,
            search=search.__dict__ if search else {},
            order_by=order_by or [{"created_time": "desc"}],
            out_schema=RelayConfigOutSchema,
        )
        return result

    @classmethod
    async def get_config_detail_service(cls, auth: AuthSchema, id: int) -> dict:
        config = await RelayConfigCRUD(auth).get(id=id)
        if not config:
            raise CustomException(msg="接口配置不存在")
        return RelayConfigOutSchema.model_validate(config).model_dump()

    @classmethod
    async def create_config_service(cls, auth: AuthSchema, data: RelayConfigCreateSchema) -> dict:
        # 自动生成中转路径和令牌
        relay_path = f"/relay/{data.code or data.name}"
        access_token = generate_access_token()

        config_data = {
            **data.model_dump(),
            "relay_path": relay_path,
            "access_token": access_token,
        }
        config = await RelayConfigCRUD(auth).create(data=config_data)
        return RelayConfigOutSchema.model_validate(config).model_dump()

    @classmethod
    async def update_config_service(cls, auth: AuthSchema, id: int, data: RelayConfigUpdateSchema) -> dict:
        config = await RelayConfigCRUD(auth).get(id=id)
        if not config:
            raise CustomException(msg="接口配置不存在")
        updated = await RelayConfigCRUD(auth).update(id=id, data=data.model_dump(exclude_unset=True))
        return RelayConfigOutSchema.model_validate(updated).model_dump()

    @classmethod
    async def delete_config_service(cls, auth: AuthSchema, ids: list[int]) -> bool:
        await RelayConfigCRUD(auth).delete(ids=ids)
        return True

    @classmethod
    async def toggle_status_service(cls, auth: AuthSchema, id: int, status: int) -> bool:
        config = await RelayConfigCRUD(auth).get(id=id)
        if not config:
            raise CustomException(msg="接口配置不存在")
        await RelayConfigCRUD(auth).update(id=id, data={"status": status})
        return True

    @classmethod
    async def refresh_token_service(cls, auth: AuthSchema, id: int) -> dict:
        """刷新访问令牌"""
        config = await RelayConfigCRUD(auth).get(id=id)
        if not config:
            raise CustomException(msg="接口配置不存在")
        new_token = generate_access_token()
        await RelayConfigCRUD(auth).update(id=id, data={"access_token": new_token})
        return {"access_token": new_token}

    @classmethod
    async def get_config_list_service(
        cls,
        auth: AuthSchema,
        search: RelayConfigQueryParam | None = None,
        order_by: list[dict[str, str]] | None = None,
    ) -> list[dict]:
        configs = await RelayConfigCRUD(auth).list(
            search=search.__dict__ if search else {},
            order_by=order_by,
        )
        return [RelayConfigOutSchema.model_validate(c).model_dump() for c in configs]


class RelayLogService:
    """调用日志服务层"""

    @classmethod
    async def get_log_page_service(
        cls,
        auth: AuthSchema,
        page_no: int,
        page_size: int,
        search: RelayLogQueryParam | None = None,
        order_by: list[dict[str, str]] | None = None,
    ) -> dict:
        offset = (page_no - 1) * page_size
        result = await RelayLogCRUD(auth).page(
            offset=offset,
            limit=page_size,
            search=search.__dict__ if search else {},
            order_by=order_by or [{"created_time": "desc"}],
            out_schema=RelayLogOutSchema,
        )
        return result

    @classmethod
    async def get_log_detail_service(cls, auth: AuthSchema, id: int) -> dict:
        log = await RelayLogCRUD(auth).get(id=id)
        if not log:
            raise CustomException(msg="日志记录不存在")
        return RelayLogOutSchema.model_validate(log).model_dump()

    @classmethod
    async def delete_log_service(cls, auth: AuthSchema, ids: list[int]) -> bool:
        await RelayLogCRUD(auth).delete(ids=ids)
        return True

    @classmethod
    async def create_log_service(cls, auth: AuthSchema, data: dict) -> RelayLogModel:
        """创建日志记录（内部调用）"""
        return await RelayLogCRUD(auth).create(data=data)


class RelayProxyService:
    """接口代理转发服务"""

    @classmethod
    async def proxy_request(
        cls,
        auth: AuthSchema,
        method: str,
        headers: dict,
        query_params: dict,
        body: bytes | None,
        client_ip: str,
        user_agent: str,
        config_id: int | None = None,
        config_code: str | None = None,
    ) -> dict:
        """代理请求到目标接口"""
        import time

        # 查找配置：先按 ID，找不到再按 code，最后按 name
        config = None
        if config_id:
            config = await RelayConfigCRUD(auth).get(id=config_id)

        # ID 没找到，尝试按 code 查找
        if not config and config_code:
            configs = await RelayConfigCRUD(auth).list(search={"code": config_code})
            config = configs[0] if configs else None

        # code 也没找到，尝试按 name 查找
        if not config and config_code:
            configs = await RelayConfigCRUD(auth).list(search={"name": config_code})
            config = configs[0] if configs else None

        if not config:
            raise CustomException(
                msg=f"接口配置不存在 (尝试了 id={config_id}, code/name={config_code})",
                code=404
            )

        # 验证令牌（如果启用了令牌验证）
        if config.token_enabled == 1:
            # 从 header 或 query 中获取令牌
            token = None
            # 方式 1: Authorization: Bearer <token>
            auth_header = headers.get("authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header[7:]
            # 方式 2: X-Access-Token: <token>
            if not token:
                token = headers.get("x-access-token", "")
            # 方式 3: ?token=<token>
            if not token:
                token = query_params.get("token", "")

            if not token or token != config.access_token:
                raise CustomException(msg="访问令牌无效或缺失", code=401)

        if config.status != 1:
            raise CustomException(msg="接口已禁用", code=403)

        start_time = time.time()
        log_data = {
            "config_id": config.id,
            "config_name": config.name,
            "relay_path": config.relay_path,
            "target_url": config.target_url,
            "request_method": method,
            "request_headers": json.dumps(dict(headers), ensure_ascii=False),
            "request_query": json.dumps(query_params, ensure_ascii=False),
            "request_body": body.decode("utf-8", errors="ignore") if body else None,
            "caller_ip": client_ip,
            "caller_ua": user_agent,
        }

        try:
            # 构建目标 URL
            target_url = config.target_url
            if query_params:
                separator = "&" if "?" in target_url else "?"
                target_url = f"{target_url}{separator}{urlencode(query_params)}"

            # 合并请求头：自定义请求头优先（支持数组格式 [{key, value, description}]）
            merged_headers = {k: v for k, v in headers.items() if k.lower() not in ["host", "content-length"]}
            if config.headers:
                try:
                    custom_headers_list = json.loads(config.headers)
                    if isinstance(custom_headers_list, list):
                        # 新格式：数组 [{key, value, description}]
                        for item in custom_headers_list:
                            if isinstance(item, dict) and item.get("key"):
                                merged_headers[item["key"]] = item.get("value", "")
                    elif isinstance(custom_headers_list, dict):
                        # 兼容旧格式：对象 {key: value}
                        merged_headers.update(custom_headers_list)
                except json.JSONDecodeError:
                    pass

            # 准备请求体
            request_content = body
            if not request_content and config.request_body:
                request_content = config.request_body.encode("utf-8")

            # 转发请求
            async with httpx.AsyncClient(timeout=config.timeout) as client:
                response = await client.request(
                    method=method,
                    url=target_url,
                    headers=merged_headers,
                    content=request_content,
                )

            elapsed = round((time.time() - start_time) * 1000, 2)
            log_data["response_code"] = response.status_code
            log_data["response_body"] = response.text[:10000]  # 限制日志大小
            log_data["response_time"] = f"{elapsed}ms"
            log_data["status"] = "success"

            # 记录日志
            if config.log_enabled == 1:
                await RelayLogService.create_log_service(auth, log_data)

            # 移除会导致双重解压的响应头（httpx 已自动解压）
            response_headers = dict(response.headers)
            for header in ['content-encoding', 'transfer-encoding', 'content-length']:
                response_headers.pop(header, None)

            return {
                "status_code": response.status_code,
                "headers": response_headers,
                "content": response.content,
                "content_type": response.headers.get("content-type", "application/json"),
            }

        except httpx.TimeoutException:
            elapsed = round((time.time() - start_time) * 1000, 2)
            log_data["response_time"] = f"{elapsed}ms"
            log_data["status"] = "timeout"
            log_data["error_message"] = "请求超时"
            if config.log_enabled == 1:
                await RelayLogService.create_log_service(auth, log_data)
            raise CustomException(msg="请求目标接口超时", code=504)

        except Exception as e:
            elapsed = round((time.time() - start_time) * 1000, 2)
            log_data["response_time"] = f"{elapsed}ms"
            log_data["status"] = "failed"
            log_data["error_message"] = str(e)
            if config.log_enabled == 1:
                await RelayLogService.create_log_service(auth, log_data)
            raise CustomException(msg=f"请求目标接口失败: {str(e)}", code=502)
