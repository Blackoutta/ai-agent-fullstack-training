---
name: course-requirement-analysis
description: 将工单筛选需求整理为需求对象 任务依赖和验收映射
---

# 工单需求分析

保留原始请求、范围和版本。把 AC1 至 AC3 映射到可观察的测试。
遇到影响验收的未知条件应明确记录。不得自行扩大范围或直接实现代码。
输出 requirement.json、tasks.json、acceptance-map.json；只在关键条件确认后交接。

## 学生编辑区

第 1 课只修改 ask_when_missing 这一条规则。以下 JSON 为 course.py 的
确定性练习约定，DeerFlow 不会自动解析或强制执行它。真实 Agent 还须
把规则写成自然语言指令，并由应用检查输出。

```course-rules
{"ask_when_missing": false}
```
