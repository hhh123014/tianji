from dataclasses import dataclass
from datetime import datetime


@dataclass
class ChatSessionVO:
    """
    ChatSessionVO 表示历史会话列表中单条会话的摘要信息。
    """
    # 会话ID，用于唯一标识当前会话
    session_id: str
    # 会话标题（默认为用户提出的第一个问题）
    title: str
    # 会话最后更新时间，用于按时间分组展示
    update_time: datetime
