"""增量同步 sys_menu.json 中缺失的菜单（按 route_path 判断）。"""

import json
from copy import deepcopy

from sqlalchemy import select

from app.api.v1.module_system.menu.model import MenuModel
from app.api.v1.module_system.role.model import RoleMenusModel, RoleModel
from app.api.v1.module_system.tenant.model import TenantMenuModel
from app.config.path_conf import SCRIPT_DIR
from app.core.database import async_db_session
from app.core.logger import log
from app.scripts.initialize import InitializeData


async def _collect_descendant_ids(session, root_id: int) -> list[int]:
    ids = [root_id]
    result = await session.execute(
        select(MenuModel.id).where(
            MenuModel.parent_id == root_id,
            MenuModel.is_deleted.is_(False),
        )
    )
    for child_id in result.scalars().all():
        ids.extend(await _collect_descendant_ids(session, child_id))
    return ids


async def sync_menus_by_route_paths(route_paths: list[str]) -> int:
    """
    将 JSON 中指定 route_path 的菜单树写入数据库（已存在则跳过）。

    返回:
    - int: 本次新同步的顶级菜单数量。
    """
    json_path = SCRIPT_DIR / "sys_menu.json"
    with open(json_path, encoding="utf-8") as f:
        all_menus: list[dict] = json.load(f)

    init = InitializeData()
    synced = 0

    async with async_db_session() as session:
        async with session.begin():
            for item in all_menus:
                route_path = item.get("route_path")
                if not route_path or route_path not in route_paths:
                    continue

                exists = await session.execute(
                    select(MenuModel.id).where(
                        MenuModel.route_path == route_path,
                        MenuModel.is_deleted.is_(False),
                    )
                )
                if exists.scalar():
                    log.info(f"菜单已存在，跳过: {route_path}")
                    continue

                objs = init._InitializeData__create_objects_with_children(  # noqa: SLF001
                    [deepcopy(item)], MenuModel
                )
                session.add_all(objs)
                await session.flush()

                new_menu = objs[0]
                new_ids = await _collect_descendant_ids(session, new_menu.id)
                log.info(f"✅ 已同步菜单: {item.get('name')} ({route_path}), 共 {len(new_ids)} 项")
                synced += 1

                role_result = await session.execute(
                    select(RoleModel).where(RoleModel.code == "ADMIN", RoleModel.is_deleted.is_(False))
                )
                admin_role = role_result.scalars().first()
                if admin_role:
                    for mid in new_ids:
                        link = await session.execute(
                            select(RoleMenusModel).where(
                                RoleMenusModel.role_id == admin_role.id,
                                RoleMenusModel.menu_id == mid,
                            )
                        )
                        if not link.scalars().first():
                            session.add(RoleMenusModel(role_id=admin_role.id, menu_id=mid))

                for mid in new_ids:
                    tm = await session.execute(
                        select(TenantMenuModel).where(
                            TenantMenuModel.tenant_id == 1,
                            TenantMenuModel.menu_id == mid,
                        )
                    )
                    if not tm.scalars().first():
                        session.add(TenantMenuModel(tenant_id=1, menu_id=mid))

    return synced
