from typing import Any

from pydantic import BaseModel, Field, field_validator


class BailianOpenAskSchema(BaseModel):
    """对外问答请求"""

    question: str = Field(..., description="用户问题")
    session_id: str | None = Field(default=None, description="会话ID")
    caller: str | None = Field(default=None, description="调用方标识（如机器人名称）")
    biz_params: dict[str, Any] | None = Field(
        default=None,
        description="业务参数，合并进百炼 input.biz_params（覆盖应用默认参数）",
    )

    @field_validator("question")
    @classmethod
    def validate_question(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("问题不能为空")
        return v


class BailianOpenAskResponseSchema(BaseModel):
    """对外问答响应"""

    answer: str
    session_id: str
    bailian_session_id: str | None = None
    response_time_ms: int | None = None
    record_id: int | None = None
    agent_name: str
