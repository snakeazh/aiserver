from __future__ import annotations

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


def build_valuation(price: float | None = None, offline_price: float | None = None) -> dict[str, Any]:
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
    result: dict[str, Any] = {
        "shares_yi": shares,
        "pe_bands": pe_bands,
        "scenarios": scenario_views,
        "consensus_ref": baseline.get("consensus_ref"),
        "capacity": baseline.get("capacity"),
        "financials": baseline.get("financials"),
        "spread": compute_spread(baseline=baseline),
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
            result["spread"].get("state", "中性"),
            baseline["position"],
        )
    return result


def position_hint(zone: str, spread_state: str, position_cfg: dict[str, Any]) -> dict[str, Any]:
    table = {
        ("低估区", "走阔"): (70, 100),
        ("低估区", "中性"): (40, 70),
        ("低估区", "收窄"): (20, 40),
        ("合理区", "走阔"): (40, 60),
        ("合理区", "中性"): (20, 50),
        ("合理区", "收窄"): (10, 30),
        ("偏贵区", "走阔"): (10, 25),
        ("偏贵区", "中性"): (0, 20),
        ("偏贵区", "收窄"): (0, 10),
        ("泡沫区", "走阔"): (0, 10),
        ("泡沫区", "中性"): (0, 5),
        ("泡沫区", "收窄"): (0, 0),
    }
    lo, hi = table.get((zone, spread_state), (0, 20))
    return {
        "zone": zone,
        "spread_state": spread_state,
        "target_of_single_cap_pct_range": [lo, hi],
        "single_name_cap_pct": position_cfg.get("single_name_cap_pct", 20),
        "tranche_default": position_cfg.get("tranche_default", 4),
        "action": _action(zone, spread_state),
    }


def _action(zone: str, spread_state: str) -> str:
    if spread_state == "收窄" and zone in {"偏贵区", "泡沫区"}:
        return "减仓/观望"
    if zone == "低估区" and spread_state != "收窄":
        return "分批加仓"
    if zone == "合理区":
        return "持有为主，细水加减"
    if zone in {"偏贵区", "泡沫区"}:
        return "只减不加或等待更好买点"
    if zone == "低估区" and spread_state == "收窄":
        return "放慢加仓，等待价差企稳"
    return "观察"
