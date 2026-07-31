"""添加 headers 字段到 relay_config 表"""

import asyncio
from sqlalchemy import text
from app.core.database import async_engine


async def add_headers_column():
    """添加 headers 字段"""
    async with async_engine.connect() as conn:
        try:
            # 检查字段是否已存在
            result = await conn.execute(text("""
                SELECT COLUMN_NAME
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = 'testdb'
                AND TABLE_NAME = 'relay_config'
                AND COLUMN_NAME = 'headers'
            """))

            if result.fetchone():
                print("✅ headers 字段已存在，无需添加")
                return

            # 添加字段
            await conn.execute(text("""
                ALTER TABLE `relay_config`
                ADD COLUMN `headers` TEXT DEFAULT NULL COMMENT '自定义请求头(JSON)'
                AFTER `relay_path`
            """))
            await conn.commit()
            print("✅ 成功添加 headers 字段")

        except Exception as e:
            print(f"❌ 添加失败：{e}")
            raise


if __name__ == "__main__":
    asyncio.run(add_headers_column())
