# 学习管家 设计文档（账本 schema 与规则全文）

定位：把本工作区已连跑的学习闭环（日报入账 → 1/3/7 账本 → 晨报复习 → 连对销账）抽象成**通用可分发包**。
载体决策见 spec-notes.md §6：v0 以 Skill 为主，PawApp 为升级形态。
⚠️ 本文所有数据均为虚构演示（学生 Alice，科目 数学/英语），不含任何真实用户数据。

## 1. 核心对象：复习账本（ledger）

> schema v2（v1.1 起）。v1.0 的 `mm-dd` 无年份链点位在首次加载时**自动迁移**一次（`schema_version` 门控），
> 年份锚定在条目的 ISO `due` 上；无法解析的坏日期转 `:skipped` 并在 stderr 提示，不阻塞晨报。

```jsonc
{
  "schema_version": 2,         // 迁移门控：!=2 时加载即迁移，迁移完写回
  "items": [
    {
      "id": "s-3f9a21c4",           // 入账时生成的 uuid 前 8 位十六进制（v1.0 旧值原样保留）
      "topic": "一元二次不等式",      // 知识点（string），同 topic 且未 done 时重复入账会被跳过（幂等）
      "prompt": "x²-3x+2<0 的解集?",  // 自测问题（可选，无则只列 topic）
      "source": "2026-12-18 日报",   // 入账出处（可追溯）
      "due": "2026-12-19",          // 最近一个待复习日（ISO YYYY-MM-DD）
      "chain": ["2026-12-19:pending", "2026-12-21:pending", "2026-12-25:pending"],
                                    // 1/3/7 天三次复习点位，完整 ISO:状态
                                    // 状态 ∈ pending / correct / wrong / skipped
      "done": false,                // 连对 2 次销账 → true（chain 剩余点位转 skipped）
      "stubborn": false,            // 显式顽固标记（v1.2 新增；旧账本迁移时从 note 回填）
      "note": ""                    // migrated@ / pushed xN@ / stubborn@ 等人类可读备注
    }
  ],
  "rule": "1/3/7 spaced review; 2 consecutive correct => done; wrong => push; >=2 wrong => stubborn",
  "last_ingest": "2026-12-18T23:30:00",   // 上次写账时间（记账信息；幂等由 topic 去重实现）
  "last_migration": "2026-12-23"          // 最近一次 schema 迁移日期（v2 起存在）
}
```

## 2. 生命周期规则（判定逻辑在 scripts/ledger.py，SKILL.md 引用）

1. **入账**：每个新知识点建 item，chain 初始化为 `今天+1d / +3d / +7d`（完整 ISO 日期）。
   幂等：同 topic 且未 done → 跳过不重复；已 done → 重开新一轮 chain。
2. **销账（连对两次才算过）**：点位复习后由**用户**回报结果（agent 永不判卷）；连续 2 次
   correct → 剩余点位转 skipped、`done=true`、`due` 落在结算日。
3. **顺延**：回答 wrong → 未走过的 pending 点位整体右移（+3 / +7 / +7…），`note` 记 `pushed xN`，
   `due` 重算为最早 pending 日（correct 分支同样重算）。
4. **顽固升级**：累计 fails ≥2 → `stubborn=true`（并在 `note` 打 `stubborn@日期`），该 item
   每日必现于晨报"顽固区"，直到连对 2 次销账。
5. **幂等摄取**：以 topic 去重；同一日报重贴不产生重复账目。
6. **退出码**：正常流程 0；错误（NOGLOVE 未找到 topic / 无剩余点位）→ stderr + 退出码 1，
   便于脚本化调用判成败。

## 3. 两条流水线

- **晚间·日报摄取**（触发：用户贴日报文本，或 23:30 cron 提醒"该交日报了"）：
  解析 → 新知识点入账 / 对已有 pending 点位做销账·顺延·顽固判定 → 输出 diff（入 N 条 / 销 M 条 / 顺延 K 条 / 顽固 +J 条）。
- **晨间·晨报**（触发：07:30 cron，`--type agent --silent`，投递渠道由用户接）：
  读账本 → 按"今日点位 / 逾期区 / 顽固区 / 两天内到点"分组输出该看什么（topic+prompt）；
  晨报只提醒不出题，答题结果由用户回报后走晚间销账。

## 4. Agent 配置 vs 用户接入点（打包边界）

**随包分发（agent 配置，用户免改可用）：**
- SKILL.md：账本 schema、§2 全部判定规则、晨报/摄取两个 prompt 模板；
- 模板文件：`ledger.empty.json`（§1 骨架，零真实数据）、示例日报（虚构 Alice 数学/英语）；
- cron 模板（文档片段，不自动注册——遵守 QwenPaw "定时任务先审核再启用"惯例）：
  `qwenpaw cron create --agent-id <id> --type agent --cron "30 7 * * *" ... "生成今日复习晨报"` 与 23:30 日报提醒两条；
- （PawApp 升级形态时）`ManagedAgentProfileSpec`：name="学习管家"、persona_dir 带学习教练人设、plan_enabled。

**用户接入点（安装后各自配置）：**
- 笔记源：粘贴文本 / 邮箱 / flomo / 备忘录——v0 只承诺"贴文本即摄取"，其余为接入位说明；
- 科目体系与知识点粒度（谁拆分算谁的，agent 只提议）；
- 晨报投递渠道与时刻（默认 console，可换 feishu/dingtalk，时区默认用户 QwenPaw 语言/环境推导）；
- 模型与判卷口径（对错由用户回报，agent 不自行判卷，避免幻觉销账）。

## 5. v0 明确不做

不出题（题目来源=用户日报自带 prompt 或留空）、不接 Anki/外部 SRS、不自动抓取邮件（涉隐私授权，留作 v1 接入位）、账本不做多学生隔离（单账本单人，多人=多 workspace）。

## 6. 与"Agent Card"规格的映射

- Skill 形态：`SKILL.md + 模板 + cron 文档` → ModelScope skills 上架 → `qwenpaw skills install <url>` 一句话导入（spec-notes §1，已核实闭环）；
- PawApp 形态：`plugin.json(sdk.capabilities=["apps","tools","storage"]) + meta.pawapp` → `qwenpaw plugin install <zip>` → ensure() 出"学习管家"独立 agent（spec-notes §3，框架机制已核实，示例模板仓库内无现成 PawApp 样例可抄，需自写，风险已标注）。
