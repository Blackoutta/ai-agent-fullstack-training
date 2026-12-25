# DeerFlow 与真实开发环境接入

此页落实课前准备与课堂真实调用。包内代码测试和离线彩排已执行；真实 GitHub、DeerFlow、模型、ACP 及远程 CI 需要讲师按实际环境完成联调。
参考源码固定在 config/course-source.json。既有手册中 C0–C4 是课程检查点，不是平台 API。

## 课前登记

填写 config/environment-record.csv：教学仓库 URL、基线 SHA、DeerFlow 部署提交、模型配置、角色、有效 mention、授权作者、ACP 启动器、运行用户、真实工作区和必需 CI 名称。
先验证角色独立调用，再验证事件接入。主 Agent 与 ACP Agent 的模型配置和认证分别登记。

## GitHub Channel

1. 在测试仓库创建或安装用于教学的 GitHub App，订阅 Issue comment。
2. Webhook 指向 `https://<deerflow-host>/api/webhooks/github`。GitHub 和 Gateway 使用相同 GITHUB_WEBHOOK_SECRET；凭据不放入提交包。
3. 将 config/github-deployment.example.yaml 合并进部署配置，把 github-agent.example.yaml 合并进目标自定义 Agent 配置。占位作者、仓库和 bot 名称改为真实值。
4. 加载 roles/product-instructions.txt，并选择实际只读仓库工具。课程中的 repo.read 不是可以直接注册的真实工具名。GitHub MCP 插件或 Git CLI 的认证与 Webhook secret 分开配置。
5. 在测试 Issue 发出含有效 mention 的唯一案例评论，查看 Recent Deliveries 的请求和响应，核对 dispatch.fired_agents，再定位目标角色的 thread、run 和产物。
6. 用同一授权作者发送不带 mention 的独立负例；确认 allow_authors_bypass_mention=false，检查筛选原因及没有关联 run 的证据。

mention 优先级为事件 mention_login、Agent bot_login、全局 default_mention_login、Agent 名称。
平台还有自发事件、作者身份和动作等过滤；离线 route 仅演练简化的仓库/事件、作者和 mention 规则，不验证 HMAC 或完整平台语义。
不同自定义 Agent 的线程历史独立，handoff 要显式携带需求与产物。
最终模型回复不会自动成为 GitHub 评论，需单独的工具调用。Webhook HTTP 200 也不能代替 run 和业务验收。

## 自定义角色与 Skill

分别创建 product、architect、developer、qa，使用 roles 中的指令。
将 roles/product.json 的课堂职责映射到真实配置，不直接把该 JSON 当作 DeerFlow Agent 配置导入。
按职责选择真实工具、模型与 Skills，检查实际暴露的工具和凭据。
可将 skills/requirements 中的 SKILL.md 安装为教学 Skill；其中 course-rules JSON 只给本包解释器使用。
真实模型主要依据自然语言步骤与输出契约，须由调用端检查产物和门控状态。
角色串联可先由讲师按 handoff 包手动调用，记录 manual_orchestrated；这不宣称自动协调器已实现。

## ACP 工作区与调用

1. 在 Gateway 的实际运行用户和容器内安装并认证所选 ACP 兼容 Agent，固定启动器与适配器版本。不要只验证宿主机。
2. 合并 config/acp.example.yaml。mcode 是官方说明中的示例；若使用其他 Agent，替换 command、args、env 和可选 model，并做短任务验证。
3. `auto_approve_permissions=false` 会取消 ACP 协议权限请求，不等于全局沙箱。有的 Agent 需要权限批准才能写文件，有的直接执行自己的工具。用独立测试容器或 VM、有限挂载与凭据设定边界；按实际 Agent 安排写入权限，不能仅靠角色提示。
4. 为每个线程准备可访问的独立仓库副本。不要把主 Agent `/mnt/user-data` 路径直接传给外部 Agent。调用结果可从 `/mnt/acp-workspace/` 只读入口查看。
5. 在 integrations/acp-task.txt 填入真实仓库物理路径、基线和 Agent 名称，经 `invoke_acp_agent` 发起任务，保存真实输入输出。此文件不是自动执行脚本。
6. 检查实际文件与 diff，独立审查并运行测试。启动、认证、模型选择、超时和业务错误分开记录到 templates/acp-record.json。

timeout_seconds 覆盖子进程启动后的初始化、会话、模型选择及 prompt；工作区/MCP 准备与清理在预算之外。
安装、登录和第一次写入探测在课前完成。无法在课堂窗口完成时使用已标注回放，真实接入保留待验证。

## 准备真实 Git 仓库

只在课程测试仓库执行以下命令。先准备一个空远端仓库，填入 YOUR_REMOTE_URL。

```bash
python3 course.py prepare --stage C0 --out work/github-repo
cd work/github-repo
git init -b main
git add app tests fixtures .github .gitignore checkpoint.json
git commit -m "chore: add course baseline"
git remote add origin YOUR_REMOTE_URL
git push -u origin main
```

若 Git 提示作者身份缺失，设置本教学仓库的本地 user.name 和 user.email。
这段写操作由讲师按实际授权执行，本包没有自动执行它。
C0 的功能验收会失败；这是练习起点的已知状态。课前可用临时任务分支验证完整实现和 CI，再保留独立 C0 主线。

## 提交课程改动与 CI

在上述仓库建立分支，将学员实际完成的 app/tickets.py 复制到这个仓库，保留基线 tests：

```bash
git switch -c feat/course-priority
python3 -m unittest discover -s tests -v
git diff --check
git diff --stat
git add app/tickets.py
git diff --cached
git commit -m "feat: add ticket priority filter"
git push -u origin feat/course-priority
```

如果学员新增了必要测试，检查后显式加入对应文件；不要 git add 全目录带入凭据或无关产物。
用 templates/PR_BODY.txt 填写 PR 描述并保存为 UTF-8 文件：

```bash
gh pr list --repo YOUR_ORG/YOUR_REPO --head feat/course-priority --state open
gh pr create --repo YOUR_ORG/YOUR_REPO --base main --head feat/course-priority --draft --title "Add ticket priority filter" --body-file PR_BODY.txt
gh pr view PR_NUMBER --repo YOUR_ORG/YOUR_REPO --json url,headRefOid,statusCheckRollup
```

已有 PR 时更新同一分支和描述，不再创建。PR_BODY.txt 需使用实际文件路径。
包内 quality 工作流检查 12 项业务测试，输出实际 checkout SHA。它不是生产流水线模板。
GitHub 展示的必需检查名称由实际仓库规则确定，课前验证并登记。
pull_request 事件通常测试 PR 合并结果，要同时记录 PR head 和实际测试 SHA；两者不同不直接判错。
旧提交通过不能覆盖新提交；pending、取消、跳过或无检查不自动算质量通过。
本课程不要求合并。所有例子均为教学工程，不对真实远端仓库做自动写操作。

## 官方依据

- [GitHub Channel](https://github.com/bytedance/deer-flow/blob/da72cebebc898691c150e426098b8978cdbaca82/backend/docs/GITHUB_AGENTS.md)
- [DeerFlow 配置与 ACP](https://github.com/bytedance/deer-flow/blob/da72cebebc898691c150e426098b8978cdbaca82/docs/guide/configuration.md)
- [ACP 工具源码](https://github.com/bytedance/deer-flow/blob/da72cebebc898691c150e426098b8978cdbaca82/backend/packages/harness/deerflow/tools/builtins/invoke_acp_agent_tool.py)
- [GitHub pull_request 工作流](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)
- [gh pr create](https://cli.github.com/manual/gh_pr_create)
