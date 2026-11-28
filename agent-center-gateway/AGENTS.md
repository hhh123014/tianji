# agent-center-gateway 智能体中心网关

> 独立 Spring Cloud Gateway，端口 10086，仅负责智能体中心（`agent_center`，18089）的对外入口与鉴权。

## 1. 技术栈

Java 17 · Spring Boot 3.3.5 · Spring Cloud 2023.0.3 · Spring Cloud Alibaba 2023.0.3.2
（Nacos discovery + config、LoadBalancer）· Hutool 5.8.36 · Lombok · jjwt 0.9.1

## 2. 结构

| 类 / 文件 | 职责 |
| --- | --- |
| `com.agent.center.GatewayApplication` | 唯一启动类 |
| `com.agent.center.filter.AuthFilter` | `GlobalFilter` + `Ordered`，读 `jwt.public-key` 校验 `Authorization` 头，失败直接短路 |
| `com.agent.center.util.JwtUtils` | 基于 RSA 公钥解析并校验 token |
| `com.agent.center.config.ResolverConfiguration` | 限流 `KeyResolver` Bean（`apiKeyResolver`），供 `RequestRateLimiter` 使用 |
| `com.agent.center.fallback.FallbackController` | `/fallback/ac` 降级端点，熔断触发时返回兜底响应 |
| `src/main/resources/application.yml` | 端口、`spring.profiles.active=local`、应用名 `agent-center-gateway`、路由与过滤器 |
| `src/main/resources/application-local.yml` | Nacos 地址、命名空间、JWT 公钥、Redis、共享日志导入 |

## 3. 路由与过滤器

现有唯一路由：

| 项 | 值 |
| --- | --- |
| route id | `acs` |
| 目标 | `lb://agent-center`（负载均衡到 `agent_center`） |
| 断言 | `Path=/acs/**` |
| 过滤器 | `RequestRateLimiter`（依赖 Redis，本地默认 6379）+ `CircuitBreaker`（`agentCenterCircuitBreaker`） |
| 熔断降级 | `fallbackUri: forward:/fallback/ac` |
| 默认过滤器 | `StripPrefix=1`，转发时去掉 `/acs` 前缀 |

对外调用形如 `http://host:10086/acs/<agent_center 路径>`，转发到 `agent_center` 后 `/acs` 已被剥离。
新增下游服务时同步补 route、限流键解析与鉴权放行规则。

## 4. 构建与运行

```bash
cd agent-center-gateway
mvn -q -DskipTests package
mvn -q spring-boot:run
```

启动前需保证 Nacos 与 Redis 可达，否则 `spring.config.import` 阶段或限流器初始化直接失败。

## 5. 硬规则

- 公钥只用于校验，**私钥不进入本仓库**；密钥变更须与 `agent_center` 同步并先与用户确认。
- 不在网关写业务逻辑：只做路由、鉴权、限流、跨域。
- 修改路由前缀会影响前端与智能体中心的调用契约，改动前先确认调用方。
