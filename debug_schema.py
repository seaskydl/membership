import asyncio

from tortoise import Tortoise, connections
from tortoise.utils import get_schema_sql

# 修改为你项目中 settings 的实际导入路径
from config import settings


async def main():
    config = {
        "connections": {
            "default": {
                "engine": "tortoise.backends.asyncpg",
                "credentials": {
                    "host": settings.DB_HOST,
                    "port": int(settings.DB_PORT),
                    "user": settings.DB_USER,
                    "password": settings.DB_PASSWORD,
                    "database": settings.DB_NAME,
                },
            }
        },
        "apps": {
            "models": {
                "models": [
                    "apps.models.user",
                    # 在这里补齐 register_database 中实际注册的模型
                ],
                "default_connection": "default",
            }
        },
    }

    await Tortoise.init(config=config)

    try:
        client = connections.get("default")
        sql = get_schema_sql(client, safe=True)
        print(sql)
    finally:
        await Tortoise.close_connections()


asyncio.run(main())