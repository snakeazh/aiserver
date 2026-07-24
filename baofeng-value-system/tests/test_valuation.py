from src.valuation import build_valuation, compute_graham, scenario_net_profits, summarize_h1_preview
from src.paths import load_baseline


def test_scenario_profits_sane():
    sc = scenario_net_profits()
    # 已按 2026H1 预告 93–102 亿上修情景
    assert 120 < sc["bear"]["net_profit_yi"] < 155
    assert 160 < sc["base"]["net_profit_yi"] < 195
    assert 185 < sc["bull"]["net_profit_yi"] < 220


def test_h1_preview_93_102():
    h1 = summarize_h1_preview()
    assert h1["available"] is True
    assert h1["net_profit_yi_low"] == 93.0
    assert h1["net_profit_yi_high"] == 102.0
    assert h1["net_profit_yi_mid"] == 97.5
    assert h1["simple_annualized_mid_yi"] == 195.0


def test_h1_implied_pe():
    v = build_valuation(price=23.38, market_cap_yi=1714.54, quote_pe_ttm=13.64)
    pe = v["pe_metrics"]
    assert pe["available"] is True
    assert pe["primary_pe"] == 8.79  # 1714.54 / 195
    assert pe["h1_annualized"]["low"]["pe"] == 9.22
    assert pe["h1_annualized"]["high"]["pe"] == 8.4
    assert 10 < pe["ttm_approx"]["mid"]["pe"] < 12
    assert pe["forward_scenario"]["base"]["pe"] == round(1714.54 / 178.0, 2)


def test_price_bands_around_market():
    v = build_valuation(price=23.38)
    bands = v["scenarios"]["base"]["bands"]
    assert 20 < bands["cheap_max"] < 28
    assert 28 < bands["fair_mid"] < 36
    assert v["primary_zone"] in {"低估区", "合理区", "偏贵区", "泡沫区"}
    assert v["spread"]["available"] is True
    assert v["h1_preview"]["available"] is True


def test_graham_mos_gate_at_market():
    v = build_valuation(price=23.38)
    g = v["graham"]
    assert g["required_mos_pct"] == 33.3
    assert g["appraised_v"] == min(g["v_graham"], g["v_bear"])
    assert g["buy_ceiling"] == round(g["appraised_v"] * (1 - 0.333), 2)
    # 现价仍高于保守价值 → FAIL；半年报再强也不抬高归一化EPS
    assert g["status"] == "FAIL"
    assert g["can_buy"] is False
    assert v["position_hint"]["can_buy"] is False


def test_graham_pass_when_deep_discount():
    baseline = load_baseline()
    scenarios = scenario_net_profits(baseline)
    g = compute_graham(price=10.0, scenarios=scenarios, baseline=baseline)
    assert g["status"] == "PASS"
    assert g["actual_mos_pct"] >= g["required_mos_pct"] - 0.1
    assert g["can_buy"] is True


def test_graham_hold_between_ceiling_and_v():
    baseline = load_baseline()
    scenarios = scenario_net_profits(baseline)
    probe = compute_graham(price=None, scenarios=scenarios, baseline=baseline)
    mid = round((probe["buy_ceiling"] + probe["appraised_v"]) / 2, 2)
    g = compute_graham(price=mid, scenarios=scenarios, baseline=baseline)
    assert g["status"] == "HOLD"
    assert g["can_buy"] is False
