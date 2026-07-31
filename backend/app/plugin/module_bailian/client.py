"""阿里云百炼 DashScope 应用 API 客户端。"""

import asyncio
import json
import time
from collections.abc import AsyncGenerator
from typing import Any

import httpx

from app.core.exceptions import CustomException
from app.core.logger import log

BAILIAN_API_BASE = "https://dashscope.aliyuncs.com/api/v1/apps"
_RETRY_STATUS_CODES = {408, 429, 500, 502, 503, 504}
_DEFAULT_TIMEOUT = httpx.Timeout(connect=10.0, read=120.0, write=20.0, pool=10.0)
_DEFAULT_LIMITS = httpx.Limits(
    max_connections=100,
    max_keepalive_connections=20,
    keepalive_expiry=30.0,
)
_CLIENT: httpx.AsyncClient | None = None
_SENSITIVE_KEYS = {
    "api_key",
    "access_token",
    "authorization",
    "token",
    "secret",
    "password",
}


class BailianClient:
    """百炼应用 completion 接口封装。"""

    @classmethod
    def _get_client(cls) -> httpx.AsyncClient:
        global _CLIENT
        if _CLIENT is None or _CLIENT.is_closed:
            _CLIENT = httpx.AsyncClient(timeout=_DEFAULT_TIMEOUT, limits=_DEFAULT_LIMITS)
        return _CLIENT

    @classmethod
    async def close(cls) -> None:
        global _CLIENT
        if _CLIENT and not _CLIENT.is_closed:
            await _CLIENT.aclose()
        _CLIENT = None

    @classmethod
    def _build_timeout(cls, read_timeout: int | None = None) -> httpx.Timeout:
        if not read_timeout:
            return _DEFAULT_TIMEOUT
        return httpx.Timeout(connect=10.0, read=float(read_timeout), write=20.0, pool=10.0)

    @classmethod
    def _build_payload(
        cls,
        *,
        prompt: str,
        session_id: str | None = None,
        parameters: dict[str, Any] | None = None,
        biz_params: dict[str, Any] | None = None,
        stream: bool = False,
    ) -> dict[str, Any]:
        input_data: dict[str, Any] = {"prompt": prompt}
        if session_id:
            input_data["session_id"] = session_id
        if biz_params:
            input_data["biz_params"] = biz_params

        payload: dict[str, Any] = {
            "input": input_data,
            "parameters": parameters or {},
            "debug": {},
        }
        if stream:
            payload["parameters"]["incremental_output"] = True
        return payload

    @classmethod
    def _headers(cls, api_key: str, *, stream: bool = False) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        if stream:
            headers["X-DashScope-SSE"] = "enable"
        return headers

    @classmethod
    def _mask_sensitive(cls, value: Any) -> Any:
        if isinstance(value, dict):
            masked: dict[str, Any] = {}
            for key, item in value.items():
                if any(secret_key in key.lower() for secret_key in _SENSITIVE_KEYS):
                    masked[key] = "****"
                else:
                    masked[key] = cls._mask_sensitive(item)
            return masked
        if isinstance(value, list):
            return [cls._mask_sensitive(item) for item in value]
        return value

    @classmethod
    def _safe_error_body(cls, text: str) -> str:
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return text[:200]
        return json.dumps(cls._mask_sensitive(data), ensure_ascii=False)[:500]

    @classmethod
    async def _post_with_retry(
        cls,
        *,
        url: str,
        headers: dict[str, str],
        payload: dict[str, Any],
        retry_times: int,
        read_timeout: int | None = None,
    ) -> httpx.Response:
        last_exc: Exception | None = None
        client = cls._get_client()
        for attempt in range(retry_times + 1):
            try:
                response = await client.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=cls._build_timeout(read_timeout),
                )
                if response.status_code not in _RETRY_STATUS_CODES or attempt >= retry_times:
                    return response
                log.warning(
                    f"百炼接口将重试: status={response.status_code}, attempt={attempt + 1}/{retry_times}"
                )
            except httpx.TimeoutException as exc:
                last_exc = exc
                if attempt >= retry_times:
                    raise CustomException(msg="百炼接口请求超时，请稍后重试") from exc
            except httpx.RequestError as exc:
                last_exc = exc
                if attempt >= retry_times:
                    log.error(f"百炼接口请求失败: type={exc.__class__.__name__}")
                    raise CustomException(msg="百炼接口请求失败，请检查网络") from exc
            await asyncio.sleep(min(0.5 * (2**attempt), 4.0))
        raise CustomException(msg="百炼接口请求失败，请稍后重试") from last_exc

    @classmethod
    async def call_completion(
        cls,
        *,
        app_id: str,
        api_key: str,
        prompt: str,
        session_id: str | None = None,
        parameters: dict[str, Any] | None = None,
        biz_params: dict[str, Any] | None = None,
        retry_times: int = 2,
        read_timeout: int | None = None,
    ) -> dict[str, Any]:
        """
        调用百炼应用 completion 接口。
        

        返回:
        - dict: 包含 answer、session_id、request_id、response_time_ms
        """
        url = f"{BAILIAN_API_BASE}/{app_id}/completion"
        payload = cls._build_payload(
            prompt=prompt,
            session_id=session_id,
            parameters=parameters,
            biz_params=biz_params,
        )

        start = time.perf_counter()
        response = await cls._post_with_retry(
            url=url,
            headers=cls._headers(api_key),
            payload=payload,
            retry_times=max(retry_times, 0),
            read_timeout=read_timeout,
        )
        elapsed_ms = int((time.perf_counter() - start) * 1000)

        if response.status_code != 200:
            body = cls._safe_error_body(response.text)
            log.error(f"百炼接口返回错误: status={response.status_code}, body={body}")
            raise CustomException(msg=f"百炼接口错误: {body}")

        data = response.json()
        if data.get("code"):
            message = data.get("message") or "百炼接口调用失败"
            raise CustomException(msg=message)

        output = data.get("output") or {}
        answer = output.get("text") or output.get("finish_reason") or ""
        if not answer and isinstance(output.get("text"), str):
            answer = output["text"]

        return {
            "answer": str(answer),
            "session_id": output.get("session_id"),
            "request_id": data.get("request_id"),
            "response_time_ms": elapsed_ms,
            "raw": data,
        }

    @classmethod
    async def stream_completion(
        cls,
        *,
        app_id: str,
        api_key: str,
        prompt: str,
        session_id: str | None = None,
        parameters: dict[str, Any] | None = None,
        biz_params: dict[str, Any] | None = None,
        read_timeout: int | None = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        url = f"{BAILIAN_API_BASE}/{app_id}/completion"
        payload = cls._build_payload(
            prompt=prompt,
            session_id=session_id,
            parameters=parameters,
            biz_params=biz_params,
            stream=True,
        )
        try:
            async with cls._get_client().stream(
                "POST",
                url,
                headers=cls._headers(api_key, stream=True),
                json=payload,
                timeout=cls._build_timeout(read_timeout),
            ) as response:
                if response.status_code != 200:
                    raw_body = await response.aread()
                    body = cls._safe_error_body(raw_body.decode("utf-8", errors="ignore"))
                    log.error(f"百炼流式接口返回错误: status={response.status_code}, body={body}")
                    raise CustomException(msg=f"百炼接口错误: {body}")
                async for line in response.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    text = line.removeprefix("data:").strip()
                    if text == "[DONE]":
                        break
                    try:
                        data = json.loads(text)
                    except json.JSONDecodeError:
                        continue
                    if data.get("code"):
                        raise CustomException(msg=data.get("message") or "百炼接口调用失败")
                    yield data
        except httpx.TimeoutException as exc:
            raise CustomException(msg="百炼流式接口请求超时，请稍后重试") from exc
        except httpx.RequestError as exc:
            log.error(f"百炼流式接口请求失败: type={exc.__class__.__name__}")
            raise CustomException(msg="百炼流式接口请求失败，请检查网络") from exc
