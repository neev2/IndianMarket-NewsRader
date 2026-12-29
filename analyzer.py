import json
import os
import re
import time
from pathlib import Path
import requests

GITHUB_MODELS_URL = "https://models.github.ai/inference/chat/completions"
DEFAULT_MODEL = os.getenv("RADAR_MODEL", "openai/gpt-4o-mini")

KG_PATH = Path(__file__).resolve().parent.parent / "data" / "nse_knowledge_graph.json"
with open(KG_PATH, "r", encoding="utf-8") as f:
    KNOWLEDGE_GRAPH = json.load(f)

BULLISH_TERMS = [
    "surge", "jump", "rally", "profit rises", "profit jumps", "beats", "order win",
    "bagged", "approves", "approval", "investment", "expansion", "rate cut",
    "stimulus", "pli", "capex", "upgrade", "buyback", "rebound", "growth",
    "strong demand", "raises outlook", "f&o addition", "tariff hike", "easing",
]
BEARISH_TERMS = [
    "fall", "plunge", "crash", "selloff", "cyberattack", "resigns", "penalty",
    "ban", "warning letter", "form 483", "oai", "profit falls", "loss widens",
    "downgrade", "cut guidance", "rate hike", "windfall tax", "probe", "sebi bars",
    "default", "fraud", "supply disruption", "hormuz", "crude spikes", "dumping",
]
LONG_TERM_TERMS = [
    "policy", "pli", "capex", "cabinet", "structural", "acquisition", "merger",
    "demerger", "capacity expansion", "greenfield", "rbi circular", "sebi framework",
    "tariff", "multi-year", "fy27", "fy28", "fy30", "indigenisation", "regulation",
    "interest rate", "repo rate", "spectrum", "data center", "semiconductor",
]
SHORT_TERM_TERMS = [
    "q1", "q2", "q3", "q4", "results", "block deal", "qip", "f&o", "expiry",
    "resigns", "cyberattack", "upgrade", "downgrade", "buyback record date",
    "intraday", "crude", "usfda", "order win", "deal with", "stake sale",
]


def _build_sector_reference() -> str:
    lines = []
    for sec, data in KNOWLEDGE_GRAPH["sectors"].items():
        syms = ", ".join(s["symbol"] for s in data["stocks"])
        lines.append(f"- {sec}: {syms}")
    return "\n".join(lines)


SYSTEM_PROMPT = f"""You are a senior Indian equity research strategist covering NSE/BSE markets.
Analyze each news item and return ONLY a valid JSON object with key "items" containing an array matching the input IDs.

Valid NSE Sectors & Key Tickers (you may also include other valid NSE tickers if explicitly mentioned):
{_build_sector_reference()}

For EACH news item, output:
{{
  "id": "exact input id",
  "is_impactful": true/false (false ONLY if completely irrelevant to Indian equities/sectors),
  "category": "Government Policy" | "RBI / Monetary" | "SEBI / Regulatory" | "Corporate & Earnings" | "Sector & Commodity" | "Global Macro",
  "horizon": "Short-Term (1-15 Days)" | "Medium-Term (1-3 Months)" | "Long-Term (Structural)" | "Short & Long Term",
  "sentiment": "Bullish" | "Bearish" | "Mixed" | "Neutral",
  "impact_score": integer 1 to 10 (8-10 = major index/sector shock or major corporate catalyst; 5-7 = notable stock/sector catalyst; 1-4 = minor),
  "sectors": [
    {{"name": "NIFTY ...", "direction": "Bullish"|"Bearish"|"Mixed", "reason": "1 concise sentence"}}
  ],
  "stocks": [
    {{"symbol": "NSE_TICKER", "name": "Company Name", "tier": "Direct"|"Secondary", "direction": "Bullish"|"Bearish"|"Watch", "reason": "specific impact on earnings/margins/orderbook/sentiment"}}
  ],
  "deep_analysis": {{
    "summary": "2-sentence crisp institutional summary of what actually happened.",
    "transmission_mechanism": "How this news transmits into stock prices (e.g., gross margins, NIMs, order book visibility, valuation multiple, FII/DII flows, compliance cost).",
    "short_term_view": "Tactical 1-15 day trading/volatility implication (gap risk, sympathy moves, sector rotation).",
    "long_term_view": "Structural 6-24 month fundamental impact on earnings trajectory or moat.",
    "key_risks": "What could invalidate this thesis or key next trigger to track."
  }}
}}

Rules:
- Map ONLY genuine NSE tickers in uppercase (e.g. RELIANCE, HDFCBANK, HAL, SUNPHARMA). Do not invent tickers.
- Distinguish "Direct" stocks (named or directly impacted) vs "Secondary" stocks (peers, suppliers, or macro beneficiaries/losers).
- Be objective, analytical, and concrete. No fluff or investment advice.
"""


def _extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def analyze_batch_github_models(batch: list[dict], token: str) -> dict[str, dict]:
    payload_items = [
        {
            "id": x["id"],
            "source": x["source"],
            "default_category": x["default_category"],
            "published_ist": x["published_ist"],
            "title": x["title"],
            "summary": x["summary"],
        }
        for x in batch
    ]

    resp = requests.post(
        GITHUB_MODELS_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        },
        json={
            "model": DEFAULT_MODEL,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": json.dumps(payload_items, ensure_ascii=False)},
            ],
        },
        timeout=60,
    )
    resp.raise_for_status()
    content = resp.json()["choices"][0]["message"]["content"]
    parsed = _extract_json(content)
    return {item["id"]: item for item in parsed.get("items", []) if "id" in item}


def analyze_item_deterministic(item: dict) -> dict:
    """Zero-key local Knowledge Graph + Rule-Based Catalyst Analyzer."""
    blob = f"{item['title']} {item['summary']}".lower()

    matched_sectors = []
    matched_stocks = []
    seen_syms = set()

    for sec_name, sec_data in KNOWLEDGE_GRAPH["sectors"].items():
        kw_hits = [kw for kw in sec_data["keywords"] if kw in blob]
        direct_in_sec = []

        for st in sec_data["stocks"]:
            if any(alias in blob for alias in st["aliases"]):
                direct_in_sec.append(st)
                if st["symbol"] not in seen_syms:
                    seen_syms.add(st["symbol"])
                    matched_stocks.append({
                        "symbol": st["symbol"],
                        "name": st["name"],
                        "tier": "Direct",
                        "direction": "Watch",
                        "reason": f"Directly referenced in {item['source']} report.",
                    })

        if kw_hits or direct_in_sec:
            matched_sectors.append((len(kw_hits) + 2 * len(direct_in_sec), sec_name, kw_hits, sec_data["stocks"]))

    matched_sectors.sort(key=lambda x: x[0], reverse=True)
    top_sectors = matched_sectors[:3]

    for _, sec_name, kw_hits, sec_stocks in top_sectors[:2]:
        for st in sec_stocks[:3]:
            if st["symbol"] not in seen_syms and len(matched_stocks) < 6:
                seen_syms.add(st["symbol"])
                matched_stocks.append({
                    "symbol": st["symbol"],
                    "name": st["name"],
                    "tier": "Secondary",
                    "direction": "Watch",
                    "reason": f"Liquid bellwether in {sec_name} exposed to {', '.join(kw_hits[:2]) or 'sector flows'}.",
                })

    bull_hits = sum(1 for t in BULLISH_TERMS if t in blob)
    bear_hits = sum(1 for t in BEARISH_TERMS if t in blob)
    if bull_hits > bear_hits:
        sentiment = "Bullish"
    elif bear_hits > bull_hits:
        sentiment = "Bearish"
    elif bull_hits > 0 and bear_hits > 0:
        sentiment = "Mixed"
    else:
        sentiment = "Neutral"

    for st in matched_stocks:
        st["direction"] = sentiment if sentiment in ("Bullish", "Bearish") else "Watch"

    st_hits = sum(1 for t in SHORT_TERM_TERMS if t in blob)
    lt_hits = sum(1 for t in LONG_TERM_TERMS if t in blob)
    if st_hits > 0 and lt_hits > 0:
        horizon = "Short & Long Term"
    elif lt_hits > st_hits or item["default_category"] in ("Government Policy", "RBI / Monetary", "SEBI / Regulatory"):
        horizon = "Long-Term (Structural)"
    else:
        horizon = "Short-Term (1-15 Days)"

    score = 4 + min(3, len(top_sectors)) + min(2, bull_hits + bear_hits)
    if item["reliability"].startswith("Official"):
        score += 1
    impact_score = max(3, min(9, score))

    sector_objs = [
        {
            "name": sec_name,
            "direction": sentiment if sentiment in ("Bullish", "Bearish") else "Mixed",
            "reason": f"Triggered by keywords: {', '.join(kw_hits[:3]) if kw_hits else 'direct constituent news'}.",
        }
        for _, sec_name, kw_hits, _ in top_sectors
    ] or [{"name": "NIFTY 50 / BROAD MARKET", "direction": "Mixed", "reason": "Broad market or macro development."}]

    return {
        "id": item["id"],
        "is_impactful": True,
        "category": item["default_category"],
        "horizon": horizon,
        "sentiment": sentiment,
        "impact_score": impact_score,
        "sectors": sector_objs,
        "stocks": matched_stocks,
        "deep_analysis": {
            "summary": item["summary"] or item["title"],
            "transmission_mechanism": (
                f"Affects {', '.join(s['name'] for s in sector_objs)} via sentiment repricing, "
                f"earnings/margin expectations, and institutional positioning."
            ),
            "short_term_view": (
                f"{sentiment} short-term catalyst. Watch opening gap, volume expansion, and sympathy moves across listed peers."
            ),
            "long_term_view": (
                "Evaluate follow-through in upcoming quarterly numbers, management commentary, and regulatory notifications."
            ),
            "key_risks": "Headline reversal, broader Nifty 50 macro volatility, or already priced-in consensus expectations.",
        },
        "engine": "Knowledge-Graph Rule Engine",
    }


def analyze_news(items: list[dict]) -> tuple[list[dict], str]:
    token = os.getenv("GITHUB_TOKEN", "").strip()
    analyzed = []
    engine_used = "Knowledge-Graph Rule Engine"

    if token:
        batch_size = 5
        ai_results = {}
        ai_succeeded = False

        for i in range(0, len(items), batch_size):
            batch = items[i : i + batch_size]
            try:
                res = analyze_batch_github_models(batch, token)
                ai_results.update(res)
                ai_succeeded = True
                time.sleep(1.5)
            except Exception as e:
                print(f"[WARN] GitHub Models batch {i // batch_size + 1} fallback triggered: {e}")

        if ai_succeeded:
            engine_used = f"GitHub Models ({DEFAULT_MODEL})"

        for item in items:
            if item["id"] in ai_results:
                ai_data = ai_results[item["id"]]
                if not ai_data.get("is_impactful", True):
                    continue
                ai_data["engine"] = f"GitHub Models ({DEFAULT_MODEL})"
                analyzed.append({**item, **ai_data})
            else:
                analyzed.append({**item, **analyze_item_deterministic(item)})
    else:
        print("[INFO] No GITHUB_TOKEN detected. Running 100% Zero-Key Local Knowledge-Graph Engine.")
        for item in items:
            analyzed.append({**item, **analyze_item_deterministic(item)})

    return analyzed, engine_used
