# AI Agent 全栈工程师训练营课程代码

## Navigation

- [Week 01](./course_code/week01/)：从 Agent 全栈工程师能力与首个 Loop 出发，系统学习模型 API、Streaming、Prompt Engineering、Structured Output，并完成可治理的 LLM Gateway。
- [Week 02](./course_code/week02/)：从 Function Calling 与 Tool Use 出发，逐步完成工具协议与安全执行、MCP 接入、Runtime 治理，以及可审计的 Agent 工具基础设施。
- [Week 03](./course_code/week03/)：将 Tool Runtime 接入 pi Agent Loop，实现最大轮数、重复动作与完成条件等循环保护，叠加 Planning 计划层与证据校验；再补齐任务状态机、Checkpoint 与人工审批恢复，划定 pi-sandbox 与 OpenSandbox 执行边界，用 Agent Harness 把准备、修改、验证、异常处理、恢复与交付串成完整闭环；进而以 LangGraph 编排发布审批流水线（分支、并行、中断恢复、带预算循环），并以阶段三项目 project3 组合全部能力，交付可运行、可验证、可恢复的 Codebase Agent。
- [Week 04](./course_code/week04/)：Context Engineering（装配、优先级、预算、压缩与调试报告）与 Working Memory 组织每轮输入，用 OKF 建立可核对来源的跨会话长期记忆，用 LlamaIndex + Milvus 完成 RAG 五步实践（解析分块、混合检索、重排压缩、统一评估），再以 LLM Wiki 治理知识资产；项目四给 Codebase Agent 装上受治理的长期记忆与 RAG 检索。
- [Week 05](./course_code/week05/)：从 Multi-Agent 与 Subagent 的适用边界出发，把子任务写成可验收契约并处理聚合、冲突、串行交接与预算隔离；用 Skill 将审查方法沉淀为可复用能力包，完成订单接口审查、自动选择验证与权限边界设计；以 Agent 评测为主线，建立 Rubric、评测集、隔离运行与证据、程序/模型/人工评分、Trace 归因、版本对比和发布门禁；最终以 Skills + 多 Agent 交付可运行的 Eval Web 平台。
- [Week 06](./course_code/week06/)：从内网模型服务与推理部署出发，用 vLLM、量化、KV Cache 与压测建立容量基线；再以缓存、批处理/有界并发和 LiteLLM 路由降级优化性能与成本，用结构化日志、Langfuse Trace 与 Replay 排查 Agent 偏差，用 Prometheus/Grafana 分层监控业务、Agent、模型与安全指标；最后以发布清单、灰度、回滚和成本治理把能力组合成可部署、可监控、可审计的 Agent 平台。
- [Week 07](./course_code/week07/)：以 DeerFlow 企业级 Agent 平台源码为线索，贯通一次研究请求从 Gateway 受理、RunManager 与 Agent 图执行、StreamBridge 事件回传到终态核对的运行生命周期；解析主 Agent 工厂与工具装配、中间件管道与上下文预算、本地/容器沙箱边界、子 Agent + Skills 协作、Checkpoint 与幂等恢复、插件扩展契约和 Agent 评估体系，并以深度调研四课把研究计划、多源资料、证据矩阵、报告生成和成本/评估迭代串成完整案例，配套 `7-2/course-kit-student` 离线教学包。
