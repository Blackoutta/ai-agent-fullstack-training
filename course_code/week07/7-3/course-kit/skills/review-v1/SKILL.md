---
name: course-code-review-v1
description: 对固定工单筛选变更进行代码审查
---

# 固定案例审查

依据需求、实际 diff 和测试证据审查。意见必须有位置、原因和验收编号。
第 4 课保留 V1，只把 V2 的 require_negative_assertion 改为 true。
JSON 是课程解释器规则，不是 DeerFlow 内置配置；离线解释器只处理附带标注样例。

```course-rules
{"require_negative_assertion": false}
```
