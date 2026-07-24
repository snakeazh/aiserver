from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from .fetcher import fetch_market_bundle
from .paths import JOURNAL_DIR, save_json
from .valuation import build_valuation


def _print_json(payload: Any) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def cmd_snapshot(args: argparse.Namespace) -> int:
    market = fetch_market_bundle(offline=args.offline)
    price = None
    mcap = None
    quote_pe = None
    if market.get("quote") and market["quote"].get("price"):
        price = float(market["quote"]["price"])
        mcap = market["quote"].get("market_cap_yi")
        quote_pe = market["quote"].get("pe_ttm")
    valuation = build_valuation(
        price=price,
        offline_price=args.assume_price,
        market_cap_yi=float(mcap) if mcap is not None else None,
        quote_pe_ttm=float(quote_pe) if quote_pe is not None else None,
    )
    payload = {"market": market, "valuation": valuation}
    if args.save:
        out = JOURNAL_DIR / "latest_snapshot.json"
        save_json(out, payload)
        print(f"已写入 {out}", file=sys.stderr)
    _print_json(payload)
    return 0


def cmd_value(args: argparse.Namespace) -> int:
    price = args.price
    mcap = None
    quote_pe = None
    if price is None and not args.offline:
        market = fetch_market_bundle(offline=False)
        if market.get("quote") and market["quote"].get("price"):
            price = float(market["quote"]["price"])
            mcap = market["quote"].get("market_cap_yi")
            quote_pe = market["quote"].get("pe_ttm")
    valuation = build_valuation(
        price=price,
        offline_price=args.assume_price or 23.38,
        market_cap_yi=float(mcap) if mcap is not None else None,
        quote_pe_ttm=float(quote_pe) if quote_pe is not None else None,
    )
    if args.plain:
        _print_plain(valuation)
    else:
        _print_json(valuation)
    return 0


def _print_plain(v: dict[str, Any]) -> None:
    meta = v["meta"]
    g = v.get("graham") or {}
    print(f"=== {meta['name']}（{meta['code']}）价值快照 ===")
    print(f"基线版本: {meta['version']}  as_of={meta['as_of']}")
    if v.get("price") is not None:
        print(
            f"现价: {v['price']:.2f}  | 辅助PE带区位: {v.get('primary_zone')}  "
            f"(相对基准中轴 MOS {v.get('primary_mos_pct')}%)"
        )
    print()
    print("--- 格雷厄姆安全边际（买入硬门槛）---")
    print(
        f"归一化EPS: {g.get('normalized_eps')}（{'/'.join(g.get('normalized_eps_periods') or [])}）  "
        f"乘数: {g.get('multiplier', {}).get('capped_multiplier')}×"
    )
    print(
        f"V_graham: {g.get('v_graham')}  V_bear: {g.get('v_bear')}  "
        f"→ Appraised V: {g.get('appraised_v')}（取自 {g.get('appraised_v_source')}）"
    )
    print(
        f"要求MOS: {g.get('required_mos_pct')}%  买入上限 P*: {g.get('buy_ceiling')}  "
        f"Graham Number: {g.get('graham_number')}"
    )
    if g.get("actual_mos_pct") is not None:
        print(
            f"实际MOS: {g.get('actual_mos_pct')}%  状态: {g.get('status')}  "
            f"可加仓: {'是' if g.get('can_buy') else '否'}  "
            f"距买入上限: {g.get('gap_to_buy_ceiling')}"
        )
    h1 = v.get("h1_preview") or {}
    pe = v.get("pe_metrics") or {}
    if h1.get("available"):
        print()
        print("--- 2026H1 业绩预告与新PE ---")
        print(
            f"归母净利 {h1['net_profit_yi_low']}–{h1['net_profit_yi_high']} 亿"
            f"（中枢 {h1['net_profit_yi_mid']}）  YoY {h1.get('yoy_growth_pct_low')}%–{h1.get('yoy_growth_pct_high')}%"
        )
        if pe.get("available") and pe.get("h1_annualized"):
            ann = pe["h1_annualized"]
            print(
                f"市值 {pe.get('market_cap_yi')} 亿 | 行情PE(TTM) {pe.get('quote_pe_ttm')} → "
                f"H1年化PE 低/中/高: {ann['low']['pe']} / {ann['mid']['pe']} / {ann['high']['pe']}"
            )
            print(
                f"主口径 {pe.get('primary_pe_label')}: {pe.get('primary_pe')}×  "
                f"(年化净利 {ann['mid']['net_profit_yi']} 亿 / EPS {ann['mid']['eps']})"
            )
            ttm = pe.get("ttm_approx") or {}
            if ttm.get("mid"):
                print(
                    f"近似TTM PE 低/中/高: {ttm['low']['pe']} / {ttm['mid']['pe']} / {ttm['high']['pe']}"
                    f"（TTM净利中枢 {ttm['mid']['net_profit_yi']} 亿）"
                )
            fwd = pe.get("forward_scenario") or {}
            if fwd:
                print(
                    "情景远期PE: "
                    + "  ".join(
                        f"{fwd[k]['label']}{fwd[k]['pe']}×({fwd[k]['net_profit_yi']}亿)"
                        for k in ("bear", "base", "bull")
                        if k in fwd
                    )
                )
        print(f"公告日 {h1.get('notice_date')}  |  {h1.get('graham_note')}")
    print()
    print("--- 辅助：价差情景 PE 带 ---")
    for key in ("bear", "base", "bull"):
        sc = v["scenarios"][key]
        b = sc["bands"]
        line = (
            f"[{sc['label']}] 净利 {sc['net_profit_yi']} 亿 | "
            f"低估≤{b['cheap_max']}  合理 {b['fair_min']}–{b['fair_max']} "
            f"(中轴 {b['fair_mid']})  偏贵≤{b['rich_max']}"
        )
        if "zone" in sc:
            line += f" | 现价区位 {sc['zone']}  MOS {sc['margin_of_safety_pct']}%"
        print(line)
    sp = v.get("spread") or {}
    print()
    if sp.get("available"):
        print(f"价差指数: {sp['spread_index']}（{sp['state']}） as_of={sp.get('as_of')}")
    else:
        print("价差: 未录入或不可用")
    hint = v.get("position_hint")
    if hint:
        print(
            f"仓位提示: {hint['action']} | 格雷厄姆 {hint.get('graham_status')} | "
            f"相对单票上限目标 {hint['target_of_single_cap_pct_range'][0]}"
            f"–{hint['target_of_single_cap_pct_range'][1]}%"
            f"（单票上限 {hint['single_name_cap_pct']}%）"
        )


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn

    from .api import app

    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="baofeng-value", description="宝丰能源价值投资体系 CLI")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("snapshot", help="行情+资金+估值快照")
    s.add_argument("--offline", action="store_true")
    s.add_argument("--assume-price", type=float, default=None)
    s.add_argument("--save", action="store_true")
    s.set_defaults(func=cmd_snapshot)

    v = sub.add_parser("value", help="打印估值区间")
    v.add_argument("--offline", action="store_true")
    v.add_argument("--price", type=float, default=None)
    v.add_argument("--assume-price", type=float, default=None)
    v.add_argument("--plain", action="store_true", help="人类可读输出")
    v.set_defaults(func=cmd_value)

    srv = sub.add_parser("serve", help="启动 Web 看板")
    srv.add_argument("--host", default="127.0.0.1")
    srv.add_argument("--port", type=int, default=8765)
    srv.set_defaults(func=cmd_serve)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
