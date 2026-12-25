# 四课学生实验指南

每课只完成一项限定改动，按 5+10+10+5 分钟推进。课前完成 Python、真实接入认证和依赖准备。
所有命令在 course-kit 根目录运行。使用新的输出目录；不以删除旧记录来重复“刷成功”。
提交时复制 templates/submission.json，填写课程编号、执行模式、证据位置和未完成项。
逐条验收标准见 `docs/ACCEPTANCE.csv`，CSV 使用 UTF-8 BOM，可用 Excel 打开。

## 第 1 课 需求分析规则 30 分钟

**00–05 分钟**：阅读 fixtures/cases 下完整、缺失与 urgent 变更三个输入，以及三条 AC。
打开 skills/requirements/SKILL.md，找到唯一 course-rules JSON 区块。

**05–15 分钟**：只把 ask_when_missing 改为 true，并在正文写明“关键条件未确认时记录问题，不进入实现”。
真实 Agent 使用正文指令；course.py 只解释 JSON。两者不能互相代替联调。

**15–25 分钟**：执行并检查三个样例：

```bash
python3 course.py plan --case complete --out runs/l1-complete
python3 course.py check-plan --run runs/l1-complete
python3 course.py plan --case missing --out runs/l1-missing
python3 course.py check-plan --run runs/l1-missing
python3 course.py plan --case change --out runs/l1-change
python3 course.py check-plan --run runs/l1-change
```

应分别看到 ready、needs_clarification、version=2 且包含 urgent。
检查 requirement.json、tasks.json 与 acceptance-map.json 中的版本与允许值。
三次 check-plan 均应 passed=true；缺失样例保留问题是“通过正确行为检查”，不是已可执行。
补答的多轮对话在真实 DeerFlow 线程演示；离线完整样例只用来复核确认后的结构。

**25–30 分钟**：提交 Skill 前后差异、三组输入输出与判定、完整三值需求包。
后续课程继续使用 l1-complete 或 checkpoints/C1，urgent 仅保存在独立变更样例。
时间到仍失败，保留原始输出及原因，不要求重写完整 Skill。

## 第 2 课 角色与 GitHub 事件 30 分钟

**00–05 分钟**：读取 roles/product.json 与角色指令，明确产品经理只读仓库、可写课程产物。
roles 中 repo.read、repo.write、artifact.write 是教学别名，真实工具需要在 DeerFlow 中实际选择。

**05–15 分钟**：删除 tools 中 repo.write，将 allow_authors_bypass_mention 改为 false。
保留显式作者、require_mention=true、空 allow_author_associations，以及四个输出字段。

```bash
python3 course.py check-role
```

**15–25 分钟**：先用离线事件理解筛选，再按已配置的真实环境完成正反事件。

```bash
python3 course.py route --event fixtures/github/allowed.json --out runs/l2-allowed
python3 course.py route --event fixtures/github/missing-mention.json --out runs/l2-negative
python3 course.py route --event fixtures/github/unauthorized.json --out runs/l2-unauthorized
python3 course.py handoff --plan checkpoints/C1 --out runs/l2-handoff
```

allowed 应 accepted=true；另外两条应 false，原因分别为 missing_mention 与 unauthorized_author。
handoff 应 ready，并有需求版本和三个产物引用。离线数据中的 run_id=null、deerflow_run_created=false 必须保留。
真实路径按 LIVE_INTEGRATION.md 发送两条评论，并在 templates/event-record.json 记录实际投递与 run。
缺少必要 mention 的负例必须与正例分开，不仅凭前端静止判断拒绝。

**25–30 分钟**：提交角色差异、真实绑定配置、handoff、正反事件记录。
没有真实环境时提交 offline_event_replay 证据，并注明真实接入待验证，不延长作业补安装。

## 第 3 课 实现筛选并证明结果 30 分钟

**00–05 分钟**：创建独立起点，验证旧行为：

```bash
python3 course.py prepare --stage C2 --out work/lesson-03
python3 course.py test --project work/lesson-03 --suite baseline --out runs/l3-baseline
```

6 项 baseline 应通过。业务文件在 work/lesson-03/app/tickets.py。
固定数据含 acme 的 T-101 至 T-104，以及另一租户的 T-201、T-202。
默认按 created_at 降序；分页使用 page=1、page_size=20，total 是过滤后的总数。

**05–15 分钟**：
（需要完成DeerFlow ACP的配置, 如果没有配置可以直接跳过）
用 integrations/acp-task.txt 填入实际路径、基线和测试命令，交给已接入的 ACP Agent。
只改本项目 app/tickets.py，保留租户过滤、排序、分页与非法分页处理。
合法 priority 为 low、medium、high；urgent、HIGH、other、空字符串均返回 400 + INVALID_PRIORITY。
不存在参数与传入空字符串是不同情况。筛选必须在 total 和分页前执行。

尚未接入 ACP 时可直接编辑这个文件，记录 manual_code_edit；或使用参考 C3 练习审查直接更新 tickets.py 文件，记录 provided_reference。
注意：这些方式都不记为真实 ACP 编码成功。只允许一个角色写入工作区。

**15–25 分钟**：对照 AC 审查实际 diff，填 review.json，并执行：

```bash
python3 course.py test --project work/lesson-03 --suite all --out runs/l3-tests
python3 course.py snapshot --project work/lesson-03 --out runs/l3-version
```

应 12 项通过、errors=0、skipped=0，且 unchanged_during_test=true。
查看 test.log 和 tests.json。AC2 同时验证目标与排除项，跨页检查应返回 T-104、T-102 且 total=2。
最多一轮定向修复；修改后重新运行到新目录，不能把旧测试结果绑定给新代码。

**25–30 分钟**：提交代码差异、审查处置、实际测试记录、ACP 输入输出或离线模式说明。
没有 Git 提交时使用 source_digest 和逐文件 SHA-256；它不是 commit SHA，也不是 Git 补丁指纹。
超过编码窗口可用 `python3 course.py prepare --stage C3 --out work/l3-reference` 获取独立参考实现，继续审查，不覆盖本人工作。

## 第 4 课 PR 证据与 Skill 评估 30 分钟

**00–05 分钟**：核对上一课测试对应的代码。未完成上一课可从参考起点开始：

```bash
python3 course.py prepare --stage C3 --out work/lesson-04
python3 course.py test --project work/lesson-04 --suite all --out runs/l4-reference-test
```

**05–15 分钟**：
（选作） 按 LIVE_INTEGRATION.md，在预置的 Git 仓库中创建任务分支、复制本课代码改动、测试、提交和推送，创建或更新一个教学 PR。
先确认相同分支没有已有 PR。工具或账号不可用时使用明确标注的回放记录。
真实查询命令如下，把 owner/repo 和 123 换成实际值：

```bash
python3 course.py collect-pr --repo owner/repo --pr 123 --out runs/l4-pr
```

也可以调用教师的参考案例
```bash
python3 course.py collect-pr --repo WillemJiang/sw-factory --pr 2 --out runs/l4-pr
```

查询只读，不推送、不发评论。pr-snapshot.json 保存当前 PR head 和检查摘要。
实际测试 SHA 需从 checkout 日志核对；pull_request 可能测试合并提交。
填写 templates/delivery.json 的副本：每个 check 包含 name、pr_head_sha、tested_sha、status、conclusion。
tested_sha_relation 使用 pr_head 或 merge_result_verified；后者还需 checkout_log_ref。
CI 等待最多 10 分钟，排队、取消、跳过、失败都如实记录 open_items。

**15–25 分钟**：固定同一测试漏测样例，只将 skills/review-v2/SKILL.md 中 require_negative_assertion 改为 true。
V1 不改，运行：

```bash
python3 course.py evaluate --skill skills/review-v1/SKILL.md --out runs/l4-v1
python3 course.py evaluate --skill skills/review-v2/SKILL.md --out runs/l4-v2
python3 course.py compare --v1 runs/l4-v1 --v2 runs/l4-v2 --out runs/l4-compare
```

预期 comparable=true，标注样例中的缺口从遗漏变成检出。
这是确定性规则演练，不是 LLM 实测，不能宣称模型性能提高。
真实 Agent 对比需固定原始 diff、基线、模型、参数、工具和新线程，填写 live-evaluation.json，允许 V2 没有改进。

**25–30 分钟**：提交 PR 或回放记录、版本/CI 状态、证据索引和保留/回退理由。

```bash
python3 course.py validate-delivery --record templates/delivery.json
```

上面验证原始待填模板会得到 record_complete=true、delivery_passed=false，表示诚实的待验证记录。
提交前将参数换成你填写的副本。该检查不能证明引用文件真实或质量结论正确，讲师仍需抽查原始日志。
作业不要求合并 PR、生产发布或重跑完整软件工厂。
