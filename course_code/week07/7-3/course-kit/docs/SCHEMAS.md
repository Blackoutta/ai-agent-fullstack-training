# 课程产物与验收边界

## 输入与状态

requirement.json 的 requirement_id、version、allowed_values、acceptance、constraints、open_questions 和 status 必须一致。
needs_clarification 表示仍需确认，ready 表示本阶段产物可交接；这些是课程状态，不是 DeerFlow run 状态。
tasks.json 记录 owner、depends_on、输入输出引用和 done_when。交接包记录需求版本，禁止依靠共享聊天历史。

## 执行模式

| 值 | 含义 |
|---|---|
| offline_rule_replay | 课程 Python 规则解释器，无 LLM |
| offline_event_replay | 简化课程事件，无 Webhook、无真实 run |
| offline_contract_check | 检查产物字段，不执行另一角色 |
| local_python_tests | 真正执行本地 Python 测试 |
| provided_reference | 使用预置参考起点，不作为本人实现成绩 |
| manual_code_edit | 学员手动修改业务代码 |
| manual_orchestrated | 人工传递交接包，真实角色调用另留记录 |
| live 或 live_acp | 根据实际调用记录填写，不能靠配置存在判定 |
| replay 或 controlled_fault | 预录回放或讲师注入故障，附来源 |

exercise_id 是本包生成的本地执行标识，不能改名伪装成 DeerFlow run_id。
离线 token_usage=null。已知零用量与没有用量记录含义不同。

## 版本与测试

tests.json 包含实际命令、退出码、测试计数、日志和 source_snapshot。
source_digest 对 app、tests、fixtures 中非缓存文件的路径与 SHA-256 再做摘要。
它用于识别实际文件状态，不是 Git commit SHA，也不是 git diff 补丁指纹。
base_sha 仅当项目本身是 Git 根目录并已有提交时填写，避免误用上层仓库提交。
测试后再次改动代码须复测；unchanged_during_test=false 时不得判通过。
程序不能证明学生未修改测试，应由讲师对照固定测试与验收标准检查 diff。

## 交付记录

delivery.json 分开记录 pr_head_sha、观察到的当前 head 和 tested_sha。
checks 数组每条记录 name、pr_head_sha、tested_sha、status、conclusion；从真实运行核对后填写，不自行推断。
状态字段统一使用小写，例如 completed、success；从 GitHub CLI 的大写枚举复制时先转换大小写，保留原始查询结果作为证据。
若测试 PR head，tested_sha_relation=pr_head；若测试合并结果，使用 merge_result_verified 并附 checkout_log_ref。
record_complete 只检查记录是否能解释当前状态；delivery_passed 还要求 live、当前版本、必需检查完成且 success、已核对测试 SHA、审查/测试引用及无未完成项。
检查器不联网验证引用或审查内容，因此它不是生产发布闸门。讲师必须打开原始证据核查。

## 评估与评分

离线 evaluate 只读取 fixtures/review-sample.json 中的讲师标注，用一条规则说明可比条件和漏测风险。
它不会理解任意 Python diff。compare 要求固定样例、基线、工具和模式且只改变指定规则。
真实 Agent 评估使用 live-evaluation.json，固定模型、参数、输入、代码基线与干净线程。
允许 V2 没有改进；保留原始输出、具体位置、遗漏、误报与真实代价，不将单次结果推广为总体性能。
ACCEPTANCE.csv 为 14 条原课纲验收标准；记录合格与功能通过应分别评分。
