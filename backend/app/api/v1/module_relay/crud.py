"""接口中转站 CRUD"""

from app.api.v1.module_system.auth.schema import AuthSchema
from app.core.base_crud import CRUDBase

from .model import RelayConfigModel, RelayLogModel
from .schema import (
    RelayConfigCreateSchema,
    RelayConfigUpdateSchema,
)


class RelayConfigCRUD(CRUDBase[RelayConfigModel, RelayConfigCreateSchema, RelayConfigUpdateSchema]):
    """接口配置数据层"""

    def __init__(self, auth: AuthSchema) -> None:
        super().__init__(model=RelayConfigModel, auth=auth)


class RelayLogCRUD(CRUDBase[RelayLogModel, None, None]):
    """调用日志数据层"""

    def __init__(self, auth: AuthSchema) -> None:
        super().__init__(model=RelayLogModel, auth=auth)
