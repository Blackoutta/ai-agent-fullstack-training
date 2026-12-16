# 四章练习操作说明

所有命令在 `course-kit` 根目录执行，先完成 README 预检。总计 120 分钟，不含安装与可选真机联调。下列命名可直接使用；重做时为目录添加新后缀。

## 第一章 研究 Skill 与计划 30 分钟

**00–05 分钟**：打开 `fixtures/inputs/complete.json`、`missing.json`、`changed.json` 和 `skill/SKILL.md`。离线计划读取结构化 case 字段；只改 question 文字不会自动重新理解字段。真机模式才由模型理解问题。

**05–15 分钟**：补 `course-policy`：

1. `critical_fields` 包含 candidates、scenario、cutoff；任何缺项一次性汇总到 open_questions。
2. `dimensions` 为效果、部署、权限、成本、维护各写 name/question/section。question 要可核验，不能直接填预设结论。
3. `propagate_constraints` 设为 true，部署优先条件同时影响问题和报告章节。
4. `require_conditions` 保留 false，第四课再单独修改。JSON 不接受注释或尾逗号。

**15–25 分钟**：

```bash
python3 course.py plan --case complete --out runs/l01-complete
python3 course.py plan --case missing --out runs/l01-missing
python3 course.py plan --case changed --out runs/l01-changed
python3 course.py check --run runs/l01-complete --stage plan
python3 course.py check --run runs/l01-missing --stage plan
python3 course.py check --run runs/l01-changed --stage plan
```

打开 research_plan.json、clarification.json 和 report_outline.md。完整输入应 ready；缺项应 needs_clarification；changed 的部署问题和章节应体现本地优先。此时没有资料搜集，也不应产生产品排名。

**25–30 分钟**：

```bash
python3 course.py submit --lesson 1 --runs runs/l01-complete runs/l01-missing runs/l01-changed --out submissions/lesson-01
```

提交目录保存当前 Skill、三次输入输出和运行记录。验收保持原手册三项要求：计划完整；关键缺项明确；约束与提纲同步且无虚构结论。

## 第二章 资料映射与受限抽取 30 分钟

**00–05 分钟**：打开 `fixtures/manifest.json` 和 `coursekit/core.py` 中 `raw_records`，比较公开返回和内部返回。两份内部材料 synthetic=true。来源时间不是模型推测的“今天”。

**05–15 分钟**：只修改 `adapters/mapping.py`。

| 目标字段 | 公开返回 | 内部返回 |
|---|---|---|
| source_id | id | document_id |
| retrieved_at | fetched | read_at |
| locator | passages[0].locator | passages[0].locator |

保留其余已接通字段。状态分类：有 error 为 error；无 error 且 items 为空为 empty；其余为 ok。未知 published_at 保持 null。

**15–25 分钟**：

```bash
python3 course.py collect --plan-run runs/l01-complete --out runs/l02-normal
python3 course.py extract --run runs/l02-normal
python3 course.py check --run runs/l02-normal --stage sources
python3 course.py collect --plan-run runs/l01-complete --scenario empty --out runs/l02-empty
python3 course.py extract --run runs/l02-empty
python3 course.py check --run runs/l02-empty --stage sources
python3 course.py collect --plan-run runs/l01-complete --scenario error --out runs/l02-error
python3 course.py check --run runs/l02-error --stage sources
```

正常样例应有六个 source_id 和两类来源。打开 extraction.json，从 finding 经 source_id / locator 返回 `snapshots/` 原文，再查 sources.json 中的 tool_call_id、acquisition_run_id 和 trace.jsonl。空结果没有资料，失败保留 controlled_read_failure。

离线抽取是两个受限 Python 工作线程读取标注片段；其任务输入输出可用于解释子 Agent 契约，但不代表实际 LLM 委托。可选真机模式另有实际 task 事件需要核查。

**25–30 分钟**：

```bash
python3 course.py submit --lesson 2 --runs runs/l02-normal runs/l02-empty runs/l02-error --out submissions/lesson-02
```

原验收：两类 Tool 均返回真实样本（内部材料如实标为合成）；来源、时间、定位和抽取关联保留；empty/error 不产生虚构成功内容。

## 第三章 证据与报告 30 分钟

**00–05 分钟**：打开 `claims/workbook.json` 中三条待核验主张和 `fixtures/passages.json`。按 locator 的一基行号阅读完整快照对应行。

**05–15 分钟**：为每条补 conditions、rationale、status 和 evidence。

- `claim_01`：核对 src_03 的索引片段，保留版本与默认/近似配置区别。
- `claim_02`：并列 src_06 合成旧观点和 src_03 迭代扫描片段，保留双方条件。解释这是版本/范围差异；不要把合成观点当权威证据。
- `claim_03`：查 src_05 的成本缺口，应说明哪些输入不足，而不是编造价格。
- 每条 evidence 包含 source_id、locator、excerpt、relation。excerpt 必须逐字等于 locator 所指整段原文，可从 passages.json 复制，不手工翻译引文。
- status=supported/conflict/insufficient；relation=support/contradict/context。结构检查不能判断这些标签的语义是否正确，仍要人工核验。

**15–25 分钟**：

```bash
python3 course.py report --source-run runs/l02-normal --claims claims/workbook.json --out runs/l03-report
python3 course.py check --run runs/l03-report
```

用浏览器直接打开 `runs/l03-report/report.html`，无需启动服务。也打开 report.md。点击报告内引用到来源区，再打开本地完整快照；核对来源版本和获取运行。research_result.json 是两份报告的共同事实来源。

修正主张时编辑 claims/workbook.json，再用新目录 `runs/l03-report-02` 重跑 report。不要只改 HTML 文本；检查器会发现不一致。

**25–30 分钟**：

```bash
python3 course.py submit --lesson 3 --runs runs/l03-report --out submissions/lesson-03
```

原验收：三条主张有来源和原文位置；不足如实表达；冲突双方和条件保留；Markdown/HTML 可读且摘要不新增事实。

## 第四章 运行约束与一次修改 30 分钟

**00–05 分钟**：确认前三课答案已保存、require_conditions=false；固定输入、资料、模型模式与映射文件。阅读 config/runtime.json：参数只用于课程受控测试。

**05–13 分钟**：

```bash
python3 course.py run --out runs/l04-v1
python3 course.py check --run runs/l04-v1
python3 course.py run --scenario budget --out runs/l04-budget
```

查看 l04-budget/stop.json：after_plan_before_tools、controlled=true、未完成阶段明确；不应有 sources.json 或最终报告。注入量不是真实 Token。离线没有供应商调用，usage 数值为 null、provider_calls=0；真机未知用量也保持 null。

**13–22 分钟**：仅把 Skill 中 `require_conditions` 改为 true，保留其他条件。

```bash
python3 course.py run --out runs/l04-v2
python3 course.py check --run runs/l04-v2
```

这项规则给报告生成增加“缺少 conditions 即拒绝”的程序门控。若 v1 已有完整条件，v1/v2 同分是合理结果，不需要制造改善。

**22–27 分钟**：

```bash
python3 course.py evaluate --run runs/l04-v1
python3 course.py evaluate --run runs/l04-v2
python3 course.py compare --before runs/l04-v1 --after runs/l04-v2 --out runs/l04-comparison.json
```

阅读 comparable、固定条件、结构分数、用量和耗时。补填 comparison.json 的 decision 与 rationale，引用具体产物，写清“离线单案例，不代表 LLM 总体性能”。评分器只自动检查结构，human_review 仍为 pending；讲师人工复核后在批改记录写结论，不把 pending 自动当通过。

**27–30 分钟**：

```bash
python3 course.py submit --lesson 4 --runs runs/l04-v1 runs/l04-budget runs/l04-v2 --out submissions/lesson-04
```

把 `runs/l04-comparison.json` 复制到 submissions/lesson-04。原四项验收：报告可追溯；受控停止原因明确；相同条件比较质量/耗时/用量；保留或回退有证据且不泛化单案例结论。

## 可选负向验证

不计入两小时必做作业，供讲师演示：

```bash
python3 course.py run --scenario timeout --out runs/timeout-demo
python3 course.py collect --plan-run runs/l01-complete --scenario partial --out runs/partial-demo
python3 course.py extract --run runs/partial-demo
python3 course.py evaluate --run runs/l04-v2 --simulate-grader-error
```

最后一条会用 grader_error 覆盖该运行的 evaluation.json，故演示应使用专门复制或新跑的样例，不要影响要提交的基线。错误是“评分器未完成”，不是研究质量为 0。恢复可重新运行 evaluate。
