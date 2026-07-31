from typing import Any

from pydantic import BaseModel, Field, field_validator


class BailianChatRequestSchema(BaseModel):
    """前端聊天请求"""

    app_config_id: int = Field(..., description="智能体配置ID")
    question: str = Field(..., description="用户问题")
    session_id: str | None = Field(default=None, description="会话ID")
    parameters: dict[str, Any] | None = Field(default=None, description="百炼自定义参数")

    @field_validator("question")
    @classmethod
    def validate_question(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("问题不能为空")
        return v

    @field_validator("parameters")
    @classmethod
    def validate_parameters(cls, v: dict[str, Any] | None) -> dict[str, Any] | None:
        if v is None:
            return v
        return {key: value for key, value in v.items() if value is not None and value != ""}


class BailianChatResponseSchema(BaseModel):
    """聊天响应"""

    answer: str = Field(..., description="智能体回答")
    session_id: str = Field(..., description="会话ID")
    bailian_session_id: str | None = Field(default=None, description="百炼会话ID")
    response_time_ms: int | None = Field(default=None, description="响应耗时(ms)")
    record_id: int | None = Field(default=None, description="记录ID")
    agent_name: str = Field(..., description="智能体名称")
