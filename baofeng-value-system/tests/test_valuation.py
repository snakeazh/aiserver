from src.valuation import build_valuation, compute_graham, scenario_net_profits
from src.paths import load_baseline


def test_scenario_profits_sane():
    sc = scenario_net_profits()
    assert 90 < sc["bear"]["net_profit_yi"] < 140
    assert 130 < sc["base"]["net_profit_yi"] < 190
    assert 160 < sc["bull"]["net_profit_yi"] < 220


def test_price_bands_around_market():
    v = build_valuation(price=23.38)
    bands = v["scenarios"]["base"]["bands"]
    assert 18 < bands["cheap_max"] < 25
    assert 24 < bands["fair_mid"] < 32
    assert v["primary_zone"] in {"低估区", "合理区", "偏贵区", "泡沫区"}
    assert v["spread"]["available"] is True


def test_graham_mos_gate_at_market():
    v = build_valuation(price=23.38)
    g = v["graham"]
    assert g["required_mos_pct"] == 33.3
    assert g["appraised_v"] == min(g["v_graham"], g["v_bear"])
    assert g["buy_ceiling"] == round(g["appraised_v"] * (1 - 0.333), 2)
    # 现价高于保守价值 → FAIL，禁止加仓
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
