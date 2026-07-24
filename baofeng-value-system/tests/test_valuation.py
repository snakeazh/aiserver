from src.valuation import build_valuation, scenario_net_profits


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
