import asyncio
import platform
from asyncio import WindowsSelectorEventLoopPolicy

import uvicorn
import nest_asyncio
from config import config_manager
from common import *
from web import app

# 应用 nest_asyncio 来解决调试器与 asyncio 的冲突
nest_asyncio.apply()


# ========================= 异步主入口 =========================
async def main():
    """异步主入口函数，用于启动 Web 服务"""
    await start_web()


# ========================= 启动 Web 服务 =========================
async def start_web():
    """启动 FastAPI Web 服务"""
    # 获取配置中的 host 和 port
    host = config_manager.get(SERVER_HOST)
    port = int(config_manager.get(SERVER_PORT))

    # 创建 uvicorn 配置
    config = uvicorn.Config(
        app,  # FastAPI 应用
        host=host,  # 绑定主机
        port=port,  # 绑定端口
        log_level="info",  # 日志等级
        access_log=False,  # 关闭访问日志
    )

    # 创建 uvicorn 异步服务器实例
    server = uvicorn.Server(config)

    # 异步启动服务器
    await server.serve()


# ========================= 项目入口 =========================
if __name__ == "__main__":
    # --- 解决 ProactorEventLoop 问题的关键代码 ---
    if platform.system() == "Windows":
        asyncio.set_event_loop_policy(WindowsSelectorEventLoopPolicy())

    # 使用 asyncio.run() 是最简单且兼容调试器的方式
    asyncio.run(main())
