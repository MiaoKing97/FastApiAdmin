from dataclasses import dataclass

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field

from app.common.enums import QueueEnum
from app.core.base_schema import BaseSchema, UserBySchema
from app.core.validator import DateTimeStr


class BailianRecordOutSchema(BaseSchema, UserBySchema):
    """问答记录响应"""

    app_config_id: int = Field(..., description="应用配置ID")
    agent_name: str = Field(..., description="智能体名称")
    question: str = Field(..., description="用户问题")
    answer: str | None = Field(default=None, description="智能体回答")
    session_id: str | None = Field(default=None, description="本地会话ID")
    bailian_session_id: str | None = Field(default=None, description="百炼会话ID")
    source: str = Field(default="web", description="来源")
    caller: str | None = Field(default=None, description="调用方")
    response_time_ms: int | None = Field(default=None, description="响应耗时(ms)")
    call_status: str = Field(default="success", description="调用状态")
    error_message: str | None = Field(default=None, description="错误信息")
    model_config = ConfigDict(from_attributes=True)


class BailianRecordCreateSchema(BaseModel):
    """内部创建问答记录"""

    app_config_id: int
    agent_name: str
    question: str
    answer: str | None = None
    session_id: str | None = None
    bailian_session_id: str | None = None
    source: str = "web"
    caller: str | None = None
    response_time_ms: int | None = None
    call_status: str = "success"
    error_message: str | None = None


@dataclass
class BailianRecordQueryParam:
    """问答记录查询参数"""

    def __init__(
        self,
        agent_name: str | None = Query(None, description="智能体名称"),
        app_config_id: int | None = Query(None, description="应用配置ID"),
        source: str | None = Query(None, description="来源"),
        call_status: str | None = Query(None, description="调用状态"),
        question: str | None = Query(None, description="问题关键词"),
        created_time: list[DateTimeStr] | None = Query(
            None,
            description="创建时间范围",
            examples=["2025-01-01 00:00:00", "2025-12-31 23:59:59"],
        ),
    ) -> None:
        if agent_name:
            self.agent_name = (QueueEnum.like.value, agent_name)
        if app_config_id:
            self.app_config_id = (QueueEnum.eq.value, app_config_id)
        if source:
            self.source = (QueueEnum.eq.value, source)
        if call_status:
            self.call_status = (QueueEnum.eq.value, call_status)
        if question:
            self.question = (QueueEnum.like.value, question)
        if created_time and len(created_time) == 2:
            self.created_time = (QueueEnum.between.value, (created_time[0], created_time[1]))
