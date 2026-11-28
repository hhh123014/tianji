import random
import uuid

from sqlalchemy.orm import scoped_session

from config import get_id, config_manager, logger
from dao.BaseDAO import BaseDAO
from dao.pojo import ChatSession
from dao.vo import SessionVO, Example


class ChatSessionDAO(BaseDAO):

    def __init__(self):
        pass

    def create_session(self, num: int, agent_id: int, user_id: int):
        """
        创建新的聊天会话，并随机选取示例。
            Args:
                num (int): 随机选取的示例数量
                agent_id (int): 智能体 ID
                user_id (int): 用户 ID

            Returns:
                SessionVO: 会话数据对象，包括示例列表
        """

        logger.debug("开始创建新的 ChatSession（示例数量: %d）", num)

        def _create(session: scoped_session):
            # 1) 创建一个聊天会话记录, 保存到数据库
            chat_session = ChatSession(
                id=get_id(),  # 全局唯一id
                session_id=uuid.uuid4().hex,  # 会话id
                user_id=user_id,
                agent_id=agent_id
            )
            session.add(chat_session)
            logger.debug("ChatSession 已创建：id=%s, session_id=%s", chat_session.id, chat_session.session_id)

            # 2) 创建返回的vo对象
            session_vo = SessionVO(
                sessionId=chat_session.session_id,
                title=config_manager.get(f"ai.{agent_id}.session.title"),
                describe=config_manager.get(f"ai.{agent_id}.session.describe"),
                examples=self.hot_examples(num, agent_id)
            )
            logger.debug("ChatSession 创建成功，session_id=%s", chat_session.session_id)
            return session_vo

        return self._execute(_create)

    # 热点问题
    def hot_examples(self, num: int = 3, agent_id: int = 1001):
        examples = config_manager.get(f"ai.{agent_id}.session.examples", [])
        examples = random.sample(examples, min(num, len(examples)))
        return [Example(title=e.get('title'), describe=e.get('describe')) for e in examples]


# 全局 ChatSessionDAO 实例
chat_session_dao = ChatSessionDAO()