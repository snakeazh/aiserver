from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .fetcher import fetch_market_bundle
from .paths import ROOT, SPREAD_PATH, load_baseline, load_spread, save_json
from .valuation import build_valuation, compute_spread

WEB = ROOT / "web"

app = FastAPI(title="宝丰能源价值投资体系", version="0.1.0")


class SpreadUpdate(BaseModel):
    as_of: str
    pe_yuan_per_ton: float = Field(gt=0)
    pp_yuan_per_ton: float = Field(gt=0)
    coal_yuan_per_ton: float = Field(gt=0)
    source: str = "手工录入"
    notes: str = ""


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "name": "baofeng-value-system"}


@app.get("/api/baseline")
def api_baseline() -> dict:
    return load_baseline()


@app.get("/api/market")
def api_market(offline: bool = False) -> dict:
    return fetch_market_bundle(offline=offline)


@app.get("/api/valuation")
def api_valuation(offline: bool = False, price: float | None = None) -> dict:
    px = price
    market = None
    mcap = None
    quote_pe = None
    if px is None and not offline:
        market = fetch_market_bundle(offline=False)
        q = market.get("quote") or {}
        if q.get("price") is not None:
            px = float(q["price"])
        mcap = q.get("market_cap_yi")
        quote_pe = q.get("pe_ttm")
    valuation = build_valuation(
        price=px,
        offline_price=23.38 if offline and px is None else px,
        market_cap_yi=float(mcap) if mcap is not None else None,
        quote_pe_ttm=float(quote_pe) if quote_pe is not None else None,
    )
    return {"market": market, "valuation": valuation}


@app.get("/api/spread")
def api_spread() -> dict:
    return compute_spread()


@app.post("/api/spread")
def api_spread_update(body: SpreadUpdate) -> dict:
    payload = body.model_dump()
    save_json(SPREAD_PATH, payload)
    return compute_spread(spread=payload)


@app.get("/api/framework/{doc_id}")
def api_framework(doc_id: str) -> FileResponse:
    mapping = {
        "business": "01-business-model.md",
        "valuation": "02-valuation.md",
        "monitoring": "03-monitoring.md",
        "decision": "04-decision-framework.md",
    }
    if doc_id not in mapping:
        raise HTTPException(404, "unknown doc")
    path = ROOT / "framework" / mapping[doc_id]
    return FileResponse(path, media_type="text/markdown; charset=utf-8")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB / "index.html")


app.mount("/assets", StaticFiles(directory=str(WEB / "assets")), name="assets")
