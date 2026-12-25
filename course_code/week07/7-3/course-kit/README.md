# DeerFlow 新一代软件工厂教学包

对应四课各 60 分钟的课程与讲师教学操作手册。四次作业各 30 分钟，总计 120 分钟。
贯穿案例是在已有工单 API 增加 priority 筛选，经历需求、交接、实现、审查、测试与 PR 交付。

## 三分钟开始

准备 Python 3.10 或以上版本。解压后进入 `course-kit`，运行：

```bash
python3 course.py doctor
python3 course.py test --suite baseline --out runs/first-baseline
python3 course.py plan --case missing --out runs/first-missing
python3 course.py check-plan --run runs/first-missing
```

Windows 可将 `python3` 换成 `py -3`。所有命令默认从 `course-kit` 运行。
doctor 应显示 ready=true；基线 6 项测试应通过。最后一条会报告“缺失输入必须澄清”，退出码 1，
这是第 1 课需要修复的教学缺口。未经实现时 acceptance 测试失败也是预期结果，不能删掉检查。

输出目录必须是新目录；再次执行时换一个目录名，避免覆盖证据。
命令退出码：0=该命令完成，1=当前检查不满足，2=输入或执行错误。
**退出码 0 不等于集成或交付通过**，还须读取 passed、record_complete、delivery_passed 等实际字段。

## 文件入口

| 文件或目录 | 用途 |
|---|---|
| `docs/STUDENT_LABS.md` | 四次 30 分钟练习的步骤、命令、产物和停止条件 |
| `docs/LIVE_INTEGRATION.md` | 真实 DeerFlow、GitHub Channel、ACP 与 PR/CI 接入 |
| `docs/SCHEMAS.md` | 产物字段、验收记录及执行模式 |
| `app/`、`tests/` | 可运行工单 API；基线 6 项、功能验收 6 项 |
| `skills/`、`roles/` | 学员编辑区及角色指令 |
| `fixtures/`、`templates/` | 固定样例、混合租户数据和填写模板 |
| `checkpoints/C1–C3/` | 下一课可用的上一阶段参考起点，不算学员独立完成 |
| `qa/` | 教学工具自身的回归测试，不属于业务验收 |

学生包包含上节参考起点以便独立学习。讲师包另附完整答案、讲解和彩排。
`app/tickets.py` 始终保留 C0 学生起点。

## 实际执行范围

| 方式 | 做了什么 | 不据此证明什么 |
|---|---|---|
| 本地 API 与测试 | 真正读取固定数据、执行函数与 HTTP、验证筛选和回归 | 企业生产权限或 DeerFlow 集成 |
| 离线教学辅助 | Python 解释课程规则、回放简化事件、检查交接字段 | LLM 推理、多 Agent 自主协作、Webhook 验签、ACP 执行 |
| 真实接入 | 由课程环境运行 DeerFlow、GitHub 与 ACP，记录真实 run 和日志 | 仅有配置文件不表示已联调成功 |

`course.py`、JSON 字段、状态和角色工具别名是课程工程约定，不是 DeerFlow 内置接口。
离线规则解释器只面向固定样例；它不是代码审查 Agent。token_usage 和 run_id 未观测时为 null。
真实安装、账号、App、模型认证和环境预热在课前完成，不计入两小时作业。

## 工单 API

```bash
python3 -m app.server --port 8765
```

在另一个终端：

```bash
curl -H "Authorization: Bearer demo-acme" "http://127.0.0.1:8765/tickets"
curl -H "Authorization: Bearer demo-acme" "http://127.0.0.1:8765/tickets?priority=high"
```

Ctrl+C 停止。服务仅绑定 127.0.0.1；demo-acme、demo-other 是公开教学凭据，不是生产认证。
Windows PowerShell 中上述 HTTP 命令请使用 curl.exe，避免与 Invoke-WebRequest 别名混淆。
C0 会忽略 priority，完成第 3 课后才按契约筛选。字段、空字符串、大小写和分页语义见实验指南。
