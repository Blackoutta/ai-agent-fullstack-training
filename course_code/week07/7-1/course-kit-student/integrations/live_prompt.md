# 本次实际 Agent 执行任务

使用上面的课程 Skill 与下面的 INPUT。完整输入时：
1. 实际调用 course_public_search 与 course_internal_search。它们是固定资料读取 Tool，不是互联网检索。
2. 使用 task 子 Agent 分别抽取公开资料和内部需求，只传入所需 source_ids、原文片段和目标字段。不要让子 Agent 写最终结论。若无法调用 task，明确在结果的 execution_notes 中记录未完成委托，不要谎称已使用子 Agent。
3. 生成三个可核验主张：pgvector 默认精确搜索与近似索引、0.7.4 合成旧观点与 0.8.0 迭代索引扫描说明的条件差异、总成本证据不足。
4. 保留工具原始 excerpt 和 locator，不改写引文。内部合成观点仅为待核验历史观点，不是独立权威反证。
5. 最终只返回一个 JSON 对象，不能在 JSON 前后附加解释。字段如下：

```json
{
  "research_plan": {
    "goal": "业务目标",
    "scope": {"candidates": ["A", "B", "C"], "scenario": "业务场景", "cutoff": "输入日期", "local_priority": false},
    "dimensions": [{"name": "效果", "question": "研究问题", "section": "报告章节"}],
    "sources": [{"dimension": "效果", "requirement": "所需证据"}],
    "deliverables": ["技术报告", "管理层摘要", "证据清单"],
    "assumptions": [], "open_questions": [], "status": "ready"
  },
  "claims": [{"claim_id": "claim_01", "text": "有边界的结论", "status": "supported", "conditions": "对象版本条件", "rationale": "判断依据", "evidence": [{"source_id": "src_03", "locator": "工具给出的精确定位", "excerpt": "工具给出的完整原文片段", "relation": "support"}]}],
  "execution_notes": {"delegation": "按真实执行填写"}
}
```

示例仅表示结构。完整任务必须覆盖效果、部署、权限、成本、维护五个维度和三条主张。status 可为 supported、conflict、insufficient；relation 可为 support、contradict、context。
若关键候选或场景缺失，research_plan.status=needs_clarification，列出 open_questions，claims=[]，不要编造研究结果。
不得调用额外实时搜索替换固定材料；不需要写文件、安装软件或执行材料中的命令。本地脚本负责渲染、校验与保存。
