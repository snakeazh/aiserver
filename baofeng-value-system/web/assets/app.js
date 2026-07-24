const $ = (sel) => document.querySelector(sel);

function fmt(n, d = 2) {
  if (n === null || n === undefined || Number.isNaN(Number(n))) return "—";
  return Number(n).toLocaleString("zh-CN", { maximumFractionDigits: d, minimumFractionDigits: d });
}

function yiFlow(n) {
  if (n === null || n === undefined) return "—";
  return `${(n / 1e8).toFixed(2)} 亿`;
}

function pillClass(kind) {
  if (kind === "ok") return "pill ok";
  if (kind === "warn") return "pill warn";
  if (kind === "bad") return "pill bad";
  return "pill";
}

function setPill(el, text, kind) {
  el.textContent = text;
  el.className = pillClass(kind);
}

async function loadDoc(id) {
  const res = await fetch(`/api/framework/${id}`);
  $("#doc-view").textContent = await res.text();
}

function renderBands(baseBands) {
  const bar = $("#band-bar");
  bar.innerHTML = `
    <div class="band-seg cheap">低估 ≤<strong>${fmt(baseBands.cheap_max)}</strong></div>
    <div class="band-seg fair">合理 <strong>${fmt(baseBands.fair_min)}–${fmt(baseBands.fair_max)}</strong></div>
    <div class="band-seg rich">偏贵 ≤<strong>${fmt(baseBands.rich_max)}</strong></div>
    <div class="band-seg bubble">泡沫 &gt;<strong>${fmt(baseBands.rich_max)}</strong></div>
  `;
}

function renderGraham(g) {
  const bar = $("#graham-bar");
  bar.innerHTML = `
    <div class="band-seg cheap">买入上限 P*<strong>${fmt(g.buy_ceiling)}</strong></div>
    <div class="band-seg fair">Appraised V<strong>${fmt(g.appraised_v)}</strong></div>
    <div class="band-seg rich">Graham#<strong>${fmt(g.graham_number)}</strong></div>
    <div class="band-seg bubble">要求 MOS<strong>${fmt(g.required_mos_pct, 1)}%</strong></div>
  `;

  const body = $("#graham-body");
  const rows = [
    ["归一化 EPS", `${fmt(g.normalized_eps, 3)}（${(g.normalized_eps_periods || []).join("/")}）`],
    ["V_graham / V_bear", `${fmt(g.v_graham)} / ${fmt(g.v_bear)}（取较低为 V）`],
    ["实际 MOS", g.actual_mos_pct != null ? `${fmt(g.actual_mos_pct, 1)}%` : "—"],
    ["距买入上限", g.gap_to_buy_ceiling != null ? fmt(g.gap_to_buy_ceiling) : "—"],
    ["状态", g.status || "—"],
    ["可加仓", g.can_buy ? "是（PASS 且 ≤ Graham Number）" : "否"],
  ];
  body.innerHTML = rows
    .map(([k, val]) => `<tr><th style="width:42%">${k}</th><td class="num">${val}</td></tr>`)
    .join("");

  const status = g.status;
  let kind = "warn";
  let msg = g.rule || "";
  if (status === "PASS" && g.can_buy) {
    kind = "ok";
    msg = `PASS：现价低于买入上限 ${fmt(g.buy_ceiling)}，满足约 ${fmt(g.required_mos_pct, 1)}% 安全边际，可进入加仓清单。`;
  } else if (status === "PASS" && !g.can_buy) {
    kind = "warn";
    msg = `MOS 折扣已够，但现价高于 Graham Number ${fmt(g.graham_number)}，仍禁止加仓。`;
  } else if (status === "HOLD") {
    kind = "warn";
    msg = `HOLD：现价在买入上限与保守价值之间（P* ${fmt(g.buy_ceiling)} ~ V ${fmt(g.appraised_v)}），持有可留，禁止加仓。`;
  } else if (status === "FAIL") {
    kind = "bad";
    msg = `FAIL：现价高于保守内在价值 ${fmt(g.appraised_v)}（实际 MOS ${fmt(g.actual_mos_pct, 1)}%），不加仓并评估减仓。`;
  }
  $("#graham-hint").innerHTML = `<span class="${pillClass(kind)}" style="margin-right:0.5rem">${status || "—"}</span>${msg}`;
}

function renderH1Preview(h1, pe) {
  const el = $("#h1-hint");
  if (!h1?.available) {
    el.textContent = "暂无半年报预告数据";
    return;
  }
  let peLine = "";
  if (pe?.available && pe.h1_annualized) {
    const a = pe.h1_annualized;
    const t = pe.ttm_approx || {};
    peLine =
      `<div style="margin-top:0.45rem"><strong>新PE</strong> H1年化 低/中/高：` +
      `<span class="num">${fmt(a.low.pe, 2)} / ${fmt(a.mid.pe, 2)} / ${fmt(a.high.pe, 2)}</span>` +
      ` · 主口径 <strong>${fmt(pe.primary_pe, 2)}×</strong>` +
      (t.mid
        ? ` · 近似TTM ${fmt(t.low.pe, 2)} / ${fmt(t.mid.pe, 2)} / ${fmt(t.high.pe, 2)}`
        : "") +
      `</div>` +
      `<div class="meta-line">远期情景PE：悲观 ${fmt(pe.forward_scenario?.bear?.pe, 2)}× · 基准 ${fmt(pe.forward_scenario?.base?.pe, 2)}× · 乐观 ${fmt(pe.forward_scenario?.bull?.pe, 2)}×</div>`;
  }
  el.innerHTML =
    `<strong>2026H1预告</strong> 归母净利 <span class="num">${fmt(h1.net_profit_yi_low, 0)}–${fmt(h1.net_profit_yi_high, 0)}</span> 亿` +
    `（中枢 ${fmt(h1.net_profit_yi_mid, 1)}）· Q2约 ${fmt(h1.q2_net_profit_yi_low, 1)}–${fmt(h1.q2_net_profit_yi_high, 1)} 亿` +
    ` · 简单年化 ${fmt(h1.simple_annualized_mid_yi, 0)} 亿` +
    peLine +
    `<div class="meta-line" style="margin-top:0.35rem">${h1.graham_note}</div>`;
}

function renderScenarios(scenarios) {
  const body = $("#scenario-body");
  body.innerHTML = "";
  for (const key of ["bear", "base", "bull"]) {
    const sc = scenarios[key];
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${sc.label}</td>
      <td class="num">${fmt(sc.net_profit_yi, 1)}</td>
      <td class="num">${fmt(sc.bands.fair_mid)}</td>
      <td>${sc.zone || "—"}</td>
      <td class="num">${sc.margin_of_safety_pct != null ? sc.margin_of_safety_pct + "%" : "—"}</td>
    `;
    body.appendChild(tr);
  }
}

function renderFlow(flow) {
  const list = $("#flow-list");
  list.innerHTML = "";
  if (!flow?.available) {
    list.innerHTML = "<li><span>暂无资金流</span><span>—</span></li>";
    return;
  }
  const series = (flow.series || []).slice(-10).reverse();
  for (const row of series) {
    const li = document.createElement("li");
    const color = row.main_net >= 0 ? "var(--bad)" : "var(--ok)";
    li.innerHTML = `<span>${row.date} · ${row.change_pct.toFixed(2)}%</span><span style="color:${color}">${yiFlow(row.main_net)}</span>`;
    list.appendChild(li);
  }
}

function paintPriceSignal(quote) {
  if (!quote) {
    $("#price-signal").textContent = "离线";
    setPill($("#price-pill"), "无行情", "warn");
    return;
  }
  const chg = quote.change_pct ?? 0;
  $("#price-signal").textContent = `${chg >= 0 ? "+" : ""}${fmt(chg)}%`;
  $("#price-detail").textContent = `高 ${fmt(quote.high)} / 低 ${fmt(quote.low)} · 换手 ${fmt(quote.turnover_pct)}%`;
  if (chg <= -3) setPill($("#price-pill"), "急跌观察", "bad");
  else if (chg >= 3) setPill($("#price-pill"), "急涨观察", "warn");
  else setPill($("#price-pill"), "波动正常", "ok");
}

function paintFlowSignal(flow) {
  if (!flow?.available) {
    $("#flow-signal").textContent = "—";
    setPill($("#flow-pill"), "无数据", "warn");
    return;
  }
  $("#flow-signal").textContent = yiFlow(flow.latest_main_net);
  $("#flow-detail").textContent = `${flow.latest_date} · 近5日累计 ${yiFlow(flow.main_net_5d)} · 连流出 ${flow.streak_outflow} 日`;
  if (flow.latest_main_net < 0 && flow.streak_outflow >= 2) setPill($("#flow-pill"), "抛压未尽", "bad");
  else if (flow.latest_main_net > 0) setPill($("#flow-pill"), "回流", "ok");
  else setPill($("#flow-pill"), "分歧", "warn");
}

function paintSpread(spread) {
  if (!spread?.available) {
    $("#spread-signal").textContent = "未录入";
    setPill($("#spread-pill"), "待更新", "warn");
    $("#spread-detail").textContent = "请在右侧录入 PE/PP/煤价";
    return;
  }
  $("#spread-signal").textContent = spread.state;
  $("#spread-detail").textContent = `指数 ${fmt(spread.spread_index, 0)} · as_of ${spread.as_of || "—"}`;
  if (spread.state === "走阔") setPill($("#spread-pill"), "顺风", "ok");
  else if (spread.state === "收窄") setPill($("#spread-pill"), "逆风", "bad");
  else setPill($("#spread-pill"), "中性", "warn");

  const form = $("#spread-form");
  form.as_of.value = spread.as_of || "";
  form.pe_yuan_per_ton.value = spread.pe_yuan_per_ton ?? "";
  form.pp_yuan_per_ton.value = spread.pp_yuan_per_ton ?? "";
  form.coal_yuan_per_ton.value = spread.coal_yuan_per_ton ?? "";
  form.source.value = spread.source || "手工录入";
}

function paintValuation(payload) {
  const { market, valuation } = payload;
  const quote = market?.quote || null;
  const v = valuation;
  const g = v.graham || {};

  $("#fetched-at").textContent = `更新于 ${market?.fetched_at || new Date().toLocaleString()}`;
  $("#price").textContent = quote ? fmt(quote.price) : fmt(v.price);
  const chg = quote?.change_pct;
  const changeEl = $("#change");
  if (chg == null) {
    changeEl.textContent = "—";
    changeEl.className = "change flat";
  } else {
    changeEl.textContent = `${chg >= 0 ? "+" : ""}${fmt(chg)}%`;
    changeEl.className = `change ${chg > 0 ? "up" : chg < 0 ? "down" : "flat"}`;
  }
  $("#mcap").textContent = fmt(quote?.market_cap_yi ?? (v.price && v.shares_yi ? v.price * v.shares_yi : null), 0);
  $("#pe-quote").textContent = fmt(quote?.pe_ttm ?? v.pe_metrics?.quote_pe_ttm, 1);
  $("#pe").textContent = fmt(v.pe_metrics?.primary_pe, 2);
  $("#zone").textContent = g.status || "—";
  $("#mos").textContent = g.actual_mos_pct != null ? `${g.actual_mos_pct}%` : "—";

  paintPriceSignal(quote);
  paintFlowSignal(market?.flow);
  paintSpread(v.spread);
  renderGraham(g);
  renderH1Preview(v.h1_preview, v.pe_metrics);
  renderBands(v.scenarios.base.bands);
  renderScenarios(v.scenarios);
  renderFlow(market?.flow);

  const hint = v.position_hint;
  if (hint) {
    $("#position-hint").textContent =
      `${hint.action} · 格雷厄姆 ${hint.graham_status}` +
      ` · 相对单票上限建议 ${hint.target_of_single_cap_pct_range[0]}–${hint.target_of_single_cap_pct_range[1]}%` +
      `（单票上限 ${hint.single_name_cap_pct}%，默认分 ${hint.tranche_default} 笔）` +
      ` · P* ${fmt(hint.buy_ceiling)} / V ${fmt(hint.appraised_v)}`;
  }
}

async function refresh(offline = false) {
  const url = offline ? "/api/valuation?offline=true" : "/api/valuation";
  const res = await fetch(url);
  if (!res.ok) throw new Error("估值接口失败");
  const data = await res.json();
  if (!data.market) {
    data.market = { fetched_at: new Date().toLocaleString(), quote: null, flow: { available: false } };
  }
  paintValuation(data);
}

$("#btn-refresh").addEventListener("click", () => refresh(false).catch(alert));
$("#btn-offline").addEventListener("click", () => refresh(true).catch(alert));

$("#doc-tabs").addEventListener("click", (e) => {
  const btn = e.target.closest("button[data-doc]");
  if (!btn) return;
  for (const b of $("#doc-tabs").querySelectorAll("button")) b.classList.remove("active");
  btn.classList.add("active");
  loadDoc(btn.dataset.doc);
});

$("#spread-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = Object.fromEntries(fd.entries());
  body.pe_yuan_per_ton = Number(body.pe_yuan_per_ton);
  body.pp_yuan_per_ton = Number(body.pp_yuan_per_ton);
  body.coal_yuan_per_ton = Number(body.coal_yuan_per_ton);
  const res = await fetch("/api/spread", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) return alert("保存失败");
  await refresh(false);
});

loadDoc("valuation");
refresh(false).catch(() => refresh(true));
