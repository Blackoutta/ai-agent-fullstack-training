# 课程字段契约

这些是课程应用 schema，不是 DeerFlow API。JSON 文件均为 UTF-8。schema 的约束由 `coursekit/core.py` 的检查函数执行；真实模型返回也需通过相同的引文核查。

| 文件 | 关键字段 | 核查方式 |
|---|---|---|
| research_plan.json | goal、scope、dimensions、sources、deliverables、assumptions、open_questions、status | 五维度；关键缺项澄清；本地部署约束进入问题与章节 |
| sources.json | mode、status、sources、tool_calls | 统一 source_id；真实来源元数据；empty/error 区别 |
| extraction.json | tasks、findings、uncovered_dimensions、failures、engine | 任务受限；结果可关联；未覆盖和失败保留 |
| claims.json | 三个 claim_id/text/status/conditions/rationale/evidence | 状态和理由完整；原文精确匹配；人工判断语义 |
| research_result.json | run_id、goal、claims、sources、disclosure | 两种报告唯一事实输入 |
| run.json | run_id、status、case/input/fixture/skill/config/engine hashes、mode、usage、stop_reason | 固定条件、模式和执行状态可查 |
| trace.jsonl | run_id、at、event 与阶段信息 | 只表示实际记录的课程事件；不是完整企业审计 |
| upstream_trace.jsonl | 上游运行事件原样复制 | 跨课复制产物时保留实际获取运行；不重写旧 ID |
| evaluation.json | hard_checks_passed、structural_score、human_review 或 grader_error | 结构与人工语义复核分开 |

## Source

source_id 是 src_01…src_06 稳定标识。kind=public/internal；mode=snapshot；synthetic 为布尔值。title、origin_url、version、retrieved_at 与资料清单一致。published_at 不明时 null；revision_committed_at 只表示上游提交时间，不能替代文档发表日期。

content 是原文片段；passages 每项保存 excerpt、locator、finding 和 dimensions。finding 为教学整理，excerpt 为实际快照行。locator 形如 `src_03:L203-L214`，一基行号、含首尾。完整快照随运行复制到 snapshots/src_03.md。

工具调用返回 ok、empty、error；组合返回可为 partial。empty 表示成功读取但无匹配，error 表示访问未完成。课程故障注入带 controlled=true；不能作为外部系统实际故障证据。

## Claim

```json
{
  "claim_id": "claim_01",
  "text": "带版本与范围的判断",
  "status": "supported",
  "conditions": "对象、版本、实验或业务条件",
  "rationale": "原文如何支持；哪些问题仍不确定",
  "evidence": [{"source_id": "src_03", "locator": "src_03:L203-L214", "excerpt": "对应整段原文", "relation": "support"}]
}
```

状态：supported、conflict、insufficient。证据关系：support、contradict、context。conflict 要保留至少两个来源/观点并解释条件差异；本包第二条是已解释的历史观点冲突，不宣称官方资料互相矛盾。

## 用量与停止

离线模式 usage 中 token 值为 null，measurement=not_applicable_no_llm_calls，provider_calls=0。真机适配器保留原始流事件，默认用量未知；不能在不清楚主/子 Agent 汇总范围时累加为完整账单。

controlled_constraint 的 observed/limit 是测试输入，不填进 usage。after_plan_before_tools 只是课程模拟停止点，不代表 DeerFlow 任意场景都能在此中断。响应后预算判断不能撤回已经发生的消耗。

## 版本对比

compare 同时检查任务、结构化输入、资料、模型、执行模式、运行参数、映射、证据矩阵和引擎代码。只有 Skill 允许作为主要变更因素。缺失/失败评分不作为 0 分；任何比较都保留人工判断和案例级限制。
