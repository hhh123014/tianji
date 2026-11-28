# agent_center 智能体中心服务

> Python 侧服务，端口 18089。提供多模型接入、LangGraph 编排、MCP 工具与 A2A 协议能力。
> 包管理用 **uv**（`pyproject.toml` + `uv.lock`）。目录下遗留的 conda `environment.yml` 仅为迁移参考，
> 已不再维护，新增依赖不要写进去。

## 1. 运行环境

- Python **3.13.x**（`requires-python = ">=3.13,<3.14"`），解释器与虚拟环境由 uv 管理，产物在 `.venv/`
- 关键依赖：fastapi 0.122 / uvicorn 0.38 / sse-starlette 3.0、langchain 1.1 + langgraph 1.0.4
  （含 langgraph-checkpoint-postgres 3.0.1）、langchain-openai、langchain-mcp-adapters、mcp 1.22、
  a2a-sdk 0.3.19、openai 2.8、dashscope、python-dotenv、nest-asyncio、
  SQLAlchemy 2.0 + psycopg + pymysql、redis、elasticsearch 8.13、nacos-sdk-python
- 代码风格：ruff（`line-length=120`，规则 `E,F,I,UP,B,SIM`）；测试 pytest + pytest-asyncio（auto 模式）

## 2. 目录职责

| 目录 | 职责 |
| --- | --- |
| `main.py` | 异步入口：加载配置 → 启动 uvicorn；Windows 下强制 `WindowsSelectorEventLoopPolicy`，并 `nest_asyncio.apply()` 以兼容调试器 |
| `config/` | `ConfigManager`（yaml 加载 + 点分键取值）、`DB`（SQLAlchemy engine / scoped_session）、`ID`（雪花/ULID）、`Logger`、`NacosConfig`（服务注册/发现与远程配置） |
| `common/` | 全局常量（配置键名、`INTENT_TO_AGENT` 意图映射、`GATEWAY_SERVICE_NAME`）与通用类型，`from common import *` 是项目约定的导入方式 |
| `agent/` | 智能体编排层：`BaseAgent`（抽象契约 + SSE 工具）、`Agent.py`（`AGENTS` 注册表，智能体 id → 实例） |
| `agent/tianji/` | 机器人智能体：`RobotAgent`（LangGraph 状态图编排，id=1001）、`RobotState`，及 `nodes/` 下各分支节点智能体 |
| `agent/tianji/nodes/` | `BaseNodeAgent` 及各意图节点：Intent、Recommend、Buy、Consult、Knowledge、Unknown |
| `dao/` | `BaseDAO` 及 ORM 数据访问层（`AppInfoDAO`、`ChatSessionDAO`），继承 `config.DB.Base` |
| `util/` | `HttpClientUtil`、`JsonUtil`、`JWTUtil`、`ProjectRoot`、`YamlLoader` |
| `web/` | FastAPI 实例 `app`（`WebApp.py`）、启动/关闭事件（Nacos 注册 + `AGENTS` 初始化/销毁） |
| `web/routers/` | 路由模块：`AuthRouter`（`/auth`）、`SessionRouter`（`/session`）、`ChatRouter`（`/chat`） |

## 3. 配置

- 主配置 `application.yml`，键名常量集中在 `common/`，分组为：
  `server.*`（host/port/logger）、`db.*`（url/连接池）、`jwt.*`（private_key/public_key/expire_hours）、
  `ai.session`（会话标题/描述/示例）、`ai.openai.*`（model/api-key/base-url/temperature/timeout）、
  `ai.agent.checkpointer.postgres.*`（LangGraph 检查点存储）、`nacos.*`（server-addr/namespace/group/discovery）。
- `ai.openai.api-key` 写的是 `${OPENAI_API_KEY}` 占位符，需保证该环境变量对**启动进程可见**
  （只在「机器」作用域设置时，`uv run` 与 IDE 可能读不到，需同步到用户级或改走 `.env`）。
- `config_manager.get(KEY)` 取值，**必须先加载**，否则抛 `RuntimeError("配置尚未加载…")`。
- `application.yml` 内含数据库口令与 JWT 私钥：**只读不改、不外传、不贴进对话或文档**。

## 4. 常用命令

```bash
cd agent_center
uv sync                 # 按 uv.lock 创建 .venv（走阿里云镜像）
uv run python main.py   # 启动服务，监听 0.0.0.0:18089
uv run ruff check .     # 静态检查
uv run pytest           # 测试（testpaths=tests）
```

首次安装依赖需要联网；沙箱内不可用时把命令交给用户在正常终端执行。

## 5. 智能体编排约定

- 所有智能体继承 `agent/BaseAgent.py` 的 `BaseAgent`，必须实现四个抽象成员：
  `execute(question, session_id, user_token) -> AsyncIterable[str]`、`id() -> int`、
  `session_detail(user_id, session_id)`、`delete_session(session_id)`；`init()` / `destroy()` 可选。
- 抽象成员**必须定义在类级别**（缩进 4 空格）。写进 `init()` 内部会变成局部函数，
  实例化时直接抛 `TypeError: Can't instantiate abstract class`。
- 新智能体在 `agent/Agent.py` 的 `AGENTS` 字典注册（智能体 id → 实例），`WebApp` 启动时会遍历调用 `init()`。
- 意图分支走 `common/Common.py` 的 `INTENT_TO_AGENT` 映射，新增意图需同步该常量与 `nodes/` 下的节点类。
- SSE 输出统一用 `BaseAgent` 提供的 `make_sse_event` / `format_sse_data` 与 `STOP_EVENT`。

## 6. 硬规则

- 新增第三方库**必须**同时改 `pyproject.toml` 并用 `uv lock` 更新 `uv.lock`，不允许裸 `pip install`。
- 配置读取一律走 `config_manager`，不在业务代码里硬编码主机、端口、密钥。
- 数据库会话使用 `SessionLocal`（scoped_session），不要手工 `create_engine`。
- 保持 uvicorn 单入口：业务能力加到 `web/` 的路由与 `dao/`、`util/` 中，不另起 `main` 脚本。
- 文件头与注释沿用现有中文注释风格，编码 UTF-8。
