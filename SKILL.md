---
name: study-steward
description: "AI learning steward: a spaced-repetition review ledger (1/3/7) with daily-report ingestion, two-consecutive-correct completion rule, push/stubborn mechanics, and a morning 'what to review today' briefing. Use when the user wants to track learned知识点, ingest study daily reports, or generate review schedules."
---

# Study Steward 学习管家

把"学过的东西"变成一本会自己滚动的复习账本。核心原则：**错题不会消失，只会挪格子；连续两次答对才算过；两次答错升级为顽固点，天天见面。**

## 何时使用

- 用户贴来学习日报/笔记/课程记录，要求"记下来以后复习"
- 用户问"今天该复习什么"
- 用户回报复习结果（"勾股定理答对了/没记住"）
- 定时任务触发晨报或晚间入账提醒

## 账本

文件：当前工作区 `study_ledger.json`（不存在则 `init`）。所有读写走 `scripts/ledger.py`，**不要手改 JSON**。

```bash
python3 scripts/ledger.py init   --file study_ledger.json
python3 scripts/ledger.py add    --file study_ledger.json --topic "一元二次不等式" --prompt "x²-3x+2<0 的解集?" --source "12-18 日报"
python3 scripts/ledger.py report --file study_ledger.json
python3 scripts/ledger.py mark   --file study_ledger.json --topic "勾股定理" --result correct   # 或 wrong
```

## 规则（agent 判定逻辑，勿自创）

1. **入账**：每个新知识点建一条，复习点位 = 今天+1 / +3 / +7 天。
2. **销账**：用户回报 correct 记一个点位；**同一条连续 2 次 correct → done，剩余点位作废**。
3. **顺延**：回报 wrong → 未走的点位整体右移一档（7 之后按 7 循环），备注记 `pushed`。
4. **顽固**：累计 wrong ≥2 次 → 标 `stubborn`，此后**每天**出现在晨报顽固区，直到连续 2 次 correct。
5. **幂等**：同 topic 已存在（未 done）则 add 不重复建账；重贴同一份日报不产生重复条目。
6. **判卷归人**：对错由用户回报，agent 不自行判卷、不猜结果。

## 两条工作流

**晚间·日报摄取**：用户贴日报 → 你拆出知识点（粒度拿不准就问一句）→ 逐条 `add`；同时把用户口头回报的结果逐条 `mark` → 向用户播报 diff：入 N / 销 M / 顺延 K / 顽固 +J。

**晨间·复习提醒**：跑 `report` → 按输出分三段呈现：`今日点位`（topic+prompt）、`逾期区`、`顽固区`。**只提醒不出题不判分**，答题结果晚间再进账。

## 定时化（可选，装完由用户自己启用，勿自动注册）

```bash
qwenpaw cron create --agent-id <id> --type agent --cron "30 7 * * *" --name "复习晨报" --text "运行 study_ledger 的 report，按今日点位/逾期/顽固三段生成晨报"
qwenpaw cron create --agent-id <id> --type agent --cron "30 23 * * *" --name "日报摄取提醒" --text "提醒用户提交今日学习日报；若有未回报的今日点位一并询问"
```

## 素材

- `references/rules.md`：账本 schema 与规则全文
- `references/use-cases.md`：三个可复现用例（评审用）
- `assets/ledger.empty.json`：空账本模板
- `assets/sample-daily-report.md`：虚构演示日报（学生 Alice）

## 隐私红线

本 skill 分发包内**零真实数据**；演示一律使用 `assets/` 中的虚构材料。用户数据只落用户自己的工作区。
