import asyncio
import uuid
from typing import AsyncIterable, Optional

from langchain_core.messages import HumanMessage
from langgraph.constants import START, END
from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph

from agent.BaseAgent import BaseAgent, make_sse_event, format_sse_data, STOP_EVENT
from agent.tianji import RobotState
from agent.tianji.nodes import IntentAgent, BuyAgent, ConsultAgent, RecommendAgent, KnowledgeAgent, UnknownAgent
from common import INTENT_TO_AGENT
from config import logger


# 机器人智能体
class RobotAgent(BaseAgent):
    # 声明用于 Graph 的所有节点智能体（节点 = 子 Agent）
    INTENT_MAPS = {
        "intent_agent": IntentAgent(),
        "recommend_agent": RecommendAgent(),
        "buy_agent": BuyAgent(),
        "consult_agent": ConsultAgent(),
        "knowledge_agent": KnowledgeAgent(),
        "unknown_agent": UnknownAgent(),
    }

    def __init__(self):
        self.graph: Optional[CompiledStateGraph] = None

    async def init(self):
        graph_builder = StateGraph(RobotState)

        # graph_builder.add_node("buy_agent",BuyAgent().execute)
        # 2) 将所有的节点(函数)添加到图
        for agent_name, agent in self.INTENT_MAPS.items():
            graph_builder.add_node(agent_name, agent.execute)

        # 3) 使用边将节点串链起来
        # 3-1) 开始->意图智能体
        graph_builder.add_edges(START,"intent_agent")

        # 3-2) 意图智能体->根据条件->分支智能体
        def intent_router_gate(state: RobotState):
            # 获取到意图
            intent = state.get("intent", "UNKNOWN")
            logger.debug(f"【IntentAgent】智能体识别到的意图：{intent}")
            return intent

        graph_builder.add_conditional_edges("intent_agent",self.intent_router_gate, INTENT_TO_AGENT)
        # 3-3) 分支智能体->END
        for target in INTENT_TO_AGENT.values():
            graph_builder.add_edge(target, END)

        # 4) 编译图
        self.graph = graph_builder.compile()
        logger.debug(f"【RobotAgent】编译图完成")

    # 执行智能体
    async def execute(self, question: str, session_id: str, user_token: str) -> AsyncIterable[str]:
        try:
            # 创建请求id
            request_id = uuid.uuid4().hex

            # 1) 构建config对象
            config = {"configurable": {
                "thread_id": session_id,  # 会话id,用于后面区分会话记忆
                "user_token": user_token,  # 将自定义参数传递给子智能体
                "request_id": request_id  # 将自定义参数传递给子智能体
                }
            }

            # 2) 构建请求消息对象
            inputs = {"messages": HumanMessage(question)}

            # 3) 执行图
            res = self.graph.astream(
                input=inputs,  # 输入内容
                config=config,  # 配置选项
                stream_mode="messages",  # 流模式
                subgraphs=True,  # 需要得到子图的输出
            )

            # 4) 返回处理结果
            try:
                async for node_info, (message, metadata) in res:
                    #  提前返回消息中的内容
                    content = getattr(message, "content", None)
                    if content:
                        yield make_sse_event(1001, content)
            except asyncio.CancelledError:
                # 客户端中断，也需要安全关闭流
                await res.aclose()
                raise
        except Exception as e:
            logger.exception(f"RobotAgent error:{e}")
            yield make_sse_event(2001, str(e))

        # SSE 最终停止事件（前端用于关闭流）
        yield format_sse_data(STOP_EVENT)

    # 定义智能体的id
    def id(self) -> int:
        return 1001

    # 查询返回会话明细
    async def session_detail(self, user_id: int, session_id: str) -> list:
        pass

    # 删除会话
    async def delete_session(self, session_id: str):
        pass


# 全局 RouterAgent 实例
robot_agent = RobotAgent()