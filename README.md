# Study Steward 学习管家（QwenPaw Skill）

一个把"学过的东西"管起来的复习管家：**1/3/7 间隔账本、连对两次才算过、答错顺延、两次错升级顽固点、每天晨报送该看的**。

- 平台：QwenPaw ≥ 2.2（Anthropic Agent Skills 格式，可被 `qwenpaw skills install` 直接导入）
- 数据：包内零真实数据，演示一律用 `assets/` 虚构材料
- 判卷归人：对错由学习者回报，agent 不自行判分

## 30 秒上手

```bash
python3 scripts/ledger.py init --file study_ledger.json
python3 scripts/ledger.py add --file study_ledger.json --topic "一元二次不等式" --prompt "x²-3x+2<0 的解集?" --date 2026-12-18
python3 scripts/ledger.py report --file study_ledger.json --date 2026-12-19
python3 scripts/ledger.py mark --file study_ledger.json --topic "一元二次不等式" --result correct --date 2026-12-19
```

装进 QwenPaw 后直接对 agent 说："给 Alice 建复习账本：今天学了 xxx、yyy" —— 参考 `references/use-cases.md` 三个可复现用例。

## 设计文档
`references/rules.md`（账本 schema 与规则全文）· `references/use-cases.md`（评审用例）

License: MIT
