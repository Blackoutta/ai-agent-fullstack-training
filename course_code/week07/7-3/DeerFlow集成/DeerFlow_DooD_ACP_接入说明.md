# DeerFlow 的 DooD 原理与新 Agent 接入指南

适用于本机 Docker Desktop、DeerFlow Gateway、AIO 本地 Docker 模式和课程用 MiniMax Code 0.8.8。文中的 Codex 配置是示例，沿用现有的 MiniMax 部署即可阅读和检查。

## 1. 先判断要加什么

| 目标 | 改动位置 | 验收方式 |
| --- | --- | --- |
| 增加一位类似 `architect`、`qa` 的角色 | DeerFlow 的 Agent 配置、职责说明和允许使用的工具 | 角色可选择，能按职责完成任务 |
| 让 DeerFlow 的 Bash 工具能执行一个新 CLI | 派生 AIO 镜像，在现有 `sandbox` 下设置 `image` | 在新 AIO 容器中查版本，执行一次无副作用的命令 |
| 让 `developer` 调用另一个独立编程 Agent | 准备 ACP 镜像、认证、Gateway 启动器和 `acp_agents` 条目 | 检查 `invoke_acp_agent` 调用记录，实测命令、写文件和跨调用读取 |

课程中要在 MiniMax Code 之外再接一种编程 Agent，建议选第三行。这样每种工具都可以独立升级、登录、限制权限和回滚。

## 2. Gateway 如何使用 Docker

DooD 是 Docker-out-of-Docker。Gateway 容器里有 Docker 客户端，它通过 Unix 套接字请求 Docker Desktop 的引擎创建容器。Docker Desktop 在 Linux 虚拟机里运行引擎，负责把 Mac 上的共享目录映射给容器。详见 [Docker 的 bind mount 说明](https://docs.docker.com/engine/storage/bind-mounts/)。

```text
Mac 上的 Docker Desktop
└── Docker Engine
    ├── Gateway 容器
    │   ├── AioSandboxProvider ─┐
    │   └── MiniMax 启动器 ─────┴── Docker CLI → /var/run/docker.sock → 同一引擎
    ├── AIO 容器       运行 DeerFlow 的 Bash 等工具，按沙箱策略复用和回收
    └── mcode 容器     运行 mcode acp，每次调用创建，结束后删除
```

1. [本机配置](../config.yaml) 选用 `AioSandboxProvider`，没有设置 `provisioner_url`。启动脚本识别为 `aio`，加载 [DooD Compose 文件](../docker/docker-compose.dood.yaml)，将 `/var/run/docker.sock` 挂给 Gateway。[Gateway 镜像](../backend/Dockerfile) 已包含 Docker CLI。
2. 当主 Agent 调用 Bash 时，[AIO 本地后端](../backend/packages/harness/deerflow/community/aio_sandbox/local_backend.py) 负责启动或复用 AIO 沙箱。它有自己的镜像和服务接口。
3. 当主 Agent 调用 `invoke_acp_agent(agent="mcode", ...)` 时，[ACP 工具](../backend/packages/harness/deerflow/tools/builtins/invoke_acp_agent_tool.py) 先确定线程工作目录，再在 Gateway 里启动 `acp_agents.mcode.command`。这里配置的是[本机专用启动器](../backend/.deer-flow/bin/deerflow-course-mcode)。由启动器执行 `docker run --rm -i … <镜像 ID> acp`，镜像的入口程序为 `mcode`。
4. ACP 客户端通过启动器和 Docker CLI 的标准输入输出与容器内进程交流，依次执行 `initialize`、`session/new`、`session/prompt`。保留 `-i`，避免分配 `-t`，把调试日志写到标准错误。标准输出用于 [ACP 的 JSON-RPC 消息](https://agentclientprotocol.com/protocol/v1/transports)。这条链路不需要新增公网端口或 Webhook。
5. 进程退出后，Docker 删除临时容器。仓库留在线程目录，登录文件留在独立卷。下次调用会创建新进程和新 ACP 会话，可以读取同一线程前一次保存的文件。

**关键区别**　DeerFlow 的 ACP 工具负责启动命令。此处的 Docker 隔离来自本机启动器。把 CLI 装进 AIO 后直接将其名字填到 `acp_agents.command`，Gateway 仍会在自己的进程环境里找这个命令。

## 3. 同一份仓库为何能被多个容器看到

假设线程目录后缀为 `users/<用户>/threads/<线程>/acp-workspace`，其中有一个独立副本 `repo/`。

| 位置 | 当前路径 | 用途 |
| --- | --- | --- |
| Mac | `<DeerFlow 仓库>/backend/.deer-flow/users/<用户>/threads/<线程>/acp-workspace/repo` | 持久保存代码，提供 Docker 挂载源 |
| Gateway | `/app/backend/.deer-flow/users/<用户>/threads/<线程>/acp-workspace/repo` | 计算工作目录，启动进程 |
| MiniMax 容器 | 与 Gateway 中的仓库绝对路径相同 | 当前线程的 `acp-workspace` 可读写，其他线程目录未挂入 |
| 同线程 AIO | `/mnt/acp-workspace/repo` | 只读查看或复制结果。常规可写工作目录为 `/mnt/user-data/workspace` |

[Compose 主文件](../docker/docker-compose.yaml) 给 Gateway 配置了两个根路径。`DEER_FLOW_HOME` 是容器内根路径，`DEER_FLOW_HOST_BASE_DIR` 是 Mac 上的根路径。Docker 引擎从宿主侧解析挂载源，因此启动器执行如下换算。

```text
相对目录 = 解析后的 Gateway 当前目录相对于 DEER_FLOW_HOME 的路径
挂载源   = 已校验的 DEER_FLOW_HOST_BASE_DIR / 相对目录
挂载目标 = Gateway 当前目录的绝对路径
容器工作目录 = 挂载目标
```

启动器还校验课程账号、目录层级和固定的本机根路径。迁移仓库、切换账号或更换机器时需要复核这些值。[AIO 的线程挂载逻辑](../backend/packages/harness/deerflow/community/aio_sandbox/aio_sandbox_provider.py) 将同一份 ACP 目录以只读方式提供给 AIO。需要写缓存或构建产物的测试可以先把代码复制到 AIO 可写目录。两个编程 Agent 在同一线程中可能写到相同文件，并行开发时应给它们不同副本或线程。

## 4. 接入第二个独立编程 Agent

以 [Codex ACP 适配器](https://github.com/agentclientprotocol/codex-acp) 为例。以下是拟议的目录和配置，尚未安装该适配器。

1. **确认入口。** 确认工具原生支持 ACP 或选定兼容的适配器。此例可将固定版本的 `@agentclientprotocol/codex-acp` 装进镜像，入口设为 `codex-acp`。普通交互式终端程序需要适配后才能处理 ACP 消息。
2. **构建镜像。** 在 `.deer-flow/acp/codex/` 单独准备 Dockerfile 和依赖锁，包含所需的 Git、语言运行时及测试工具。核对本机平台 `linux/arm64`、入口、版本和实际执行用户。将验证过的镜像 ID 写入新启动器。当前 MiniMax 启动器固定了镜像 ID 并禁止自动拉取，单独覆盖镜像标签不会切换其版本。
3. **安排登录及刷新。** 用单独的卷或受控密钥来源完成认证。区分初次登录时所需的写入和执行任务时所需的读取。查清新工具的锁文件、令牌刷新和缓存位置，分别准备可写目录。不要复制 Mac 个人主目录或 MiniMax 登录文件。也不要把密钥写进镜像、Git 或命令行。
4. **新增启动器。** 放在 `backend/.deer-flow/bin/deerflow-course-codex` 并赋予执行权限。沿用路径校验、固定镜像、清理逻辑、标准流转发和最小挂载。将参数校验改成接受空列表，容器启动命令末尾只放该镜像 ID。按新工具调整 HOME、凭据、可写目录和网络策略。保留对 `cwd` 的约束，默认清空传给外部进程的 `mcpServers`，避免转发 Gateway 工具凭据。
5. **注册并加载。** 把下面的 `codex` 合入已有 `acp_agents`，与 `mcode` 同级。保留原条目，整个文件只用一个 `acp_agents` 键。让 Gateway 加载新配置，在新线程确认工具描述包含新名称，必要时等现有任务完成后再重启 Gateway。
6. **按第 6 节验收。** 确认新工具通过且原有 MiniMax 路径仍可用。若接入失败，可以只撤回新增条目并重新加载配置，保留原有镜像和认证卷。

```yaml
acp_agents:
  codex:
    command: /app/backend/.deer-flow/bin/deerflow-course-codex
    args: []
    env:
      DEER_FLOW_HOST_BASE_DIR: "$DEER_FLOW_HOST_BASE_DIR"
    description: "在当前线程的独立仓库副本中使用 Codex 开发和测试"
    timeout_seconds: 1800
    auto_approve_permissions: false
```

`args: []` 对应本例约定的无参数启动器。现有 MiniMax 入口要求 `["acp"]`。这个 YAML 只负责注册命令，创建镜像、登录、挂载凭据和向容器传入必要变量均由部署者及启动器负责。

### 安全与权限

- [Docker 引擎控制权限很高](https://docs.docker.com/engine/security/#docker-daemon-attack-surface)。只给受信任的 Gateway 挂套接字。新 Agent 不需要 Docker 套接字、GitHub App 私钥、Gateway 全部环境变量或整份运行时数据目录。
- 现有 MiniMax 启动器使用只读根文件系统、临时 HOME、丢弃 Linux capabilities、禁止提升权限，并限制 CPU、内存和进程数。仅从独立中国区登录卷只读挂入 `auth.json` 和 `auth-state.json`。锁文件写入临时目录，`.minimax/shims` 和 `.minimax/bin` 的可执行临时挂载仅用于该工具。详见 [MiniMax 登录与维护](../.deer-flow/acp/mcode/README.md)。
- [当前 ACP 权限策略](../backend/packages/harness/deerflow/config/acp_config.py) 在 `auto_approve_permissions: false` 时拒绝发来的 ACP 权限请求，无人工审批弹窗。工具自身允许的命令仍可能运行。应分别检查工具策略、文件挂载、执行用户和网络出口。AIO 的网络策略不会自动覆盖独立启动的容器。
- 当前启动器检查账号和线程路径。同账号的其他角色也可能调用这一部署级工具。若需要按角色限制，须另行配置或落实工具访问控制。
- 如果以后切到本地进程沙箱或 Kubernetes Provisioner，部署脚本不会自动加载现有 DooD 挂载。届时需为独立 Agent 另行设计运行方式。

## 5. 仅在 AIO 里增加 CLI

1. 确认当前 AIO 镜像的版本、架构和默认用户，使用兼容的固定版本作为 Dockerfile 的基础镜像。
2. 在构建阶段安装指定版本的 CLI 和依赖，恢复原运行用户，保留 AIO 原有服务入口和 8080 端口行为。推理或远程调用所需的认证另行准备。
3. 将新镜像构建到 Gateway 连接的 Docker 引擎中。在现有 `sandbox` 段增加一行，例如 `image: course-aio-tools:1.0`，保留其他字段。
4. 让 Gateway 加载配置，使用新建的 AIO 容器验证 `command -v <命令名>` 和版本号，再执行一个小任务。已有容器可能会复用旧镜像，临时装在容器可写层的工具在容器被删除时会丢失。

这条路径供 Bash 调用 CLI。若希望该工具出现在 `invoke_acp_agent` 的候选项里，还要完成第 4 节的注册和进程接入。

## 6. 验收和排查

在 Mac 终端执行以下检查，只输出本次排查所需的状态。

```bash
docker exec deer-flow-gateway sh -c 'test -S /var/run/docker.sock && command -v docker && docker version --format "{{.Client.Version}} / {{.Server.Version}}"'
docker exec deer-flow-gateway test -x /app/backend/.deer-flow/bin/deerflow-course-mcode
docker image inspect deerflow-course-mcode:0.8.8 --format '{{.Os}}/{{.Architecture}} {{.Id}}'
docker ps --filter label=deerflow.course.acp=mcode --format '{{.Names}} {{.Status}}'
```

第一条能同时看到客户端和引擎版本，说明 Gateway 可以连通 Docker。第二条成功时没有输出。最后一条在空闲时为空属于正常情况。新增 Agent 应换用其实际启动器、镜像及标签。

| 测试 | 必须看到的证据 |
| --- | --- |
| 发起一次 `invoke_acp_agent`，要求只返回 `ACP_OK` | 工具记录显示正确的 Agent 名，初始化、创建会话和模型回复均成功 |
| 让该 Agent 实际执行 `pwd -P`、`echo ~` | 工作目录是当前线程的 `acp-workspace`，HOME 是容器内目录 |
| 在独立测试线程创建一个唯一命名的小文件，结束后再调用同一 Agent 读取 | 第一次的临时容器已回收，第二次仍读到原内容 |
| 同线程用 AIO 读取 `/mnt/acp-workspace/<文件名>` | 文件内容一致，挂载在 AIO 中为只读。另一个新线程没有该文件 |
| 在独立仓库副本完成一次改动和测试 | 核对实际 diff、测试结果和容器回收情况，确认原有仓库未变 |

若 Gateway 报找不到命令，先查 `command` 路径、执行权限及脚本解释器。若 Docker 报挂载源不存在，先核对 Mac 根目录和线程目录换算。若初始化成功但会话创建失败，优先检查登录区域、令牌有效期和锁文件写权限。若能对话却无法执行命令，再检查 Agent 自身策略、ACP 拒绝记录及挂载的执行权限。
