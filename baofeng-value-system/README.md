# 宝丰能源价值投资体系

面向 **600989.SH 宝丰能源** 的可执行价值投资框架：以 **格雷厄姆安全边际** 为买入硬门槛，把「煤制烯烃价差 → 保守内在价值 V → 买入上限 P* → 仓位」串成决策链，并用每日三指标（价格 / 资金 / 价差）做跟踪。

## 体系结构

| 层级 | 内容 | 路径 |
|------|------|------|
| 商业模式 | 护城河、产能、盈利驱动 | `framework/01-business-model.md` |
| 估值方法 | **格雷厄姆 MOS** + 价差盈利桥 | `framework/02-valuation.md` |
| 日常监控 | 价格 / 主力资金 / 煤–烯烃价差 | `framework/03-monitoring.md` |
| 决策框架 | PASS/HOLD/FAIL 闸门与检查清单 | `framework/04-decision-framework.md` |
| 数据基线 | 财报、格雷厄姆参数 | `data/baseline.json` |
| 计算引擎 | 估值与敏感性 | `src/` |
| 看板 | 本地 Web 面板 | `web/` |

## 核心逻辑（一句话）

> **保守估算 Appraised V = min(格雷厄姆公式值, 悲观盈利能力值)；仅当现价 ≤ V×(1−33.3%) 且 ≤ Graham Number 时允许加仓。**

## 快速开始

```bash
cd baofeng-value-system
pip install -r requirements.txt
PYTHONPATH=. python -m src.cli snapshot          # 拉取行情+资金+估值快照
PYTHONPATH=. python -m src.cli value --plain     # 打印格雷厄姆闸门与估值
PYTHONPATH=. python -m src.cli serve             # 启动看板 http://127.0.0.1:8765
```

不联网时可用内置基线数据跑估值：

```bash
PYTHONPATH=. python -m src.cli value --offline --plain
```

## 当前基线（2025 年报 / 2026Q1）

- 烯烃产能约 **520 万吨/年**（内蒙项目达产后居煤制烯烃第一）
- 2025：营收 **480.4 亿**，归母净利 **113.5 亿**，ROE **~25%**
- 2026Q1：营收 **132.4 亿**，归母净利 **36.6 亿**
- 宁东四期 **50 万吨** 烯烃预计 2026 年底投产

## 格雷厄姆参数（可改 `data/baseline.json` → `graham`）

| 参数 | 默认 | 含义 |
|------|------|------|
| `required_mos_pct` | 33.3 | 要求安全边际（约 1/3） |
| 归一化 EPS | 2024–2025 均值 | 避免用高峰盈利 |
| `assumed_growth_pct` | 5 | 公式中的保守 g |
| `defensive_pe_for_bear` | 10 | 悲观盈利能力估值 PE |
| Graham Number | √(22.5×EPS×BPS) | 加仓第二天花板 |

## 辅助情景示意（非买入依据）

| 情景 | 吨净利 | 假设销量 | 情景净利 | 合理中轴股价（12.5×） |
|------|--------|----------|----------|----------------------|
| 悲观 | 2200 | 500 万吨 | ~118 亿 | ~20 元 |
| 基准 | 3000 | 500 万吨 | ~158 亿 | ~27 元 |
| 乐观 | 3600 | 500 万吨 | ~188 亿 | ~32 元 |

> 本体系仅供研究与自我纪律约束，不构成投资建议。
