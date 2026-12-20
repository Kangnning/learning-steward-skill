# 学习管家 设计文档（账本 schema 与规则全文）

定位：把本工作区已连跑的学习闭环（日报入账 → 1/3/7 账本 → 晨报复习 → 连对销账）抽象成**通用可分发包**。
载体决策见 spec-notes.md §6：v0 以 Skill 为主，PawApp 为升级形态。
⚠️ 本文所有数据均为虚构演示（学生 Alice，科目 数学/英语），不含任何真实用户数据。

## 1. 核心对象：复习账本（ledger）

结构抽象自本工作区 `study_review.json`（本轮核实字段形态：90 items，chain 为 3 元素字符串列表，slot ∈ morning/noon/evening）：

```jsonc
{
  "items": [
    {
      "id": "s-0001",              // 稳定 ID，入账时生成
      "topic": "一元二次不等式",      // 知识点（string）
      "prompt": "x²-3x+2<0 的解集?",  // 自测问题（可选，无则只列 topic）
      "source": "12-18 日报",        // 入账出处（可追溯）
      "due": "2026-12-19",          // 最近一个待复习日（string, YYYY-MM-DD，用户时区）
      "slot": "morning",            // 晨报展示分组：morning/noon/evening
      "chain": ["12-19:pending", "12-21:-", "12-25:-"],  // 1/3/7 天三次复习点位
      "done": false,                // 全部点位按规则完成 → true
      "note": ""                    // 顽固标记、顺延原因等人类可读备注
    }
  ],
  "rule": "1/3/7 spaced review; 2 consecutive correct => done; fail => push +1 step; >=2 fails => stubborn",
  "last_ingest": "2026-12-18T23:30:00+08:00"   // 上次日报摄取时间，幂等防重
}
```

## 2. 生命周期规则（agent 判定逻辑，写死在 SKILL.md）

1. **入账**：日报摄取时每个新知识点建 item，chain 初始化为 `今天+1d / +3d / +7d` 三个复习点位。
2. **销账（连对两次才算过）**：某点位复习后用户回报结果；同一 item 连续 2 次"对"→ 剩余点位作废、`done=true`；账本体积随 done 项定期归档。
3. **顺延**：任一回答"错/没记住"→ 未走过的点位整体后移一档（1↔3↔7 内右移，7 之后按 7 重复），`note` 记 `pushed x1`。
4. **顽固升级**：累计失败 ≥2 次 → `note` 打 `stubborn`，该 item 每日必现于晨报"顽固区"，直到连续 2 次答对方可销账。
5. **幂等摄取**：以 `last_ingest` + topic 去重；同一日报重贴不产生重复账目。

## 3. 两条流水线

- **晚间·日报摄取**（触发：用户贴日报文本，或 23:30 cron 提醒"该交日报了"）：
  解析 → 新知识点入账 / 对已有 pending 点位做销账·顺延·顽固判定 → 输出 diff（入 N 条 / 销 M 条 / 顺延 K 条 / 顽固 +J 条）。
- **晨间·晨报**（触发：07:30 cron，`--type agent --silent`，投递渠道由用户接）：
  读账本 → 按 slot 分组输出"今天该看什么"：`今日点位(topic+prompt)` + `逾期区` + `顽固区`；晨报只提醒不出题，答题结果由用户回报后走晚间销账。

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

不出题（题目来源=用户日报自带 prompt 或留空）、不接 Anki/外部 SRS、不自动抓取邮件（涉隐私授权，留作 v1 接入点）、账本不做多学生隔离（单账本单人，多人=多 workspace）。

## 6. 与"Agent Card"规格的映射

- Skill 形态：`SKILL.md + 模板 + cron 文档` → ModelScope skills 上架 → `qwenpaw skills install <url>` 一句话导入（spec-notes §1，已核实闭环）；
- PawApp 形态：`plugin.json(sdk.capabilities=["apps","tools","storage"]) + meta.pawapp` → `qwenpaw plugin install <zip>` → ensure() 出"学习管家"独立 agent（spec-notes §3，框架机制已核实，示例模板仓库内无现成 PawApp 样例可抄，需自写，风险已标注）。
