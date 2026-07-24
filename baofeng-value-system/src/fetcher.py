from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

import httpx

from .paths import load_baseline

TENCENT_QUOTE = "https://qt.gtimg.cn/q={market}{code}"
EM_QUOTE = (
    "https://push2.eastmoney.com/api/qt/stock/get"
    "?secid={secid}&fields=f43,f44,f45,f46,f47,f48,f50,f57,f58,f60,f116,f117,f162,f167,f168,f169,f170"
)
EM_FLOW = (
    "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
    "?lmt={limit}&klt=101&secid={secid}"
    "&fields1=f1,f2,f3,f7&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65"
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")


def fetch_tencent_quote(code: str = "600989", market: str = "sh") -> dict[str, Any]:
    url = TENCENT_QUOTE.format(market=market, code=code)
    with httpx.Client(timeout=12.0) as client:
        text = client.get(url).text
    # v_sh600989="1~名~代码~现价~昨收~..."
    m = re.search(r'="([^"]*)"', text)
    if not m:
        raise RuntimeError("腾讯行情解析失败")
    parts = m.group(1).split("~")
    if len(parts) < 45:
        raise RuntimeError(f"腾讯行情字段不足: {len(parts)}")
    price = float(parts[3] or 0)
    prev = float(parts[4] or 0)
    change_pct = float(parts[32] or 0) if parts[32] else (price / prev - 1) * 100 if prev else 0
    return {
        "source": "tencent",
        "name": parts[1],
        "code": parts[2],
        "price": price,
        "prev_close": prev,
        "open": float(parts[5] or 0),
        "volume_hands": float(parts[6] or 0),
        "high": float(parts[33] or 0),
        "low": float(parts[34] or 0),
        "amount_yi": float(parts[37] or 0) / 10000 if float(parts[37] or 0) > 10000 else float(parts[37] or 0),
        "turnover_pct": float(parts[38] or 0),
        "pe_ttm": float(parts[39] or 0) if parts[39] else None,
        "pb": float(parts[46] or 0) if len(parts) > 46 and parts[46] else None,
        "market_cap_yi": float(parts[45] or 0) if len(parts) > 45 and parts[45] else None,
        "change_pct": round(change_pct, 2),
        "fetched_at": _now_iso(),
        "raw_time": parts[30] if len(parts) > 30 else None,
    }


def fetch_eastmoney_quote(secid: str = "1.600989") -> dict[str, Any]:
    url = EM_QUOTE.format(secid=secid)
    with httpx.Client(timeout=12.0) as client:
        data = client.get(url).json()
    d = (data or {}).get("data") or {}
    # 东方财富价格字段通常 ×100
    def f(key: str, scale: float = 100.0) -> float | None:
        v = d.get(key)
        if v is None:
            return None
        return float(v) / scale

    price = f("f43")
    prev = f("f60")
    change_pct = f("f170", 100.0)
    return {
        "source": "eastmoney",
        "name": d.get("f58"),
        "code": d.get("f57"),
        "price": price,
        "prev_close": prev,
        "high": f("f44"),
        "low": f("f45"),
        "open": f("f46"),
        "volume": d.get("f47"),
        "amount": d.get("f48"),
        "turnover_pct": f("f168", 100.0),
        "pe_ttm": f("f162", 100.0),
        "pb": f("f167", 100.0),
        "market_cap_yi": (float(d["f116"]) / 1e8) if d.get("f116") is not None else None,
        "change_pct": change_pct,
        "fetched_at": _now_iso(),
    }


def fetch_money_flow(secid: str = "1.600989", limit: int = 15) -> list[dict[str, Any]]:
    url = EM_FLOW.format(secid=secid, limit=limit)
    with httpx.Client(timeout=12.0) as client:
        data = client.get(url).json()
    klines = ((data or {}).get("data") or {}).get("klines") or []
    rows: list[dict[str, Any]] = []
    for line in klines:
        p = line.split(",")
        if len(p) < 13:
            continue
        # date, main_net, small, mid, large, super, main%, small%, mid%, large%, super%, close, pct
        rows.append(
            {
                "date": p[0],
                "main_net": float(p[1]),
                "small_net": float(p[2]),
                "mid_net": float(p[3]),
                "large_net": float(p[4]),
                "super_net": float(p[5]),
                "main_pct": float(p[6]),
                "close": float(p[11]),
                "change_pct": float(p[12]),
            }
        )
    return rows


def summarize_flow(rows: list[dict[str, Any]], recent: int = 5) -> dict[str, Any]:
    if not rows:
        return {"available": False}
    last = rows[-1]
    window = rows[-recent:]
    cum = sum(r["main_net"] for r in window)
    return {
        "available": True,
        "latest_date": last["date"],
        "latest_main_net": last["main_net"],
        "latest_main_pct": last["main_pct"],
        "latest_close": last["close"],
        "latest_change_pct": last["change_pct"],
        f"main_net_{recent}d": cum,
        "streak_outflow": _streak(rows, outflow=True),
        "streak_inflow": _streak(rows, outflow=False),
        "series": rows,
    }


def _streak(rows: list[dict[str, Any]], outflow: bool) -> int:
    n = 0
    for r in reversed(rows):
        ok = r["main_net"] < 0 if outflow else r["main_net"] > 0
        if ok:
            n += 1
        else:
            break
    return n


def fetch_market_bundle(offline: bool = False) -> dict[str, Any]:
    baseline = load_baseline()
    meta = baseline["meta"]
    if offline:
        return {
            "offline": True,
            "quote": None,
            "flow": {"available": False},
            "fetched_at": _now_iso(),
            "meta": meta,
        }

    errors: list[str] = []
    quote: dict[str, Any] | None = None
    try:
        quote = fetch_tencent_quote(meta["code"], meta["market"].lower())
    except Exception as exc:  # noqa: BLE001
        errors.append(f"tencent: {exc}")
        try:
            quote = fetch_eastmoney_quote(meta["secid"])
        except Exception as exc2:  # noqa: BLE001
            errors.append(f"eastmoney: {exc2}")

    flow_summary: dict[str, Any]
    try:
        flow_summary = summarize_flow(fetch_money_flow(meta["secid"]))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"flow: {exc}")
        flow_summary = {"available": False}

    return {
        "offline": False,
        "quote": quote,
        "flow": flow_summary,
        "errors": errors,
        "fetched_at": _now_iso(),
        "meta": meta,
    }
