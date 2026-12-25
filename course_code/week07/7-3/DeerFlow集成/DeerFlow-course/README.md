# DeerFlow 教学示例

请先阅读《DeerFlow 接入 GitHub 与 ACP 操作指南》。以下文件都不包含真实凭据。先在独立、可信的教学环境中核对版本和权限。示例仓库、用户名、App 名与文件路径需要替换。

1. 将 config/01-gateway.yaml 的键合并进部署 config.yaml。只在可信、有身份验证的管理入口启用 agents_api。将 config/gateway.env.example 中三个变量的实际值交给 Gateway。
2. 将 config/02-github-app.json 中的 github-app 合并到 extensions_config.json 的 mcpServers。检查可执行文件和 PEM 的路径，再重启 Gateway。只读访问使用 GitHub MCP Server v2.2.0。
3. 进入「智能体 → 导入智能体」，分别选择 agents/ 里的四个 JSON 文件。它们基于课程角色指令补充了操作边界，初始仅选择 file:read 工具组，沿用默认模型，未选插件、技能或可委派的子智能体。不要覆盖同名角色。选择范围无法隔离内置工具、ACP 子进程与系统凭据。
4. 如需课程技能，先检查并安装 course-requirement-analysis.skill。该版本根据课程技能改写，使用自然语言描述缺失信息的处理和三个交付物，省略了离线解释器的 course-rules。原课程文件用于离线练习。仅在 product 的设置中选择 github-app 和该技能。先独立验证读取能力。
5. 文件模式下，在所有者实际的 product/config.yaml 中合并 config/03-product.yaml。保留已有角色字段。用同一获准账号新发两条独立评论，分别带和不带有效提及，检查分发结果及运行记录。
6. 需要外部编码时才在隔离的开发环境中合并 config/04-acp.yaml。ACP 是部署级配置。检查启动器、权限、可继承的凭据和目标线程目录。仅在教学仓库副本上联调。

请逐项合并，保留原有模型、插件、技能和其他频道。四个 JSON 角色包均不携带 GitHub 绑定。不要直接把整个压缩包导入 DeerFlow，也不要把填好凭据的文件放回此包。
