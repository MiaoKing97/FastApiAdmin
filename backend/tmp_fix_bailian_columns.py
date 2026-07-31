import asyncio

import asyncmy

DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "123456",
    "db": "testdb",
    "autocommit": True,
}

COLUMNS = {
    "default_parameters": "ALTER TABLE bailian_app ADD COLUMN default_parameters JSON NULL COMMENT '百炼默认自定义参数'",
    "retry_times": "ALTER TABLE bailian_app ADD COLUMN retry_times INT NOT NULL DEFAULT 2 COMMENT '接口重试次数'",
    "request_timeout": "ALTER TABLE bailian_app ADD COLUMN request_timeout INT NOT NULL DEFAULT 120 COMMENT '读取超时时间(秒)'",
    "stream_enabled": "ALTER TABLE bailian_app ADD COLUMN stream_enabled TINYINT(1) NOT NULL DEFAULT 1 COMMENT '是否启用流式响应'",
}


async def main() -> None:
    conn = await asyncmy.connect(**DB_CONFIG)
    cur = conn.cursor()
    await cur.execute(
        "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
        (DB_CONFIG["db"], "bailian_app"),
    )
    existing = {row[0] for row in await cur.fetchall()}
    missing = [name for name in COLUMNS if name not in existing]

    for name in missing:
        await cur.execute(COLUMNS[name])
        print(f"added: {name}")

    if not missing:
        print("all columns already exist")

    await cur.execute(
        "SELECT COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME IN (%s,%s,%s,%s)",
        (DB_CONFIG["db"], "bailian_app", "default_parameters", "retry_times", "request_timeout", "stream_enabled"),
    )
    print("current:", [row[0] for row in await cur.fetchall()])
    await cur.close()
    conn.close()


asyncio.run(main())
