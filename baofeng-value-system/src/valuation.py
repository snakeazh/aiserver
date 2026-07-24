from __future__ import annotations

import math
from typing import Any

from .paths import load_baseline, load_spread


def scenario_net_profits(baseline: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    b = baseline or load_baseline()
    bridge = b["earnings_bridge"]
    volume_wan = bridge["base_volume_wan_tons"]
    other = bridge["other_net_profit_yi"]
    out: dict[str, dict[str, Any]] = {}
    for key, sc in bridge["scenarios"].items():
        # 吨净利(元) × 销量(万吨) / 10000 = 亿元
        olefin_np = sc["net_per_ton_yuan"] * volume_wan / 10000.0
        total = olefin_np + other
        out[key] = {
            "key": key,
            "label": sc["label"],
            "description": sc["description"],
            "net_per_ton_yuan": sc["net_per_ton_yuan"],
            "volume_wan_tons": volume_wan,
            "olefin_net_profit_yi": round(olefin_np, 2),
            "other_net_profit_yi": other,
            "net_profit_yi": round(total, 2),
        }
    return out


def pe_price_bands(
    net_profit_yi: float,
    shares_yi: float,
    pe_bands: dict[str, float],
) -> dict[str, Any]:
    def px(pe: float) -> float:
        return round(net_profit_yi * pe / shares_yi, 2)

    fair_mid = (pe_bands["fair_min"] + pe_bands["fair_max"]) / 2
    return {
        "cheap_max": px(pe_bands["cheap_max"]),
        "fair_min": px(pe_bands["fair_min"]),
        "fair_mid": px(fair_mid),
        "fair_max": px(pe_bands["fair_max"]),
        "rich_max": px(pe_bands["rich_max"]),
        "implied_market_cap_fair_mid_yi": round(net_profit_yi * fair_mid, 2),
    }


def classify_zone(price: float, bands: dict[str, float]) -> str:
    if price <= bands["cheap_max"]:
        return "低估区"
    if price <= bands["fair_max"]:
        return "合理区"
    if price <= bands["rich_max"]:
        return "偏贵区"
    return "泡沫区"


def margin_of_safety(price: float, fair_mid: float) -> float:
    if fair_mid <= 0:
        return 0.0
    return round((fair_mid - price) / fair_mid * 100.0, 2)


def implied_net_profit_for_fair_mid(
    price: float,
    shares_yi: float,
    fair_pe: float,
) -> float:
    # price = NP * PE / shares  => NP = price * shares / PE
    return round(price * shares_yi / fair_pe, 2)


def compute_spread(spread: dict[str, Any] | None = None, baseline: dict[str, Any] | None = None) -> dict[str, Any]:
    b = baseline or load_baseline()
    s = spread if spread is not None else load_spread()
    if not s or "pe_yuan_per_ton" not in s:
        return {"available": False, "reason": "缺少价差录入"}
    k = b["spread_model"]["coal_weight_k"]
    pe = float(s["pe_yuan_per_ton"])
    pp = float(s["pp_yuan_per_ton"])
    coal = float(s["coal_yuan_per_ton"])
    index = 0.5 * (pe + pp) - k * coal
    # 粗糙状态机：相对经验中枢
    mid = 6500.0
    if index >= mid + 800:
        state = "走阔"
    elif index <= mid - 800:
        state = "收窄"
    else:
        state = "中性"
    return {
        "available": True,
        "as_of": s.get("as_of"),
        "source": s.get("source"),
        "pe_yuan_per_ton": pe,
        "pp_yuan_per_ton": pp,
        "coal_yuan_per_ton": coal,
        "k": k,
        "spread_index": round(index, 2),
        "state": state,
        "notes": s.get("notes"),
    }


def _normalized_eps(baseline: dict[str, Any]) -> dict[str, Any]:
    graham = baseline["graham"]
    periods = set(graham.get("normalized_eps_periods") or [])
    eps_list: list[tuple[str, float]] = []
    for row in baseline["financials"]["annual"]:
        if row["period"] in periods and row.get("eps") is not None:
            eps_list.append((row["period"], float(row["eps"])))
    if not eps_list:
        # fallback: all annual eps
        for row in baseline["financials"]["annual"]:
            if row.get("eps") is not None:
                eps_list.append((row["period"], float(row["eps"])))
    values = [e for _, e in eps_list]
    avg = sum(values) / len(values) if values else 0.0
    return {
        "periods": [p for p, _ in eps_list],
        "eps_list": values,
        "normalized_eps": round(avg, 4),
    }


def graham_multiplier(graham: dict[str, Any]) -> dict[str, Any]:
    g = float(graham["assumed_growth_pct"])
    base = float(graham["no_growth_pe"]) + float(graham["growth_coefficient"]) * g
    y = float(graham["aaa_yield_pct"])
    if graham.get("use_bond_yield_adjust", True) and y > 0:
        mult = base * 4.4 / y
        adjusted = True
    else:
        mult = base
        adjusted = False
    capped = min(mult, float(graham["max_pe_for_iv"]))
    return {
        "raw_multiplier": round(mult, 4),
        "capped_multiplier": round(capped, 4),
        "bond_adjusted": adjusted,
        "assumed_growth_pct": g,
        "aaa_yield_pct": y,
        "max_pe_for_iv": float(graham["max_pe_for_iv"]),
    }


def compute_graham(
    price: float | None,
    scenarios: dict[str, dict[str, Any]],
    baseline: dict[str, Any],
) -> dict[str, Any]:
    """格雷厄姆安全边际：保守 V、买入上限、PASS/HOLD/FAIL。"""
    graham = baseline["graham"]
    shares = baseline["shares"]["total_shares_yi"]
    eps_info = _normalized_eps(baseline)
    mult = graham_multiplier(graham)

    v_graham = round(eps_info["normalized_eps"] * mult["capped_multiplier"], 2)
    bear_np = scenarios["bear"]["net_profit_yi"]
    v_bear = round((bear_np / shares) * float(graham["defensive_pe_for_bear"]), 2)
    appraised_v = round(min(v_graham, v_bear), 2)

    required = float(graham["required_mos_pct"])
    buy_ceiling = round(appraised_v * (1.0 - required / 100.0), 2)

    # Graham Number uses normalized EPS and latest BPS
    bps = float(graham["bps"])
    gn_factor = float(graham["graham_number_pe"]) * float(graham["graham_number_pb"])
    graham_number = round(math.sqrt(gn_factor * eps_info["normalized_eps"] * bps), 2) if eps_info["normalized_eps"] > 0 else 0.0

    result: dict[str, Any] = {
        "required_mos_pct": required,
        "normalized_eps": eps_info["normalized_eps"],
        "normalized_eps_periods": eps_info["periods"],
        "multiplier": mult,
        "v_graham": v_graham,
        "v_bear": v_bear,
        "bear_net_profit_yi": bear_np,
        "defensive_pe_for_bear": float(graham["defensive_pe_for_bear"]),
        "appraised_v": appraised_v,
        "appraised_v_source": "v_graham" if v_graham <= v_bear else "v_bear",
        "buy_ceiling": buy_ceiling,
        "bps": bps,
        "graham_number": graham_number,
        "rule": "P <= Appraised_V * (1 - required_mos_pct/100) 方可加仓；且 P <= Graham Number",
    }

    if price is None:
        result["status"] = "UNKNOWN"
        result["actual_mos_pct"] = None
        result["below_graham_number"] = None
        result["can_buy"] = False
        return result

    actual_mos = margin_of_safety(price, appraised_v)
    below_gn = price <= graham_number if graham_number > 0 else False
    if price <= buy_ceiling:
        status = "PASS"
    elif price <= appraised_v:
        status = "HOLD"
    else:
        status = "FAIL"

    can_buy = status == "PASS" and below_gn
    result.update(
        {
            "price": price,
            "actual_mos_pct": actual_mos,
            "status": status,
            "below_graham_number": below_gn,
            "can_buy": can_buy,
            "gap_to_buy_ceiling": round(price - buy_ceiling, 2),
            "gap_to_appraised_v": round(price - appraised_v, 2),
        }
    )
    return result


def summarize_h1_preview(baseline: dict[str, Any] | None = None) -> dict[str, Any]:
    b = baseline or load_baseline()
    preview = (b.get("financials") or {}).get("preview")
    if not preview:
        return {"available": False}
    shares = b["shares"]["total_shares_yi"]
    mid = float(preview["net_profit_yi_mid"])
    low = float(preview["net_profit_yi_low"])
    high = float(preview["net_profit_yi_high"])
    # 半年销量近似按年假设的一半，反推隐含吨净利（仅示意）
    volume_h1 = b["earnings_bridge"]["base_volume_wan_tons"] / 2.0
    other_h1 = b["earnings_bridge"]["other_net_profit_yi"] / 2.0
    implied_ton = round((mid - other_h1) * 10000.0 / volume_h1, 0) if volume_h1 else None
    return {
        "available": True,
        "period": preview["period"],
        "type": preview.get("type"),
        "notice_date": preview.get("notice_date"),
        "net_profit_yi_low": low,
        "net_profit_yi_high": high,
        "net_profit_yi_mid": mid,
        "yoy_growth_pct_low": preview.get("yoy_growth_pct_low"),
        "yoy_growth_pct_high": preview.get("yoy_growth_pct_high"),
        "deducted_net_profit_yi_low": preview.get("deducted_net_profit_yi_low"),
        "deducted_net_profit_yi_high": preview.get("deducted_net_profit_yi_high"),
        "q2_net_profit_yi_low": preview.get("q2_net_profit_yi_low"),
        "q2_net_profit_yi_high": preview.get("q2_net_profit_yi_high"),
        "simple_annualized_mid_yi": round(mid * 2, 1),
        "implied_h1_net_per_ton_yuan": implied_ton,
        "h1_eps_mid": round(mid / shares, 3),
        "drivers": preview.get("drivers") or [],
        "source": preview.get("source"),
        "graham_note": "半年报预告与简单年化仅作景气参照，不抬高格雷厄姆归一化EPS/Appraised V",
    }


def compute_pe_metrics(
    price: float | None,
    shares_yi: float,
    h1_preview: dict[str, Any],
    scenarios: dict[str, dict[str, Any]],
    baseline: dict[str, Any] | None = None,
    market_cap_yi: float | None = None,
    quote_pe_ttm: float | None = None,
) -> dict[str, Any]:
    """按半年报预告重算 PE：简单年化、近似TTM、情景远期。"""
    b = baseline or load_baseline()
    if price is None:
        return {"available": False, "reason": "缺少现价"}
    mcap = market_cap_yi if market_cap_yi is not None else round(price * shares_yi, 2)

    def _pe(np_yi: float) -> float | None:
        if not np_yi or np_yi <= 0:
            return None
        return round(mcap / np_yi, 2)

    def _eps(np_yi: float) -> float:
        return round(np_yi / shares_yi, 3)

    out: dict[str, Any] = {
        "available": True,
        "price": price,
        "shares_yi": shares_yi,
        "market_cap_yi": mcap,
        "quote_pe_ttm": quote_pe_ttm,
        "method_notes": {
            "h1_annualized": "PE = 市值 / (H1归母净利 × 2)；假设下半年业绩不弱于上半年",
            "ttm_approx": "PE = 市值 / (上年H2净利 + 本年H1预告净利)",
            "forward_scenario": "PE = 市值 / 全年情景净利",
        },
    }

    if h1_preview.get("available"):
        low = float(h1_preview["net_profit_yi_low"])
        mid = float(h1_preview["net_profit_yi_mid"])
        high = float(h1_preview["net_profit_yi_high"])
        ann = {
            "low": {"net_profit_yi": low * 2, "eps": _eps(low * 2), "pe": _pe(low * 2)},
            "mid": {"net_profit_yi": mid * 2, "eps": _eps(mid * 2), "pe": _pe(mid * 2)},
            "high": {"net_profit_yi": high * 2, "eps": _eps(high * 2), "pe": _pe(high * 2)},
        }
        out["h1_annualized"] = ann
        out["primary_pe"] = ann["mid"]["pe"]
        out["primary_pe_label"] = "H1中枢简单年化PE"
        out["primary_eps"] = ann["mid"]["eps"]

        # 近似 TTM：2025全年 - 2025H1 + 2026H1
        annual = {row["period"]: row for row in b["financials"].get("annual", [])}
        quarterly = {row["period"]: row for row in b["financials"].get("quarterly", [])}
        fy_prev = annual.get("2025", {}).get("net_profit_yi")
        h1_prev = quarterly.get("2025H1", {}).get("net_profit_yi")
        if fy_prev is not None and h1_prev is not None:
            h2_prev = float(fy_prev) - float(h1_prev)
            ttm = {
                "h2_prev_yi": round(h2_prev, 2),
                "low": {"net_profit_yi": round(h2_prev + low, 2), "pe": _pe(h2_prev + low)},
                "mid": {"net_profit_yi": round(h2_prev + mid, 2), "pe": _pe(h2_prev + mid)},
                "high": {"net_profit_yi": round(h2_prev + high, 2), "pe": _pe(h2_prev + high)},
            }
            out["ttm_approx"] = ttm
        else:
            out["ttm_approx"] = {"available": False}
    else:
        out["h1_annualized"] = None
        out["primary_pe"] = None
        out["primary_pe_label"] = None
        out["ttm_approx"] = {"available": False}

    fwd = {}
    for key in ("bear", "base", "bull"):
        sc = scenarios[key]
        fwd[key] = {
            "label": sc["label"],
            "net_profit_yi": sc["net_profit_yi"],
            "eps": _eps(sc["net_profit_yi"]),
            "pe": _pe(sc["net_profit_yi"]),
        }
    out["forward_scenario"] = fwd
    return out


def build_valuation(
    price: float | None = None,
    offline_price: float | None = None,
    market_cap_yi: float | None = None,
    quote_pe_ttm: float | None = None,
) -> dict[str, Any]:
    baseline = load_baseline()
    shares = baseline["shares"]["total_shares_yi"]
    pe_bands = baseline["pe_bands"]
    scenarios = scenario_net_profits(baseline)
    fair_pe = (pe_bands["fair_min"] + pe_bands["fair_max"]) / 2

    scenario_views: dict[str, Any] = {}
    for key, sc in scenarios.items():
        bands = pe_price_bands(sc["net_profit_yi"], shares, pe_bands)
        view = {**sc, "bands": bands}
        if price is not None:
            view["zone"] = classify_zone(price, bands)
            view["margin_of_safety_pct"] = margin_of_safety(price, bands["fair_mid"])
        scenario_views[key] = view

    px = price if price is not None else offline_price
    graham = compute_graham(px, scenario_views, baseline)
    spread = compute_spread(baseline=baseline)
    h1_preview = summarize_h1_preview(baseline)
    pe_metrics = compute_pe_metrics(
        price=px,
        shares_yi=shares,
        h1_preview=h1_preview,
        scenarios=scenario_views,
        baseline=baseline,
        market_cap_yi=market_cap_yi,
        quote_pe_ttm=quote_pe_ttm,
    )

    result: dict[str, Any] = {
        "shares_yi": shares,
        "pe_bands": pe_bands,
        "scenarios": scenario_views,
        "h1_preview": h1_preview,
        "pe_metrics": pe_metrics,
        "consensus_ref": baseline.get("consensus_ref"),
        "capacity": baseline.get("capacity"),
        "financials": baseline.get("financials"),
        "spread": spread,
        "graham": graham,
        "price": px,
        "meta": baseline["meta"],
    }
    if px is not None:
        base_bands = scenario_views["base"]["bands"]
        result["primary_zone"] = classify_zone(px, base_bands)
        result["primary_mos_pct"] = margin_of_safety(px, base_bands["fair_mid"])
        result["implied_np_for_fair_mid_yi"] = implied_net_profit_for_fair_mid(px, shares, fair_pe)
        result["position_hint"] = position_hint(
            result["primary_zone"],
            spread.get("state", "中性"),
            baseline["position"],
            graham,
        )
    return result


def position_hint(
    zone: str,
    spread_state: str,
    position_cfg: dict[str, Any],
    graham: dict[str, Any],
) -> dict[str, Any]:
    status = graham.get("status", "UNKNOWN")
    # 仓位表以格雷厄姆状态为第一维
    table = {
        ("PASS", "走阔"): (70, 100),
        ("PASS", "中性"): (50, 80),
        ("PASS", "收窄"): (20, 40),
        ("HOLD", "走阔"): (20, 40),
        ("HOLD", "中性"): (10, 40),
        ("HOLD", "收窄"): (0, 25),
        ("FAIL", "走阔"): (0, 20),
        ("FAIL", "中性"): (0, 15),
        ("FAIL", "收窄"): (0, 10),
    }
    lo, hi = table.get((status, spread_state), (0, 20))
    # 未跌破 Graham Number 时，PASS 也不能加仓
    if status == "PASS" and graham.get("below_graham_number") is False:
        status_effective = "HOLD"
        lo, hi = table.get(("HOLD", spread_state), (10, 40))
        action = "未跌破格雷厄姆数字，禁止加仓"
    else:
        status_effective = status
        action = _graham_action(status, spread_state, bool(graham.get("can_buy")))

    return {
        "zone": zone,
        "spread_state": spread_state,
        "graham_status": status,
        "graham_status_effective": status_effective,
        "can_buy": bool(graham.get("can_buy")),
        "target_of_single_cap_pct_range": [lo, hi],
        "single_name_cap_pct": position_cfg.get("single_name_cap_pct", 20),
        "tranche_default": position_cfg.get("tranche_default", 4),
        "action": action,
        "buy_ceiling": graham.get("buy_ceiling"),
        "appraised_v": graham.get("appraised_v"),
        "actual_mos_pct": graham.get("actual_mos_pct"),
        "required_mos_pct": graham.get("required_mos_pct"),
    }


def _graham_action(status: str, spread_state: str, can_buy: bool) -> str:
    if can_buy and spread_state != "收窄":
        return "格雷厄姆 PASS：分批加仓"
    if can_buy and spread_state == "收窄":
        return "MOS 已满足但价差收窄：仅极严分批或等待"
    if status == "HOLD":
        return "未达买入折扣：持有观望，禁止加仓"
    if status == "FAIL":
        if spread_state == "收窄":
            return "高于保守价值且价差逆风：减仓/观望"
        return "高于保守内在价值：不加仓，评估减仓"
    return "观察"
