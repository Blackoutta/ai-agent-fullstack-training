# 接入真实 DeerFlow

此部分供讲师课前联调，不计入学生两小时必做作业。它调用真实模型，可能产生模型费用。默认离线命令不会执行本节内容。

## 版本与接口依据

固定源码提交：`60f4349115b3e49423da544c23ffdccaf56d8bb2`。

- [DeerFlowClient](https://github.com/bytedance/deer-flow/blob/60f4349115b3e49423da544c23ffdccaf56d8bb2/backend/packages/harness/deerflow/client.py)：构造参数 config_path/model_name/subagent_enabled；stream 返回 type/data 事件。
- [工具组装](https://github.com/bytedance/deer-flow/blob/60f4349115b3e49423da544c23ffdccaf56d8bb2/backend/packages/harness/deerflow/tools/tools.py)：通过 tools[].use 解析 BaseTool，配置 name 与实际工具名保持一致。
- [配置示例](https://github.com/bytedance/deer-flow/blob/60f4349115b3e49423da544c23ffdccaf56d8bb2/config.example.yaml)：models、tool_groups、tools、sandbox 等按该版本配置。
- [后端安装说明](https://github.com/bytedance/deer-flow/blob/60f4349115b3e49423da544c23ffdccaf56d8bb2/backend/README.md)：后端环境在 backend/ 下安装。

换用其他 DeerFlow 版本时先重做 preflight，不应假定路径和接口永久不变。讲师包保留部分只读源码参考。

## 1 准备独立运行环境

使用已有的课程专用 DeerFlow 环境，或新建独立 checkout，不在学员现有开发分支切版本。新目录安装示例：

```bash
git clone https://github.com/bytedance/deer-flow.git deer-flow-course
cd deer-flow-course
git checkout 60f4349115b3e49423da544c23ffdccaf56d8bb2
cp config.example.yaml config.yaml
cd backend
make install
```

按该版本说明配置可用模型和沙箱。模型凭据用环境变量引用，不放进教学 ZIP、PPT 或录屏。此文不替你选择供应商或创建云资源。

## 2 完成练习配置并注册两个 Tool

先完成前三课编辑区，或在讲师副本依次应用 1、2、3 课答案。将下列路径替换为自己的绝对路径；`COURSE_KIT_PATH` 和 `DEERFLOW_COURSE_ROOT` 为本节专用变量。

```bash
export COURSE_KIT_PATH="/absolute/path/to/course-kit"
export DEERFLOW_COURSE_ROOT="/absolute/path/to/deer-flow-course"
export PYTHONPATH="$COURSE_KIT_PATH${PYTHONPATH:+:$PYTHONPATH}"
cd "$DEERFLOW_COURSE_ROOT/backend"
uv run python "$COURSE_KIT_PATH/integrations/prepare_config.py" --base "$DEERFLOW_COURSE_ROOT/config.yaml" --out "$DEERFLOW_COURSE_ROOT/config.course.yaml"
```

该脚本在新文件中追加 course-research 组和两个 Tool，不覆盖原配置，也不自动替换其他工具。保持新配置与原文件同目录，以免相对路径改变含义。

两个 Tool 的实际 use：

```yaml
tool_groups:
  - name: course-research
tools:
  - name: course_public_search
    group: course-research
    use: integrations.deerflow_tools:course_public_search
  - name: course_internal_search
    group: course-research
    use: integrations.deerflow_tools:course_internal_search
```

不要把这个片段直接覆盖完整 config.yaml。Tool 只能读取包内白名单资料，不能接受任意文件路径或 URL。query 记录意图，source_ids 选择资料；它不是语义检索服务。内部 Tool 返回合成材料，不能当成真实 Wiki/飞书接入。

## 3 无模型预检

把 `your-configured-model-name` 替换为 config.course.yaml 中 models[].name：

```bash
uv run python "$COURSE_KIT_PATH/integrations/run_deerflow.py" --config "$DEERFLOW_COURSE_ROOT/config.course.yaml" --model your-configured-model-name --preflight
```

预检实际导入客户端、检查接口参数、检查配置名称，并调用两个 LangChain Tool 包装器读取固定样本。它不调用模型，不证明网络、凭据、完整 Agent 或沙箱可用。

## 4 真实执行并保存结果

```bash
uv run python "$COURSE_KIT_PATH/integrations/run_deerflow.py" --config "$DEERFLOW_COURSE_ROOT/config.course.yaml" --model your-configured-model-name --case complete --out "$COURSE_KIT_PATH/runs/deerflow-live-01"
```

脚本把完整 Skill 和任务作为提示，开启 subagent_enabled，再消费实际流事件。要求 Agent 返回 research_plan 与 claims JSON。本地脚本验证精确引文后渲染报告。失败不会自动切回离线答案。

输出：

- `deerflow_events.jsonl`：实际流事件。
- `tool_audit.jsonl`：两个课程 Tool 的真实返回，包括实际读取的来源。
- `raw_answer.txt`：模型最终文本；JSON 不合法时仍保留。
- `run.json` / `error.json`：运行状态和失败原因；用量范围不明确时保持 null。
- 成功时生成 claims、sources、research_result、Markdown 和 HTML；语义质量仍待人工复核。

## 5 确认子 Agent 与执行边界

`subagent_enabled=True` 只启用能力，不能证明发生了委托。检查流中的 task 工具调用与实际返回，核对传入的 source_ids、维度和片段。若模型直接作答或 task 不可用，记录“未验证子 Agent 执行”，不能用离线 extraction.json 充当真机证据。

本适配器是嵌入式 Python 演示，不自动验证 Gateway HTTP、企业身份、真实 IM、云部署、持久化或多租户隔离。若要加入这些内容，先单独完成对应环境联调和验收。现有两个 Tool 的本地读取边界也不等同于容器沙箱边界。

技能可在课堂展示为普通 SKILL.md；本客户端入口直接把其内容注入本次提示，**未自动安装或声称触发了平台 Skill 发现机制**。若要演示平台安装，请通过固定版本的 Skill 管理功能导入 `skill/`，再核对实际启用状态，避免仅凭文件存在推断已加载。

## 已验证与未验证

本包的离线端到端、引用检查、异常样例、分课答案和打包行为可由附带测试复现。真实 DeerFlow 适配代码按固定源码接口编写；是否完成了模型、子 Agent 和沙箱联调，以当前发放包内 VALIDATION.json 及讲师自己的真机运行记录为准。没有记录即未验证。
