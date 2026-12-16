# DeerFlow 企业级深度研究平台教学包

## 从这里开始

1. 解压 ZIP，进入其中的 `course-kit-student` 目录。
2. 准备 Python **3.10 或更新版本**。离线练习只用标准库，不需要 pip 安装、网络、Docker 或 API 密钥。
3. 在该目录执行：

```bash
python3 course.py doctor
python3 -m unittest discover -s tests -v
python3 course.py plan --case complete --out runs/first-plan
python3 course.py check --run runs/first-plan --stage plan
```

Windows 可将 `python3` 换成 `py -3`。第一条应显示 `ready: true`。学生模板尚未补齐时，最后一条会指出缺少维度等问题并返回退出码 1，**这是练习起点**。不要为消除报错而删除检查。

所有命令从 `course-kit-student` 根目录运行。已有输出目录拒绝覆盖；第二次运行改为 `runs/first-plan-02`。不需要删除历史记录。命令退出码：0=命令执行完成（仍需看质量检查）；1=验收不通过或不可比较；2=输入/执行错误或评分器故障。

## 两种执行方式

| 方式 | 实际做什么 | 验证范围 |
|---|---|---|
| 默认离线练习 | 解释 Skill 中课程专用 JSON 规则；读取真实公开快照和合成业务文档；Python 工作线程按已标注片段抽取；学生填写证据矩阵；生成报告 | 字段、来源关联、失败处理、报告一致性、课程策略与评估流程 |
| 可选 DeerFlow 真机 | `DeerFlowClient` 调用真实模型，两个 LangChain Tool 读取固定资料；提示主 Agent 委托子 Agent；保存流事件与实际 Tool 返回 | 需讲师配置模型和运行环境，核查实际调用后才可确认 Agent / 子 Agent 行为 |

离线模式**没有 LLM 调用，也不把 Python 线程叫作子 Agent**。它是用于两小时作业的确定性教学工程。真机接入见 [DEERFLOW_INTEGRATION.md](docs/DEERFLOW_INTEGRATION.md)，配置和联调在课前完成，不占作业时间。

课程参考 DeerFlow 源码固定为 `60f4349115b3e49423da544c23ffdccaf56d8bb2`。本包的 `course.py`、schema、`course-policy`、预算注入器均为课程代码，不是 DeerFlow 内置命令或默认参数。

## 四课入口总表

| 课次 | 学生修改位置 | 运行入口 | 主要验收 |
|---|---|---|---|
| 1 任务与 Skill | `skill/SKILL.md` 的 JSON 编辑区 | `plan`，完整/缺项/约束变化三个样例 | 五维度、澄清、约束进入提纲 |
| 2 Tool 与抽取 | `adapters/mapping.py` 两个映射和状态分类 | `collect` → `extract` | 两类来源、ID/时间/定位、empty/error 区分 |
| 3 证据与报告 | `claims/workbook.json` 三条主张 | `report` → `check` | 条件、真实原文、双方材料、证据不足、双报告一致 |
| 4 运行与评估 | `skill/SKILL.md` 一项条件门控规则 | `run` → `evaluate` → `compare` | 停止原因、可比条件、未知用量、保留/回退依据 |

逐章操作、预期输出和提交命令见 [LAB_GUIDE.md](docs/LAB_GUIDE.md)。字段约定见 [SCHEMAS.md](docs/SCHEMAS.md)。

## 资料与案例边界

- A=Chroma 0.5.20，B=Qdrant 1.12.1，C=pgvector 0.8.0；另有 pgvector 0.7.4 历史对照。
- 四份公开 README 按不可变提交保存，含原始 URL、获取时间、文件 SHA-256 和许可证。它们是固定历史资料，**不代表最新能力或完整 RAG 平台**。
- 两份内部文档为明确标记的**教学合成材料**。尚未提供真实企业文档，因此没有假称它们是脱敏真实资料。合成需求可以定义练习约束，不能证明产品事实。
- 旧观点与新版官方文档的差异用于练习“版本与条件核验”；不能把合成观点当成独立权威反证。
- 样例没有统一性能实测或成本报价。正确结果可以是“证据不足”，无需给三个方案编造排名。

清单见 `fixtures/manifest.json`，原文位置见 `fixtures/passages.json`。原文摘录保留英文，教学解释为中文。

报告包含五维度 A/B/C 比较矩阵。该矩阵由课程预置资料整理，明确保留未知项和证据限制；不是模型评分或真实性能测评。三条主张由学生填写，真机模式则由模型生成后检查。

## 文件组织

```text
course.py                    统一命令入口
coursekit/                   计划、读取、抽取、报告、检查、评估实现
skill/                       学生 Skill 与报告结构参考
adapters/mapping.py          第二课唯一代码编辑区
claims/workbook.json         第三课证据填写区
fixtures/                    六份资料、原始定位、完整/缺项/变化/保留样例
config/runtime.json          课程受控测试参数
integrations/                可选真实 DeerFlow Tool 与客户端入口
tests/                       不需要答案和模型的包级检查
docs/                        操作、schema、讲师入口、评估说明
runs/                        自己的运行产物，开始时不存在
```

## 验收与迭代

程序检查只判断结构、精确引文、关联和一致性。仍须人工核验三条主张的语义、限制和业务取舍。不能用结构分数或正常退出替代研究质量。
第四课的同任务 v1/v2 参考结果可能同分：v2 增加条件门控，但基线已经满足条件。这应如实说明。对缺条件受控样例的拒绝可证明门控生效，不能宣称总体模型质量提高。
