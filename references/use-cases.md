# 可复现用例草案（评审视角，v0）

约定：目标 QwenPaw ≥2.2；虚构发布者 `demo-publisher`，包名 `study-steward`；测试智能体 `learner`；
演示日期锚定 2026-12-19（周六）；chain 点位为完整 ISO 日期（v1.1+ schema v2）。所有姓名/题目均为虚构（学生 Alice，科目 数学/英语）。

## UC1 导入后一句话建账本并排复习

**前置**：QwenPaw 已安装并配好模型；`study-steward` skill 已发布到 ModelScope（评审可用仓库内 `modelscope.cn/skills/@anthropics/skill-creator` 同类页面核对格式，或走 Zip 上传兜底）。

```bash
# 1) 一行导入（URL 源已在 docs/skills.zh.md 白名单内）
qwenpaw skills install https://modelscope.cn/skills/demo-publisher/study-steward --agent-id learner
qwenpaw skills list --agent-id learner        # 校验 installed_from=modelscope
```

在 Console 打开 `learner` 会话输入一句话：

```text
给 Alice 建复习账本：今天学了一元二次不等式、三角函数诱导公式、英语现在完成时，帮我排好复习计划
```

**预期输出**（agent 回复含 diff 摘要 + 落盘）：

```text
已入账 3 条（ledger 新增 3 items）：
- 数学/一元二次不等式  chain: 2026-12-20:pending / 2026-12-22:pending / 2026-12-26:pending
- 数学/三角函数诱导公式 chain: 2026-12-20:pending / 2026-12-22:pending / 2026-12-26:pending
- 英语/现在完成时      chain: 2026-12-20:pending / 2026-12-22:pending / 2026-12-26:pending
规则：1/3/7  spaced review，连对 2 次销账，答错顺延，≥2 错转顽固。
```

**通过标准**：`workspaces/learner/` 下出现 `study_review.json`（或同构 ledger），items 字段与 plan.md §1 schema 一致、due 按 +1/+3/+7 排布；重复发同一句话不产生重复条目（幂等）。

## UC2 喂一份学习日报 → 自动销账 + 顺延 + 顽固标记

**前置**：ledger 已有以下状态（可用 UC1 话术预置）：
`勾股定理` chain=`2026-12-18:correct, 2026-12-19:pending, 2026-12-22:pending`（12-18 已连对 1 次，此前另错 1 次）；
`英语定语从句` chain=`2026-12-17:correct, 2026-12-19:pending`；`现在完成时` 首次到期未复。

```text
（把下面这段作为日报贴给 learner）
12-19 日报：
1. 英语定语从句 复习 对
2. 勾股定理 复习 错
3. 新学：数学 数列求和 错位相减
```

**预期输出**（回复 ledger diff，逐条可核对）：

```text
摄取完成 @12-19 日报：
[销账] 英语定语从句 → done=true（连对 2 次）
[顺延] 勾股定理 → chain 后移一档：2026-12-22 / 2026-12-26（累计 2 错 → stubborn=true，进顽固区）
[入账] 数学/数列求和·错位相减 → chain 2026-12-20 / 2026-12-22 / 2026-12-26 全 pending
diff: done +1, pushed +1(stubborn +1), new +1
```

**通过标准**：账本文件内三处状态与回复一一对应；`stubborn` 字段置 true 并写入 note；同份日报重贴 diff 全零（topic 去重幂等）。

## UC3 生成当日复习晨报段

**前置**：UC2 完成后。注册晨报 cron（按 QwenPaw 惯例"先审核再启用"，CLI 建完手动 run 验证）：

```bash
qwenpaw cron create --agent-id learner --type agent --schedule-type cron \
  --name "study-morning-digest" --cron "30 7 * * *" --silent \
  --text "读取复习账本，生成今日复习晨报（只提醒、不出题）"
qwenpaw cron list                       # 确认任务存在、待审核状态
qwenpaw cron run <job_id>               # 立即执行一次
```

**预期输出**（晨报段，投递到任务会话/收件箱）：

```text
☀️ 2026-12-20 复习晨报（共 4 条到期）
今日点位：
- [数学] 一元二次不等式（首点）
- [数学] 三角函数诱导公式（首点）
- [数学] 数列求和·错位相减（首点）
- [数学] 勾股定理（顺延后第 2 点）
顽固区（每日必现直到连对 2 次）：勾股定理
逾期：无 ｜ 昨日销账：英语定语从句
```

**通过标准**：晨报仅列"该看什么"不含新题；stubborn 项单列；done 项不出现；`qwenpaw cron state <job_id>` 显示最近一次执行成功。

## 已知评审风险

- UC1 的 modelscope URL 依赖 demo-publisher 实际完成上架（登录态流程，spec-notes §5 待办）；评审兜底路径 = 控制台"通过Zip上传"同包。
- PawApp 升级形态（自带"学习管家"agent 一键建号）仓库内无现成样例，属自创，v0 用例不覆盖。
