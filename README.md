# 天机学堂（tianji）

一个以 **微服务架构** 为基础、并在原有在线教育业务系统上叠加 **AI 智能体中心** 的实践项目。

项目由三个可独立构建、独立运行的部分组成：业务后端 `tjxt`、智能体服务 `agent_center`，
以及为智能体服务提供统一入口的网关 `agent-center-gateway`。

---

## 项目组成

| 目录 | 说明 | 技术栈 | 端口 |
| --- | --- | --- | --- |
| [`tjxt/`](tjxt/) | 在线教育业务主系统，17 个 Maven 模块 | Java 17 · Spring Boot 3.3.5 · Spring Cloud 2023.0.3 · Spring Cloud Alibaba · MyBatis-Plus | 见下表 |
| [`agent_center/`](agent_center/) | 智能体中心，多模型接入与 LangGraph 编排 | Python 3.13 · FastAPI · LangChain / LangGraph · SQLAlchemy · uv | 18089 |
| [`agent-center-gateway/`](agent-center-gateway/) | 智能体中心对外网关 | Java 17 · Spring Cloud Gateway · Nacos | 10086 |

## 整体架构

```mermaid
graph TB
    subgraph Client["客户端"]
        Web["Web / 小程序"]
    end

    subgraph Gateway["网关层"]
        TJGw["tj-gateway :10010"]
        AgentGw["agent-center-gateway :10086"]
    end

    subgraph Business["业务服务 tjxt"]
        User["user-service :8082"]
        Course["course-service :8086"]
        Trade["trade-service :8088"]
        Exam["exam-service :8089"]
        Learning["learning-service :8090"]
        Other["media / search / pay / remark / promotion / data / message / auth"]
    end

    subgraph AI["智能体中心"]
        AgentCenter["agent_center :18089<br/>FastAPI + LangGraph"]
    end

    subgraph Infra["基础设施"]
        Nacos["Nacos :8848"]
        MySQL["MySQL :3306"]
        Redis["Redis :6379"]
        ES["Elasticsearch :9200"]
    end

    Web --> TJGw
    Web --> AgentGw
    TJGw --> User & Course & Trade & Exam & Learning & Other
    AgentGw --> AgentCenter
    Business --> Nacos & MySQL & Redis & ES
    AgentCenter --> Nacos & MySQL
```

业务服务通过 Nacos 完成服务注册与配置下发，网关按路径前缀做路由转发；
智能体中心的鉴权与服务注册复用同一套 Nacos 命名空间与 RSA 密钥体系。

## 业务模块与端口

| 模块 | 服务名 | 端口 | 网关前缀 |
| --- | --- | --- | --- |
| `tj-gateway` | gateway-service | 10010 | — |
| `tj-auth` | auth-service | Nacos 下发 | `/as/**` |
| `tj-user` | user-service | 8082 | `/us/**` |
| `tj-search` | search-service | 8083 | `/ss/**` |
| `tj-media` | media-service | 8084 | `/ms/**` |
| `tj-course` | course-service | 8086 | `/cs/**` |
| `tj-trade` | trade-service | 8088 | `/ts/**` |
| `tj-exam` | exam-service | 8089 | `/es/**` |
| `tj-learning` | learning-service | 8090 | `/ls/**` |
| `tj-remark` | remark-service | 8091 | `/rs/**` |
| `tj-promotion` | promotion-service | 8092 | `/prs/**` |
| `tj-data` | data-service | 8093 | `/ds/**` |
| `tj-aigc` | aigc-service | 8094 | `/ais/**` |
| `tj-message` | message-service | Nacos 下发 | `/sms/**` |
| `tj-pay` | pay-service | Nacos 下发 | `/ps/**` |
| `tj-api` / `tj-common` | 公共依赖库 | — | — |

网关配置了 `StripPrefix=1`，因此对外访问形如 `http://localhost:10010/cs/courses`。

## 环境要求

| 组件 | 版本 |
| --- | --- |
| JDK | 17 |
| Maven | 3.8+ |
| Python | 3.13.x |
| uv | 最新版 |
| MySQL | 8.0 |
| Redis | 5.0+ |
| Nacos | 2.x |
| Elasticsearch | 7.12 |

## 快速开始

### 1. 启动基础设施

先确保 Nacos、MySQL、Redis、Elasticsearch 可用，并在 Nacos 中导入各服务的配置文件
（`shared-spring.yaml`、`shared-redis.yaml`、`shared-mybatis.yaml`、`shared-logs.yaml`、
`shared-feign.yaml` 等，以及每个服务自己的 `<application-name>.yaml`）。

### 2. 启动业务服务

```bash
cd tjxt
mvn -DskipTests package

# 按依赖顺序启动：网关 → 公共能力服务 → 业务服务
java -jar tj-gateway/target/*.jar
java -jar tj-user/target/*.jar
java -jar tj-course/target/*.jar
```

### 3. 启动智能体服务

```bash
cd agent_center
uv sync                  # 依据 uv.lock 创建 .venv
uv run python main.py    # 监听 0.0.0.0:18089
```

### 4. 启动智能体网关

```bash
cd agent-center-gateway
mvn spring-boot:run      # 监听 10086
```

## 目录结构

```
tianji/
├── tjxt/                        # 业务主系统（独立 Git 仓库）
│   ├── tj-common/               # 通用工具、异常、常量
│   ├── tj-api/                  # Feign 客户端与 DTO 定义
│   ├── tj-gateway/              # 业务网关
│   ├── tj-auth/  tj-user/  tj-course/  tj-trade/
│   ├── tj-exam/  tj-learning/  tj-search/  tj-media/
│   ├── tj-pay/   tj-message/   tj-remark/  tj-promotion/
│   ├── tj-data/  tj-aigc/
│   └── pom.xml
├── agent_center/                # 智能体中心（Python）
│   ├── main.py                  # uvicorn 启动入口
│   ├── config/                  # 配置、数据库、ID、日志
│   ├── common/                  # 全局常量
│   ├── dao/                     # SQLAlchemy 数据访问层
│   ├── util/                    # HTTP、JSON、JWT、YAML 工具
│   ├── web/                     # FastAPI 应用与路由
│   ├── pyproject.toml
│   └── uv.lock
├── agent-center-gateway/        # 智能体网关
│   ├── src/main/java/com/agent/center/
│   └── pom.xml
├── AGENTS.md                    # 工作区约定
└── README.md
```

## 配置说明

各服务的数据库、Redis、日志等配置通过 `spring.config.import` 从 Nacos 拉取，
仓库内的 `application-local.yml` 只保留 Nacos 地址与命名空间。

> **注意**：`application-local.yml` 与 `application-dev.yml` 中的 IP 地址需要按实际环境调整。
> 使用 `local` profile 在宿主机运行服务时，`discovery.ip` 应填宿主机在虚拟网络中的地址；
> 服务运行在虚拟机内时，则填虚拟机自身地址。

## 开发约定

- 业务模块统一分层：`controller → service → mapper`，实体放 `domain`，按需拆分 `dto` / `vo` / `po`
- 跨服务调用统一走 `tj-api` 中的 Feign 客户端
- Python 侧依赖变更必须同步更新 `pyproject.toml` 与 `uv.lock`
- 中文文件统一 UTF-8 无 BOM 编码

更多细节见各子项目下的 [`AGENTS.md`](AGENTS.md)。

## 许可证

本项目为个人学习与技术实践的产物，业务模型参考了在线教育领域的通用设计。
项目自身新增的智能体中心与服务网关代码版权归作者所有，所用第三方依赖遵循其各自的许可证。
