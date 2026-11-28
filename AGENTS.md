# tianji 工作区

> 本文件管理 **D:/heima/code/tianji** 整个工作区。目录装载三个相互独立、可单独开 IDE 的项目，
> 工作区本身**不是** Git 仓库；只有 `tjxt` 是独立 Git 仓库。
> 项目级规则见各子目录的 `AGENTS.md`，其优先级高于本文件。

---

## 1. 目录地图

| 目录 | 角色 | 技术栈 | 端口 | Git |
| --- | --- | --- | --- | --- |
| `tjxt/` | 天机学堂业务主系统（17 个 Maven 模块） | Java 17 + Spring Boot 3.3.5 + Spring Cloud 2023.0.3 + Spring Cloud Alibaba + MyBatis-Plus 3.5.9 | 见 `tjxt/AGENTS.md` | 独立仓库，当前分支 `ac-1.0` |
| `agent-center-gateway/` | 智能体中心网关（独立 Spring Cloud Gateway，含 JWT 鉴权、限流、熔断降级） | Java 17 + Spring Boot 3.3.5 + Gateway + Nacos | 10086 | 否 |
| `agent_center/` | 智能体中心服务（多模型 / LangGraph 编排 / MCP / A2A，启动即注册到 Nacos） | Python 3.13 + FastAPI + LangChain/LangGraph + SQLAlchemy + Nacos SDK，包管理用 uv | 18089 | 否 |

三者共享同一套基础设施：MySQL `192.168.150.101:3306`、Nacos `192.168.150.101:8848`（命名空间
`f923fb34-cb0a-4c06-8fca-ad61ea61a3f0`）、Redis（经 Nacos `shared-redis.yaml` 下发）。

## 2. 进入协议

处理任何子任务前：

1. 读当前用户指令；
2. 读**对应子项目**的 `AGENTS.md`；
3. 读该子项目入口文件（`pom.xml` / `pyproject.toml` / `application.yml`）确认现状，不依赖旧记忆；
4. 再按需深入源码；
5. 不要因为看到目录就递归扫描全工作区。

## 3. 通用硬规则

- 只改动当前任务直接相关的文件；不为统一格式做全仓重写。
- **凭据零外泄**：`agent_center/application.yml`、各项目 Nacos 配置、JWT 私钥/公钥、数据库口令属敏感内容，
  不在对话中回显、不写进文档、不提交。需要确认键是否存在时只看键名。
- 完成必须**真实验证**（能编译 / 能启动 / 能跑测试），不能只声称完成。
- 动 `tjxt` 的 Git 前先 `git status` + `git diff`；不覆盖来源不明的改动，不擅自清理他人临时产物。
- 中文文件统一 UTF-8 无 BOM。

## 4. 跨项目约定

- 网关之间互不转发：`agent-center-gateway` 只管 `agent_center` 的对外入口，`tjxt/tj-gateway` 只管业务服务。
- 调用链：前端 → `agent-center-gateway`(10086, `/acs/**`) → `agent_center`(18089) → `tjxt` 业务服务；
  `tjxt/tj-aigc`(8094) 作为业务侧对接点反向调用 `agent_center`。
- 鉴权共用同一对 RSA 密钥：私钥在 `agent_center`（签发），公钥在两侧网关（校验）。
- 修改密钥、命名空间、数据库地址属于**跨项目破坏性操作**，先与用户确认。

## 5. 常见入口

| 用途 | 路径 |
| --- | --- |
| 业务后端规则 | `tjxt/AGENTS.md` |
| 智能体服务规则 | `agent_center/AGENTS.md` |
| 智能体网关规则 | `agent-center-gateway/AGENTS.md` |
