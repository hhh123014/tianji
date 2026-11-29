from fastapi import APIRouter

from agent import AGENTS
from dao import chat_session_dao

# 创建路由对象
session_router = APIRouter()


# =============================请求体模型=============================

# =============================路由接口=============================
@session_router.post("")
async def create_session(n: int, agent_id: int, user_id: int):
    """
    创建新的聊天会话，并返回会话VO
    - n: 随机选取的示例数量
    - agent_id: 智能体ID
    - user_id: 用户ID
    """

    return chat_session_dao.create_session(n, agent_id, user_id)

@session_router.get("/hot")
async def hot_examples(n: int, agent_id: int):
    """
    获取指定智能体的热门示例
    - n: 需要返回的示例数量
    - agent_id: 智能体ID
    """
    return chat_session_dao.hot_examples(n, agent_id)


# 查询历史会话
@session_router.get("/history")
async def query_history_session(agent_id: int, user_id: int):
    """
    查询指定用户在某智能体下的历史会话，按时间分组返回
    """
    return chat_session_dao.query_history_session(agent_id, user_id)


# 更新历史会话标题
@session_router.put("/history")
async def update_history_session(agent_id: int, user_id: int, session_id: str, title: str):
    """
    修改历史会话的标题
    """
    return chat_session_dao.update_history_session(agent_id, user_id, session_id, title)


# 删除历史会话
@session_router.delete("/history")
async def delete_history_session(agent_id: int, user_id: int, session_id: str):
    """
    删除历史会话：先删除 Postgres 中的会话详情，再删除 MySQL 中的会话记录
    """
    agent = AGENTS.get(agent_id, None)
    if agent is None:
        return f"Agent not found (agentId={agent_id})"

    # 调用智能体的方法删除会话详情
    await agent.delete_session(session_id)

    # 删除数据库中的历史会话
    return chat_session_dao.delete_history_session(agent_id, user_id, session_id)


# 查询指定会话详情（放在最后，避免与 /history 等静态路径冲突）
@session_router.get("/{agent_id}/{user_id}/{session_id}")
async def session_detail(agent_id: int, user_id: int, session_id: str):
    """
    查询指定会话的聊天详情（用户问题 + AI 回复）
    """
    agent = AGENTS.get(agent_id, None)
    if agent is None:
        return f"Agent not found (agentId={agent_id})"

    # 调用智能体的 session_detail 方法，获取会话详情
    return await agent.session_detail(user_id, session_id)
