# tjxt 天机学堂后端

> 独立 Git 仓库（当前分支 `ac-1.0`）。Maven 多模块单体分服务部署，统一由 Nacos 做注册与配置中心。

## 1. 技术栈基线

- Java 17（`maven.compiler.source/target=17`），Spring Boot 3.3.5 父工程
- Spring Cloud 2023.0.3 / Spring Cloud Alibaba 2023.0.3.2
- MyBatis-Plus 3.5.9、Lombok 1.18.36、Hutool 5.8.36、Knife4j/Swagger 2.2.19
- MySQL 8（驱动 8.0.23）、Redis/Redisson、Elasticsearch 7.12.1、XXL-Job 2.3.1、Seata 1.5.1
- Spring AI 1.0.0（`tj-aigc` 使用）

## 2. 模块 / 服务 / 端口

| 模块 | `spring.application.name` | 端口 | 网关前缀 |
| --- | --- | --- | --- |
| `tj-gateway` | gateway-service | 10010 | — |
| `tj-auth` | auth-service | 由 Nacos 下发 | `/as/**` |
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
| `tj-message` | message-service | 由 Nacos 下发 | `/sms/**` |
| `tj-pay` | pay-service | 由 Nacos 下发 | `/ps/**` |
| `tj-api` / `tj-common` | 公共库，无启动类 | — | — |

网关 `default-filters: StripPrefix=1`，因此对外路径形如 `http://host:10010/cs/courses`。

## 3. 包结构与分层

业务模块包根为 `com.tianji.<domain>`（如 `com.tianji.course`），启动类在 `com.tianji` 下。
固定分层：`controller` → `service`（含 `impl`）→ `mapper`（MyBatis-Plus `BaseMapper`），
实体放 `domain`，并按需拆 `domain/dto`、`domain/po`、`domain/vo`；`config`、`constants`、`enums`、
`handler`、`utils` 辅助。Mapper XML 位于各模块 `src/main/resources/mapper/`。

跨服务调用统一走 `tj-api` 中的 Feign 客户端，不在业务模块里自建 HTTP 客户端。

### 3.1 `tj-aigc` 模块（智能体接入点）

`tj-aigc` 是天机学堂侧对接智能体中心的唯一入口，稳定包结构为：

| 包 | 内容 |
| --- | --- |
| `com.tianji.aigc` | 启动类 `AIGCApplication` |
| `controller/` | `ChatController`（对话，SSE 流式）、`SessionController`（会话管理） |
| `service/` + `service/impl/` | `ChatService`、`ChatSessionService`、`AuthService` 及其实现 |
| `dto/` / `vo/` | `ChatDTO`；`ChatEventVO`、`MessageVO`、`SessionVO`、`ChatSessionVO`、`TemplateVO` |
| `config/` | `WebClientConfig`（调用 agent_center 的 WebClient） |
| `constant/`、`enums/` | `Constant`、`MessageTypeEnum`（消息类型） |

- 多环境配置齐全：`application.yml` 指定 profile，另有 `application-dev/local/test.yml`。
- 与 `agent_center`（18089）的调用经本模块的 WebClient，不直连模型供应商。
- 依赖 Spring AI 1.0.0（见父 pom `spring-ai.version`）。

## 4. 配置约定

- `application.yml` 只留 `server.port`、`spring.application.name` 与 `profiles.active`；
  数据源、Redis、日志等一律通过 `spring.config.import` 从 Nacos 拉取
  （`shared-spring.yaml`、`shared-redis.yaml`、`shared-logs.yaml`）。
- 本地 `application-local.yml` 只填 Nacos 地址与命名空间，**不要**在此新增业务密钥。
- 新增配置项优先落到 Nacos 对应服务的 yaml，而不是散落在代码常量里。

## 5. 构建与验证

```bash
cd tjxt
mvn -q -DskipTests package          # 全量编译
mvn -q -pl tj-course -am package    # 单模块 + 依赖
mvn -q -pl tj-course test           # 单模块测试
```

- 依赖需要联网从 Maven 中央仓拉取；受限沙箱内不可用时应交给用户在正常终端执行。
- 改完 Java 代码至少用 `mvn -pl <module> -am -q -DskipTests compile` 验证编译通过。
- 启动任一服务前确认 Nacos 与 MySQL 可达，否则会卡在配置导入阶段。

## 6. 硬规则

- 不修改 `tj-common` / `tj-api` 的公共约定（统一响应、异常、常量）去迁就单个服务。
- 不手工编辑 `target/`、`logs/`；它们已被 `.gitignore` 忽略。
- 提交前 `git status` / `git diff` 自查，不携带构建产物与本地配置。
