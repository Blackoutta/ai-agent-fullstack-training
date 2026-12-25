# Week 07

> 本周课件已整理到 `course_materials/week07/`；深度调研四课的配套代码位于 `course_code/week07/7-2/course-kit-student/`，软件工厂四课的配套代码与接入配置位于 `course_code/week07/7-3/`。本页按课件与教学包内容整理课程索引与要点。

| 小节 | 主题 | 主要内容 |
| --- | --- | --- |
| [1-1](../../course_materials/week07/1-1_请求入口与运行生命周期.pdf) | 请求入口与运行生命周期 | 以企业知识库 RAG 技术调研为案例，拆开客户端、Gateway、Harness 与工具/基础设施四层，区分 Thread（持续对话）、Run（一次执行）与 Agent State；沿 `thread_runs.py` 的 `create_run` / `stream_run` → `start_run` 看请求路由，理解 `RunManager` 的运行记录与任务句柄、`worker.py` 的 `run_agent` 图执行、`StreamBridge` 的实时事件与持久化记录差异；最后区分界面断连、用户取消与任务终态，核对部分产物和运行状态。 |
| [1-2](../../course_materials/week07/1-2_主Agent工厂与工具组装.pdf) | 主 Agent 工厂与工具组装 | 固定问题与模型、只改变工具范围，观察研究助手与只读助手的差异；梳理 Agent 装配的模型、工具、提示、中间件、状态、检查点与子任务依赖，对比 `make_lead_agent` 的应用配置路径与 `create_deerflow_agent` 的可复用工厂路径；按“已注册 → 已装配 → 模型可见 → 允许执行”逐层检查工具可用性，理解 `features + extra_middleware` 与完整 `middleware` 两种互斥装配模式，并检查模型标识、输入工具、输出限制与凭据注入。 |
| [1-3](../../course_materials/week07/1-3_中间件管道与上下文治理.pdf) | 中间件管道与上下文治理 | 长调研任务中，必要约束、任务进度、工具证据与新增材料会持续挤占上下文；按 Agent 前置、模型前置、工具包裹层与返回处理选择中间件挂载点，区分单次模型输入预算与整个 Run 的累计用量；通过 `build_middlewares` 追踪条件启用与插入顺序，理解动态上下文、记忆注入、Token 预算、工具输出预算、Skill 工具策略与工具结果结构清理；最后按“关键约束丢失、工具结果过长、任务提前停止、统计异常”定位源码。 |
| [1-4](../../course_materials/week07/1-4_沙箱执行与安全边界.pdf) | 沙箱执行与安全边界 | 调研报告需要运行脚本整理资料并生成附件，因此要同时准备命令失败、超时与部分产物路径；区分本地执行与容器执行的权限、路径、挂载、身份、网络与资源边界，理解上传材料、Agent 可见路径、实际执行目录和交付入口之间的映射；沿 `SandboxProvider` 的 `acquire/get/release` 与 `Sandbox` 的 `execute_command`、文件读写接口阅读本地沙箱和容器后端，核对路径规范化、符号链接、凭据/环境变量传递、异常传播、资源释放与产物保留。 |
| [1-5](../../course_materials/week07/1-5_子Agent协作与Skills复用.pdf) | 子 Agent 协作与 Skills 复用 | 以六篇论文的文献综述为例，判断任务是否适合拆成可独立验收的抽取批次；为子任务写清目标、材料、工具与限制、输出结构、缺失值与验收条件，理解主 Agent 通过 `task` 工具进入 `SubagentExecutor`、以受限工具集合和独立初始状态执行，并用 `context_snapshot` 传递“足够完成任务”的上下文而非完整父对话；梳理 Skill 的 `SKILL.md`、`scripts/`、模板与参考资料，观察 `systematic-literature-review` 从范围、arXiv 检索、子任务抽取、主题综合到报告引用的证据链。 |
| [1-6](../../course_materials/week07/1-6_持久化、检查点与运行恢复.pdf) | 持久化、检查点与运行恢复 | 报告写到一半中断时，模型调用前、工具执行后、报告写入后、外部写入后需要的恢复证据不同；区分检查点、Run 记录、事件、记忆与产物，恢复前核对 Thread/检查点定位、运行图与状态结构兼容、工具/文件/环境可用以及外部副作用；用稳定业务键把多次调用尝试归并为一次业务操作，阅读 Checkpointer Provider、`store/base.py` 的 `run_id` 关联与 `checkpoint_state → 请求入口 → run_agent` 恢复路径，并针对四种中断位置决定重跑、查询结果、核对产物或人工确认。 |
| [1-7](../../course_materials/week07/1-7_DeerFlow插件扩展机制.pdf) | DeerFlow 插件扩展机制 | 先判断需求属于工具、MCP、Skill 还是 Python 平台扩展，再选择扩展方式；理解 `deerflow-extension-api` 公开契约、`install(registry, config)` 注册入口、安装/启动注册/运行/关闭的生命周期，以及 Python 扩展作为可信部署代码的权限与配置边界；通过 `middlewares`、`task_lifecycle`、`system_model_observer`、`service`、`routers` 注册能力，区分任务作用域与应用作用域，观察工具调用统计中间件如何保持原返回值与异常传播，并用安装、启用、禁用、重启验证扩展。 |
| [1-8](../../course_materials/week07/1-8_建立Agent评估体系.pdf) | 建立 Agent 评估体系 | 报告“格式完整”不等于“业务合格”，评估要同时检查结果、证据、轨迹与资源；用 30 条教学集（20 条开发、10 条独立保留）覆盖正常、模糊、工具故障、权限/材料风险与长任务；组合程序规则、模型辅助评分与人工复核，理解 `case_id`/`split`/`fixture_id`/`must`/`must_not`/`rubric`/`budget`/`repetitions` 的用例结构、最小评估运行器、0/1/2 分 Rubric、公平 A/B 对比、发布门槛与 CI 接入，以及失败样本回流与评估集维护。 |

## 2-X 深度调研

| 课程 | 主题 | 主要内容 |
| --- | --- | --- |
| [2-1](../../course_materials/week07/2-X_深度调研/2-1_研究任务设计与Skill方法论封装.pdf) | 研究任务设计与 Skill 方法论封装 | 从 DeerFlow DeepResearch 的架构演进进入企业知识库 RAG 选型案例，把业务问题转成研究约定：目标与范围、比较维度、来源与限制、交付与验收；用 `research_plan.json` 记录 `scope`、`dimensions`、`sources`、`deliverables`、`assumptions` 与 `open_questions`，对缺失信息区分“影响重大需澄清”和“可暂定需记录假设”；借鉴官方文献综述 Skill 组织 `SKILL.md`、`references/`、`templates/`、`scripts/`，先写报告验收标准，再演示完整需求、约束变化与跨场景迁移。 |
| [2-2](../../course_materials/week07/2-X_深度调研/2-2_多源数据接入与研究任务编排.pdf) | 多源数据接入与研究任务编排 | 官方资料、论文与内部文档回答不同问题，统一返回 `source_id`、`title`、`locator`、`content`、`published_at`、`retrieved_at` 与 `status`；主 Agent 按比较维度或资料批次拆子任务，公开检索与内部检索可并行，但要设置并发/重试上限与阶段检查点；把维度改写成可回答的检索问题，适配公开资料 Tool 与内部知识 Tool 的身份/权限边界，将 URL、文档 ID、章节映射为统一 `locator`，把限定 `source_ids` 的资料交给受限子 Agent，按 `source_id` 合并结果并保留 `empty`、`error` 与未覆盖维度。 |
| [2-3](../../course_materials/week07/2-X_深度调研/2-3_交叉验证证据链与报告生成.pdf) | 交叉验证、证据链与报告生成 | 引用链接存在不代表结论成立，先检查来源独立性、时间/版本/口径/实验条件的可比性以及支持、反向或证据不足关系；用 `claim_id`、`evidence_id`、`source_id`、`locator`、`excerpt`、`relation` 组织证据矩阵，把“便宜”“安全”“效果最好”等复合评价拆成可核验主张；报告区分事实、推断与建议，支持且条件一致时给有条件结论，冲突时并列依据，证据不足时保留未知；生成 Markdown 与 HTML 报告，保留引用 ID、运行记录与版本，修正冲突后重新生成并检查摘要与正文一致。 |
| [2-4](../../course_materials/week07/2-X_深度调研/2-4_工程化运行成本控制与Skill评估迭代.pdf) | 工程化运行、成本控制与 Skill 评估迭代 | 部署平台与运行工具是两件事，研究任务要分别约束上下文容量、单次输出、Run 累计 Token 预算、工具次数/并发/超时；评估同时看结果质量（完成度、证据、分析、报告可用性）与执行过程（失败处理、权限边界、停止原因、耗时/Token/人工复核）；固定任务、材料、模型与评分标准做 A/B，记录代码、Skill、模板与材料版本、运行配置和 `run_id`，在响应后累计用量并处理警告/硬停止阈值；最后用小型评估集、程序检查 + 模型评分 + 人工复核、v1→v2 单规则修改和四次作业串成完整研究平台案例。 |

## 7-2 课程代码

- `7-2/course-kit-student/`：配套 2-X 深度调研四课的离线教学包，要求 Python 3.10+，默认不调用模型、不需要网络或 API Key。入口 `course.py` 提供 `doctor`、`plan`、`collect`、`extract`、`report`、`check`、`run`、`evaluate`、`compare` 等命令。
- `skill/SKILL.md`、`adapters/mapping.py`、`claims/workbook.json` 分别是四课的学生修改区；`fixtures/` 保存公开快照与教学合成材料，`answers/` 与 `run-examples/` 保存参考结果，`tests/` 为包级检查，`docs/` 提供实验指南、字段约定与可选 DeerFlow 真机接入说明。
- 常用验证：`python3 course.py doctor`、`python3 -m unittest discover -s tests -v`。离线模式只验证字段、来源关联、失败处理、报告一致性和课程策略，不把 Python 工作线程称为子 Agent，也不证明模型质量。

## 7-3 软件工厂教学包

- `7-3/course-kit/`：SoftwareFactory 实验包，对应 7-3 软件工厂四课（架构与需求建模、多角色 Agent 与 GitHub Channel 接入、ACP 编码集成与开发质量控制、PR 交付与 CI 验证及持续评估）。要求 Python 3.10+，入口 `course.py` 提供 `doctor`、`test`、`plan`、`check-plan` 等命令；贯穿案例是在已有工单 API 增加 `priority` 筛选，经历需求、交接、实现、审查、测试与 PR 交付。
- `app/` 与 `tests/`：可运行工单 API 及基线/验收测试；`skills/`、`roles/` 为学员编辑区；`fixtures/`、`templates/` 提供固定样例与填写模板；`checkpoints/C1–C3/` 为下一课的参考起点；`docs/` 含 `STUDENT_LABS.md`（四次 30 分钟作业）、`LIVE_INTEGRATION.md`（真实 DeerFlow、GitHub Channel、ACP 接入）与 `SCHEMAS.md`（产物字段与执行模式）。
- 离线模式只验证固定样例、字段规则和课程策略，不调用模型，也不代表真实 DeerFlow、GitHub 或 ACP 联调；`demo-acme` 等仅为公开教学凭据，不是生产认证。
- `7-3/DeerFlow集成/`：DeerFlow 接入 GitHub Channel 与 ACP 的示例配置与操作指南，均为占位值、不含真实凭据。按 `DeerFlow-course/README.md` 逐项合并：`config/01-gateway.yaml`（Gateway 与 `agents_api`）、`02-github-app.json`（GitHub MCP 频道）、`03-product.yaml`（product 角色配置）、`04-acp.yaml`（ACP 部署级配置）、`gateway.env.example`（环境变量占位）；`agents/` 提供 product、architect、developer、qa 四个角色 JSON，`course-requirement-analysis.skill` 为课程技能包；另附 `DeerFlow_GitHub_ACP_配置指南.md`、`DeerFlow_DooD_ACP_接入说明.md`、`deerflow-github-webhook.py`、`deerflow-github-app-pem.patch` 与 `DeerFlow_GitHub_ACP_示例配置.zip`。
- 使用前核对部署版本与路径，账号、App、仓库名与文件路径需要替换；不要整包导入配置，也不要把填好凭据的文件放回仓库。

## 目录说明

- `course_materials/week07/`：`1-1` 至 `1-8` 八份 DeerFlow 企业级 Agent 平台架构解析课件，覆盖请求生命周期、Agent 工厂与工具、中间件与上下文、沙箱、子 Agent 与 Skills、检查点恢复、插件扩展和评估体系。
- `course_materials/week07/2-X_深度调研/`：`2-1` 至 `2-4` 四份 60 分钟深度调研专题课件，按“研究任务与 Skill → 多源资料与任务编排 → 交叉验证与报告 → 运行成本与评估迭代”递进。
- `course_code/week07/7-2/course-kit-student/`：深度调研四课的离线教学代码包，覆盖研究计划、资料映射、证据矩阵、报告检查、运行预算与 A/B 评估。
- `course_code/week07/7-3/course-kit/`：软件工厂四课的离线教学包，覆盖工单 API、需求建模、多角色交接、审查测试与 PR 交付记录。
- `course_code/week07/7-3/DeerFlow集成/`：DeerFlow 接入 GitHub Channel 与 ACP 的示例角色、配置与接入说明。
- `1-1` 至 `1-8` 的架构解析课件未附配套源码；`7-2` 教学包服务于 2-X 深度调研四课，`7-3` 教学包服务于软件工厂四课，不应与 DeerFlow 架构课件混为同一套实现。
