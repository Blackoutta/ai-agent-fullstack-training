# DeerFlow 接入 GitHub 与 ACP 操作指南

先让 GitHub 上的一条 Issue 评论触发 `product`，让它读到真实工单并整理验收条件。接着用同一账号再发一条不带提及的评论，确认没有新增运行。**只做 GitHub 接入，完成第 1 至 7 步即可。** 第 8 至 10 步用于课程开发、测试和草稿 PR。

## 第 1 步 核对实际部署版本与配置位置

先解压配套 ZIP。文中的**示例包**指解压得到的 `DeerFlow-course/`，**课程包**指含 `course.py` 的 `course-kit/`。以下采用单实例、文件存储和只读 GitHub App。

### 先确认 Gateway 支持作者过滤

在运行 DeerFlow 的源码目录执行下列命令。容器部署先核对镜像对应的提交，再检查容器内实际安装的代码。工作目录的版本可能与服务不同。

```bash
git rev-parse HEAD
grep -nE 'allow_authors_bypass_mention|allow_author_associations' \
  backend/packages/harness/deerflow/config/agents_config.py \
  backend/app/gateway/github/triggers.py
```

两项都应在配置定义和触发逻辑中出现。若缺少，先不要开放 Webhook。旧版可能让授权作者跳过提及，也可能让其他人仅凭提及就触发。可在新目录部署[课程固定版本](https://github.com/bytedance/deer-flow/tree/da72cebebc898691c150e426098b8978cdbaca82)，保留既有工作区。

```bash
git clone https://github.com/bytedance/deer-flow.git deer-flow-class
cd deer-flow-class
git switch --detach da72cebebc898691c150e426098b8978cdbaca82
```

**首次从源码安装**时，在新目录执行 `make config`、`make install`，按 `config.example.yaml` 在 `models` 下启用一个支持工具调用的模型，把模型密钥保存在根目录 `.env`。已有环境保留原配置，先备份，再按字段合并。不要重复声明同名 YAML 或 JSON 键。

### 找准要改的文件

| 位置 | 要填写的内容 |
| --- | --- |
| Gateway 环境或根目录 `.env` | Webhook 密钥、App ID 和安装 ID。模型认证单独配置。 |
| 部署级 `config.yaml` | 模型、智能体管理入口、GitHub 频道，按需增加 ACP。 |
| `extensions_config.json` | GitHub MCP 的启动命令、工具范围和 PEM 路径。 |
| `product/config.yaml` 与 `SOUL.md` | 前者绑定仓库和触发规则，后者保存角色指令。 |

依据[官方 GitHub 指南](https://github.com/bytedance/deer-flow/blob/main/backend/docs/GITHUB_AGENTS.md)和课程包 `docs/LIVE_INTEGRATION.md`。把部署提交、入口、模型和证据位置填入课程包的 `config/environment-record.csv`。仅记录配置名，勿填密钥。

## 第 2 步 准备教学仓库并安装 GitHub App

### 创建测试数据

已有教学仓库可直接建 Issue。新建时，先在 GitHub 创建一个空仓库并启用 Issues 和 Actions。以下命令仅在 **course-kit 根目录**运行。将远端地址改成自己的空教学仓库，确认目标后再推送。目标目录已存在时换新路径。

```bash
python3 course.py prepare --stage C0 --out work/github-repo
cd work/github-repo
git init -b main
git add app tests fixtures .github .gitignore checkpoint.json
git commit -m "chore: add course baseline"
git remote add origin https://github.com/YOUR_ORG/YOUR_REPO.git
git remote -v
git push -u origin main
git rev-parse HEAD
```

记录最后一行的 C0 基线 SHA。C0 还没有优先级筛选，相关验收失败符合预期。C0 至 C4 是课程检查点。新建标题为 **REQ-01 工单优先级筛选** 的 Issue，记下编号，正文可直接用下面这段。

> 在 GET /tickets 增加 priority 筛选。不传参数时保持排序、分页、总数和租户隔离。合法值为 low、medium、high，先筛选再计算总数和分页。其他值，包括 urgent、HIGH 和空字符串，返回 HTTP 400，error.code 为 INVALID_PRIORITY。需求版本为 1。

### 在 GitHub 注册并安装

1. 用仓库所属账号进入 **Settings → Developer settings → GitHub Apps → New GitHub App**。组织仓库从组织的 Settings 进入。取一个唯一名称，Homepage URL 可填教学仓库地址。已有专用 App 可点 Edit。
2. 在 **Webhook** 区勾选 **Active**，填写 `https://<deerflow-host>/api/webhooks/github`，保留 SSL 验证。用密码管理器生成随机密钥，填入 Webhook secret 并安全保存。让运维将这个域名的该 POST 路径转发到 DeerFlow 的 Nginx 入口（默认 2026），保留原始请求体和签名头。GitHub 无法访问本机 localhost。
3. 在 **Repository permissions** 中将 **Contents、Issues、Pull requests** 设为 **Read-only**。在 **Subscribe to events** 勾选 **Issue comment**，保存。仅在需要的账号下安装。
4. 打开 **Install App → Install → Only select repositories**，只选教学仓库并确认。若复用已有 App，核对安装范围和更新后的权限是否已获批准。

首次保存时，Gateway 可能尚未启动，初始 ping 可能失败。第 7 步用新评论验证即可。界面参考 [GitHub App 注册说明](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/registering-a-github-app)和[安装说明](https://docs.github.com/en/apps/using-github-apps/installing-your-own-github-app)。

## 第 3 步 配置 Gateway 的环境和频道

### 分清要填写的值

| 示例或字段 | 在哪里查 | 填到哪里 |
| --- | --- | --- |
| `training/ticket-api` | 教学仓库地址中的 owner/repo | 第 6 步的 `repo`，去掉网址前缀和 .git |
| `course-student` | 实际发评论者的 GitHub 登录名 | `allow_authors`，去掉 @，不用显示名 |
| `course-factory-bot` | App 公开地址 /apps/ 后面的 slug | `default_mention_login` 和 `bot_login` 均去掉 @ 和 [bot] |
| App ID | GitHub App 的 General 页面 | `GITHUB_APP_ID` |
| Installation ID | 本次安装的设置页 URL 末尾数字，或投递正文的 `installation.id` | `GITHUB_APP_INSTALLATION_ID` |
| Webhook secret | 第 2 步保存的同一串随机值 | `GITHUB_WEBHOOK_SECRET` |

在 `make dev` 模式下编辑 **DeerFlow 根目录**的 `.env`。其他部署方式将下列变量注入实际 Gateway 进程。先替换示例值，再启动服务。

```dotenv
GITHUB_WEBHOOK_SECRET=YOUR_RANDOM_WEBHOOK_SECRET
GITHUB_APP_ID=YOUR_NUMERIC_APP_ID
GITHUB_APP_INSTALLATION_ID=YOUR_NUMERIC_INSTALLATION_ID
```

Webhook 密钥负责校验来信。MCP 使用 App ID、安装 ID 和私钥读取仓库。Git 与 `gh` 各用自己的登录方式。请勿把密钥、令牌、PEM 文件放进仓库、课程记录、聊天或录屏。

### 合并部署级配置

在部署 `config.yaml` 顶层合并示例包 `config/01-gateway.yaml`。已有 `channels` 时只加其中的 `github`。如果原文件已有 `agents_api`，修改原有的 `enabled`。

```yaml
agents_api:
  enabled: true
channels:
  github:
    enabled: true
    default_mention_login: course-factory-bot
```

`agents_api` 让网页可以管理自定义智能体，默认关闭。仅在受信任且有身份验证的管理环境开启，外部只需访问 Webhook。`channels.github` 控制频道开关和默认提及名。仓库和作者配置留到第 6 步，写入角色自己的文件。

## 第 4 步 让 DeerFlow 只读访问 GitHub

### 安装 MCP 服务并放置私钥

在 App 的 **General → Private keys** 点击 **Generate a private key**。将下载的 PEM 保存在仓库和智能体可访问的挂载目录之外，仅允许必要的服务账号读取。到 [GitHub MCP Server v2.2.0](https://github.com/github/github-mcp-server/releases/tag/v2.2.0) 下载并核对校验值，按 **Gateway 的操作系统和架构** 解压安装。

本机 macOS Apple 芯片选 Darwin arm64。Docker 内选 Linux arm64 或 x86_64。在容器镜像中安装可执行文件，并将私钥只读挂载到 `/run/secrets/github-app.pem`。本机也可以改用受限目录中的其他绝对路径，下面的 JSON 要一起改。

### 合并只读工具配置

默认编辑根目录 `extensions_config.json`。文件不存在时可从 `extensions_config.example.json` 复制，或用下列完整 JSON 新建。已有内容时，只把 `github-app` 放入现有 `mcpServers`。保留带 `$` 的变量名，由 Gateway 启动时解析。

```json
{
  "mcpServers": {
    "github-app": {
      "enabled": true,
      "type": "stdio",
      "command": "/usr/local/bin/github-mcp-server",
      "args": [
        "stdio",
        "--read-only",
        "--tools=issue_read,pull_request_read,get_file_contents"
      ],
      "env": {
        "GITHUB_APP_ID": "$GITHUB_APP_ID",
        "GITHUB_APP_INSTALLATION_ID": "$GITHUB_APP_INSTALLATION_ID",
        "GITHUB_APP_PRIVATE_KEY_PATH": "/run/secrets/github-app.pem"
      }
    }
  }
}
```

用 Gateway 运行账号确认命令可执行、PEM 可读。部署指定 `DEER_FLOW_CONFIG_PATH` 或 `DEER_FLOW_EXTENSIONS_CONFIG_PATH` 时，编辑它实际指向的文件。Docker 的路径以容器内部为准。

```bash
test -x /usr/local/bin/github-mcp-server && echo "MCP OK"
test -r /run/secrets/github-app.pem && echo "PEM OK"
```

两条命令均应输出 OK。该凭据由部署共享。详见 [MCP 的 App 认证](https://github.com/github/github-mcp-server/blob/v2.2.0/docs/github-app-auth.md)和 [GitHub 私钥管理](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/managing-private-keys-for-github-apps)。

## 第 5 步 创建四个角色并单独试用

### 启动服务并导入角色

源码开发环境从 DeerFlow 根目录执行 `make dev`。若已运行，先停掉原开发进程再启动。Docker 请沿用原来的项目名、Compose 文件、环境变量和挂载，**重新创建 gateway 容器**，使新变量和私钥挂载生效。使用 Compose 时，在原有 `docker compose` 项目与文件参数后接 `up -d --no-deps --force-recreate gateway`。

1. 打开 [DeerFlow 本地入口](http://localhost:2026) 或你的部署地址，用将来接收事件的账号登录。先在普通对话发一句“只回复连接正常”，验证主模型可用。
2. 进入 **工作区 → 智能体 → 导入智能体**，从解压后的示例包 `agents/` 逐个选择下表的 JSON。保留英文标识。同名角色已存在时先核对并复用，避免重复创建。
3. 不使用导入包时，点 **新建智能体**，输入英文标识，点 **继续**。粘贴课程包 `roles/<角色名>-instructions.txt` 的内容，要求写入 `SOUL.md`，点 **保存智能体**。保存后核对角色指令与默认模型。

| 导入文件 | 职责 | 独立对话时先试什么 |
| --- | --- | --- |
| `product.json` | 需求澄清和验收映射 | 读取测试 Issue，列出 AC1 至 AC3。 |
| `architect.json` | 影响分析和代码审查 | 给定需求和代码，指出筛选与分页的先后顺序。 |
| `developer.json` | 在独立副本中编码 | 先复述允许改动的文件、基线和测试命令，暂不执行。 |
| `qa.json` | 独立验证 | 给出一个非法值和一个租户隔离用例，标注未执行。 |

### 选择插件和课程技能

示例角色沿用全局模型，工具组先选 `file:read`，初始不选 MCP、技能或子智能体。按需在 **智能体设置** 修改。课程原始 `roles/product.json` 只供离线练习使用。里面的 `repo.read` 等名称不能直接注册为工具。

若使用教学技能，以管理员身份在 **能力中心 → 技能** 找到 **安装 .skill**，选择示例包的 `course-requirement-analysis.skill` 并启用。它把课程 `skills/requirements/SKILL.md` 的要求写成自然语言，省略离线解释器的 `course-rules`。

打开 **product → 智能体设置 → 插件与技能**。在 MCP 插件下取消“使用全部已启用能力”，只勾选 **github-app**。在技能下按需勾选课程技能，保存后新建对话。其他角色按职责单独选择。

按表中提示分别试用四个角色。测试技能时，另开对话输入“/course-requirement-analysis 请为工单增加优先级筛选，合法值待定”。应列出待确认问题并暂停交接。

## 第 6 步 确认能读仓库再绑定 product

### 先在网页中验证 MCP

打开 `product` 的新对话，把下例中的仓库和 Issue 编号改成实际值。第一次只测读取，避免把认证错误和 Webhook 配置错误混在一起。

> 请调用 issue_read 读取 training/ticket-api 的 Issue #12，再用 get_file_contents 读取 main 上的 app/tickets.py。返回工单标题、一个真实函数名和未明确的条件。只读，不改文件，不发布评论。工具失败时报告失败原因。

展开工具调用记录。应看到两个成功结果，标题与 GitHub 一致，C0 源码中能找到 `list_tickets`。不能只看模型复述。若工具列表为空，核对插件勾选、可执行文件和环境变量。界面会保存安装标识，请勿手填 `mcp_plugins: [github-app]`。

### 找到当前账号的角色文件

默认 `agent_storage.backend` 为 `file`。文件位于 `<运行目录>/users/<所有者ID>/agents/product/config.yaml`，同目录的 `SOUL.md` 保存角色指令。所有者 ID 属于 DeerFlow 账号，和 GitHub 登录名分开。源码开发环境可在根目录执行下列查找命令。

```bash
DF_HOME="${DEER_FLOW_HOME:-$PWD/backend/.deer-flow}"
find "$DF_HOME/users" -path '*/agents/product/config.yaml' -print
```

Docker 官方配置中容器运行目录通常为 `/app/backend/.deer-flow`。若找到多份，只改本次登录账号的文件。若使用 [数据库存储](https://github.com/bytedance/deer-flow/blob/main/backend/docs/CONFIGURATION.md#agent-storage)，由部署管理员在生效的 Agent 存储中维护绑定。旧磁盘副本不会生效，标准导入包也不携带 `github` 字段。

### 合并角色级绑定

保留原有 `name`、模型和工具等字段，将示例包 `config/03-product.yaml` 合入同一层。已有相同仓库的绑定时更新原项。按第 3 步替换 App、仓库和登录名。只给 `product` 添加这一段，然后重启 Gateway。

```yaml
github:
  bot_login: course-factory-bot
  bindings:
    - repo: training/ticket-api
      triggers:
        issue_comment:
          actions: [created]
          require_mention: true
          allow_authors: [course-student]
          allow_authors_bypass_mention: false
          allow_author_associations: []
```

对照课程包的 `config/github-deployment.example.yaml` 和 `config/github-agent.example.yaml` 核对两级配置。网页版导入与编辑仅管理部分字段，仓库绑定请在实际存储中确认。

## 第 7 步 用两条独立评论验证 GitHub 接入

**先看过滤规则。** `allow_author_associations: []` 只允许列出的登录名。`allow_authors_bypass_mention: false` 让名单内作者仍须提及机器人。两项都要保留。提及名依次取事件的 `mention_login`、角色的 `bot_login`、全局的 `default_mention_login` 和角色名，使用第一个非空值。

### 正例应有一次真实运行

用 `course-student` 对应的真实账号，在第 2 步的 Issue 下新发普通评论。每次换一个案例编号，并将机器人名换成真实 slug。不要只编辑原评论。

> @course-factory-bot DF-POS-001 请用 issue_read 读取当前工单，输出 REQ-01 第 1 版的需求、任务和 AC1 至 AC3 验收映射。只在 DeerFlow 返回结果，不向 GitHub 发评论。

1. 在 GitHub App 设置点 **Advanced → Recent deliveries**，按时间和内容找到对应投递。Request 中核对 `issue_comment`、`created`、仓库、`sender.login` 和 `comment.body`。记下 `X-GitHub-Delivery`。
2. 打开 Response，预期 HTTP 200，`dispatch` 中的结果如下。`matched_agents` 表示规则匹配，`fired_agents` 表示已分发。此时仍需确认后台执行结果。

```json
{"matched_agents":["product"],"fired_agents":["product"],"skipped":[]}
```

3. 回到角色所有者的 DeerFlow 账号，找“来自 GitHub”的会话，核对案例编号、`issue_read` 的真实返回和需求产物。开发环境也可在 `logs/gateway.log` 搜索投递 ID、`github_fanout` 和 `runs.create`，找到 `thread_id`。
4. 在已登录的同一站点打开 `/api/threads/<thread_id>/runs`，按时间核对 `run_id` 与状态。等本次运行结束，保存输出。仅凭 HTTP 200 或模型口头确认无法判断验收结果。

### 反例应当没有新运行

用同一个授权账号在同一 Issue 下发第二条新评论。**整条评论不要出现机器人提及。**

> DF-NEG-001 仅记录课堂讨论，本条不应触发需求分析。

预期仍匹配 `product`，但 `dispatch.fired_agents` 为空，`dispatch.skipped` 中对应的 `reason` 为 `mention required for @course-factory-bot`。比较前后的运行列表，确认没有与反例对应的新运行。正反例分别复制一份 `templates/event-record.json`，记录评论链接、投递 ID、筛选结果和实际证据。反例的 `run_id` 保留空值。

GitHub 频道默认不自动回帖。正例看运行和工具结果，反例看跳过原因和运行列表。详见 [GitHub 投递记录](https://docs.github.com/en/webhooks/testing-and-troubleshooting-webhooks/viewing-webhook-deliveries)和 [DeerFlow 的触发规则](https://github.com/bytedance/deer-flow/blob/main/backend/app/gateway/github/triggers.py)。

## 第 8 步 交接需求并启用外部编码智能体

### 由讲师传递已确认的产物

同一仓库、同一 Issue 或 PR、同一智能体会复用线程。不同智能体的聊天记录彼此独立。先把 `product` 的输出核对并保存为 `requirement.json`、`tasks.json` 和 `acceptance-map.json`。未启用写文件工具时，可从回复复制 JSON 保存。

1. 复制 `templates/handoff.json`，填写需求编号、版本、任务、三份产物的引用和未决问题。影响验收的问题未关闭时保留 `blocked`。附件或正文应能让下一个角色独立理解需求。
2. 将交接包、验收条件、代码和基线给 `architect`，取得影响分析和测试计划。再把确认的改动范围交给 `developer`，最终交付给 `qa` 独立复核。人工串联记录为 `manual_orchestrated`。
3. 只需需求分析时可停在这里。需要真实编码时，另行准备隔离的开发环境。讲师可以把同一份 `developer.json` 导入该环境并选好主模型。

### 在开发环境配置 ACP

ACP 让 DeerFlow 调用外部编码智能体。`acp_agents` 是部署级配置。外部进程使用 Gateway 的系统账号，可能继承环境变量，DeerFlow 还会转发可用的 MCP 服务。**建议把编码环境与接收 Webhook 的环境分开**，只挂载教学副本和必要凭据，避免把 App 私钥和其他系统凭据交给外部进程。

在实际 Gateway 主机或容器内，用其运行账号安装并认证。下例沿用课程的 MiniMax Code。可以用 `npm view @minimax-ai/code version` 查询版本，选定并记录后替换 `X.Y.Z`。Docker 中将工具安装进镜像，并让登录状态在容器重建后仍可用。

```bash
npm install --global @minimax-ai/code@X.Y.Z
command -v mcode
mcode login
```

把示例包 `config/04-acp.yaml` 合并到开发环境的部署 `config.yaml` 顶层，重启 Gateway。未填 `model` 时采用外部智能体自己的默认模型。更换启动器时同步修改 `command`、`args`、`env` 和可选模型，分别登记主模型与外部模型的认证及版本。

```yaml
acp_agents:
  mcode:
    command: mcode
    args: ["acp"]
    description: Coding tasks in the course ticket API repository
    timeout_seconds: 1800
    auto_approve_permissions: false
```

这段配置对应课程包 `config/acp.example.yaml`。保存后核对启动日志中的 `ACP config loaded`，确认列表包含 `mcode`。它只说明配置被加载，下一步再验证进程和模型。

## 第 9 步 在独立仓库副本中开发和验收

### 确认外部智能体实际运行的目录

在 `developer` 新建对话，发送下列探测请求。确认记录中确实出现 `invoke_acp_agent`，核对返回的工作路径，后续保持在同一线程操作。

> 请实际调用 invoke_acp_agent，agent 设为 mcode。只让它报告当前工作目录的绝对路径和是否能读取该目录，不修改任何文件，不输出环境变量或密钥。无法确认时说明原因。

路径通常位于运行目录下的 `users/<所有者ID>/threads/<线程目录>/acp-workspace/`。由讲师在 Gateway 内核实目录属于本线程，再准备一份独立副本。下例将 `ACP_DIR` 改为刚核实的路径，替换仓库地址与完整 C0 SHA。私有仓库须单独准备 Git 只读认证。

```bash
ACP_DIR="/absolute/path/to/this-thread/acp-workspace"
BASE_SHA="YOUR_C0_SHA"
git clone https://github.com/YOUR_ORG/YOUR_REPO.git "$ACP_DIR/repo"
git -C "$ACP_DIR/repo" switch --detach "$BASE_SHA"
git -C "$ACP_DIR/repo" rev-parse HEAD
git -C "$ACP_DIR/repo" status --short
```

核对 SHA 一致且工作区干净。将 `integrations/acp-task.txt` 中的名称填为 `mcode`，路径填为上面 **repo 子目录的完整物理路径**，填好基线。把完整任务交给 `developer`，明确要求把它作为 `prompt` 调用 `invoke_acp_agent`。主智能体可从 `/mnt/acp-workspace/repo/` 只读查看结果，外部智能体不能用主智能体的 `/mnt/user-data` 作为工作目录。

调用时限定只改 `app/tickets.py`，必要时新增测试，保留原有用例。要求返回实际 diff、命令、日志和未完成项，禁止外部智能体提交、推送、创建或合并 PR。

### 核对真实修改和测试

`auto_approve_permissions: false` 会拒绝 ACP 协议权限请求，部分工具仍可自行执行。课前先在隔离环境试一次无害写入，核实权限边界。超时预算从进程启动后开始，覆盖初始化、会话、模型选择和任务执行，工作区与 MCP 准备及清理另计。

由讲师或获授权的 QA 在副本中独立执行下列命令。记录差异、未跟踪文件、测试日志及退出码。用 `templates/acp-record.json` 保存真实输入输出、版本、运行 ID、异常类别和未完成项。

```bash
cd "$ACP_DIR/repo"
git status --short
git diff --check
git diff
python3 -m unittest discover -s tests -v
echo "test exit=$?"
```

## 第 10 步 核对验收条件并提交草稿 PR

由 `architect` 独立审查差异，`qa` 核对同一份代码。记录基线和补丁指纹或最终提交 SHA，确保送审版本与验证版本一致。课程原有 12 项测试应保留。新增测试可以增加总数。

| 验收项 | 检查方法 |
| --- | --- |
| AC1 兼容性 | 不传 priority，核对原排序、分页、total 和租户边界。 |
| AC2 合法值 | 分别测 low、medium、high。acme 租户查 high 时，结果依次应为 T-104、T-102，分页前 total 为 2。 |
| AC3 非法值 | urgent、HIGH、空字符串和 other 均应返回 HTTP 400 及 INVALID_PRIORITY。 |

### 讲师确认后再推送教学分支

回到**第 2 步的教学仓库**，从相同 C0 基线新建分支，复制开发副本中已审查的 `app/tickets.py`。如有新增测试，逐个检查并显式暂存。下面每一步成功后再继续。Git 和 GitHub CLI 由讲师在自己的环境中认证。

```bash
git switch -c feat/course-priority
# 此时复制已审查的实现和必要的新测试
python3 -m unittest discover -s tests -v
git diff --check
git add app/tickets.py
git diff --cached
git commit -m "feat: add ticket priority filter"
git push -u origin feat/course-priority
```

用课程包 `templates/PR_BODY.txt` 填写实际结果，另存为 UTF-8 文件。将路径和仓库名换成实际值。先查是否已有 PR，已有则更新原分支和说明，**只有查不到时才执行创建命令**。

```bash
REPO="YOUR_ORG/YOUR_REPO"
BRANCH="feat/course-priority"
gh pr list --repo "$REPO" --head "$BRANCH" --state open
```

```bash
gh pr create --repo "$REPO" --base main --head "$BRANCH" --draft \
  --title "Add ticket priority filter" --body-file /path/to/PR_BODY.txt
gh pr view "$BRANCH" --repo "$REPO" --json url,headRefOid,statusCheckRollup
```

`pull_request` 通常测试合并结果。在 Actions 的 **Record checked-out version** 步骤记录 `tested_sha`，同时将当前 `headRefOid` 记为 `pr_head_sha`。两者可能不同。若确认是合并结果，在 `templates/delivery.json` 中填 `merge_result_verified` 并附 `checkout_log_ref`。

课程工作流的任务名为 `quality`，在仓库规则中核实必需检查名称。只有当前版本全部必需检查完成且成功才算通过。等待、取消、跳过或没有检查均不能算通过。提交更新后重新核对版本与证据。课程无需合并。参见 [gh pr create](https://cli.github.com/manual/gh_pr_create) 和 [GitHub Actions 事件说明](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#pull_request)。

## 常见问题与课后收尾

### 按最先失败的一步排查

| 现象 | 优先检查 |
| --- | --- |
| 智能体菜单不可用或返回 403 | 确认生效配置中的 `agents_api.enabled`、用户权限和重启结果。 |
| 没有投递记录 | 核对 App 安装仓库、Active、Issue comment 和新评论。PR 行内评审评论使用另一种事件。 |
| Webhook 返回 404 或 401 | 404 时查路径和启动时的密钥，正常启动日志有 `GitHub webhooks route mounted`。401 时查两端密钥、签名头和原始请求体。 |
| 返回 200 却没有运行 | 查看 `dispatch`。出现 `channel_disabled` 或 `channel_service_not_available` 时核对频道开关。`ping` 只测试投递。 |
| `matched_agents` 为空 | 核实实际所有者、存储后端、仓库全名和显式声明的事件。检查是否误把绑定放到部署配置里。 |
| 匹配但未触发 | 看 `skipped`。核对发送者登录名、有效提及和动作。`self_event` 表示机器人自身事件，`unauthorized_author` 表示作者未获授权。 |
| 已触发但读不到仓库 | 先回到第 6 步单测。核对插件选择、App ID 与安装 ID、PEM 可读性、仓库范围和只读权限。 |
| 返回 503 或运行很久 | 查 Gateway 的分发和队列日志。恢复后核对是否已经执行，再决定是否手动重投。同一线程运行中，后续消息可能排队或合并处理。 |
| ACP 调用或写入失败 | 核实运行账号、容器内命令、登录、实际模型、物理路径和权限。未执行的测试标为待验证。 |

### 验证 PR 读取与可选回写

在测试 PR 的 **Conversation** 区发普通评论“@course-factory-bot 请调用 pull_request_read 概括本 PR 的变更”。核对实际工具结果。**GitHub 频道不会自动把最终回答发回评论区。**

确需回写时，另行授予 App 的 **Issues → Read and write**，批准安装权限更新，在工具清单增加 `add_issue_comment` 并移除 `--read-only`，重启服务。核对部署中的共享权限，仅在明确授权时要求智能体调用该工具。参见 [GitHub 评论权限](https://docs.github.com/en/rest/issues/comments#create-an-issue-comment)。

### 保存证据并关闭临时接入

保存脱敏记录和回放位置。未完成的真实调用标为待验证，使用回放时标注 `replay`。结束后停用临时 App Webhook，按需将 `channels.github.enabled` 改为 `false`，移除临时凭据和挂载并重启。参考 [Webhook 路由](https://github.com/bytedance/deer-flow/blob/main/backend/app/gateway/routers/github_webhooks.py)、[ACP 配置](https://github.com/bytedance/deer-flow/blob/main/docs/guide/configuration.md)和 [ACP 工具实现](https://github.com/bytedance/deer-flow/blob/main/backend/packages/harness/deerflow/tools/builtins/invoke_acp_agent_tool.py)。
