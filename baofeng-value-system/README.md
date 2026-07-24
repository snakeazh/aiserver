# 宝丰能源价值投资体系

面向 **600989.SH 宝丰能源** 的可执行价值投资框架：把「煤制烯烃价差 → 盈利 → 估值 → 仓位」串成一条决策链，并用每日三指标（价格 / 资金 / 价差）做跟踪。

## 体系结构

| 层级 | 内容 | 路径 |
|------|------|------|
| 商业模式 | 护城河、产能、盈利驱动 | `framework/01-business-model.md` |
| 估值方法 | 价差盈利桥、PE 带宽、安全边际 | `framework/02-valuation.md` |
| 日常监控 | 价格 / 主力资金 / 煤–烯烃价差 | `framework/03-monitoring.md` |
| 决策框架 | 加仓 / 持有 / 减仓检查清单 | `framework/04-decision-framework.md` |
| 数据基线 | 财报与假设参数 | `data/baseline.json` |
| 计算引擎 | 估值与敏感性 | `src/` |
| 看板 | 本地 Web 面板 | `web/` |

## 核心逻辑（一句话）

> **油强煤稳 → 价差走阔 → 吨利抬升 → 利润上修 → 在合理 PE 带下方买入；价差收窄或资金持续出逃时降仓。**

## 快速开始

```bash
cd baofeng-value-system
pip install -r requirements.txt
python -m src.cli snapshot          # 拉取行情+资金+估值快照
python -m src.cli value             # 打印估值区间
python -m src.cli serve             # 启动看板 http://127.0.0.1:8765
```

不联网时可用内置基线数据跑估值：

```bash
python -m src.cli value --offline
```

## 当前基线（2025 年报 / 2026Q1）

- 烯烃产能约 **520 万吨/年**（内蒙项目达产后居煤制烯烃第一）
- 2025：营收 **480.4 亿**，归母净利 **113.5 亿**，ROE **~25%**
- 2026Q1：营收 **132.4 亿**，归母净利 **36.6 亿**
- 宁东四期 **50 万吨** 烯烃预计 2026 年底投产

> 本体系仅供研究与自我纪律约束，不构成投资建议。
