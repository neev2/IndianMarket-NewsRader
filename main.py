import json
import sys
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fetcher import fetch_latest_news
from analyzer import analyze_news

IST = timezone(timedelta(hours=5, minutes=30))
OUT_FILE = Path(__file__).resolve().parent.parent / "docs" / "data" / "radar.json"


def load_existing() -> dict[str, dict]:
    if not OUT_FILE.exists():
        return {}
    try:
        with open(OUT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {item["id"]: item for item in data.get("items", []) if "id" in item}
    except Exception:
        return {}


def build_sector_matrix(items: list[dict]) -> list[dict]:
    agg = defaultdict(lambda: {"bullish": 0, "bearish": 0, "mixed": 0, "total": 0, "stocks": set(), "max_impact": 0})
    for it in items:
        score = int(it.get("impact_score", 5))
        for sec in it.get("sectors", []):
            name = sec.get("name", "BROAD MARKET").upper()
            d = sec.get("direction", "Mixed").lower()
            agg[name]["total"] += 1
            agg[name]["max_impact"] = max(agg[name]["max_impact"], score)
            if "bull" in d:
                agg[name]["bullish"] += 1
            elif "bear" in d:
                agg[name]["bearish"] += 1
            else:
                agg[name]["mixed"] += 1
            for st in it.get("stocks", [])[:4]:
                agg[name]["stocks"].add(st["symbol"])

    matrix = []
    for sec_name, v in agg.items():
        net = v["bullish"] - v["bearish"]
        bias = "Bullish" if net > 0 else ("Bearish" if net < 0 else "Mixed")
        matrix.append({
            "sector": sec_name,
            "total": v["total"],
            "bullish": v["bullish"],
            "bearish": v["bearish"],
            "mixed": v["mixed"],
            "net_score": net,
            "bias": bias,
            "max_impact": v["max_impact"],
            "top_stocks": sorted(v["stocks"])[:6],
        })
    matrix.sort(key=lambda x: (x["total"], abs(x["net_score"])), reverse=True)
    return matrix


def main():
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    existing = load_existing()

    print("[1/3] Fetching latest Indian market & regulatory feeds...")
    raw_items = fetch_latest_news(max_age_hours=72, max_items=35)
    new_items = [it for it in raw_items if it["id"] not in existing]
    print(f"      Fetched {len(raw_items)} high-signal items ({len(new_items)} new).")

    engine_used = "Cached"
    if new_items:
        print("[2/3] Running deep impact analysis...")
        analyzed_new, engine_used = analyze_news(new_items)
        for item in analyzed_new:
            existing[item["id"]] = item
    else:
        print("[2/3] No new items to analyze; refreshing metadata.")

    cutoff_iso = (datetime.now(IST) - timedelta(days=7)).isoformat()
    merged = [it for it in existing.values() if it.get("published_at", "") >= cutoff_iso]
    merged.sort(key=lambda x: (x.get("published_at", ""), x.get("impact_score", 0)), reverse=True)
    merged = merged[:80]

    now_ist = datetime.now(IST)
    output = {
        "meta": {
            "project": "India Market Radar",
            "updated_at": now_ist.isoformat(),
            "updated_ist": now_ist.strftime("%d %b %Y, %I:%M %p IST"),
            "engine": engine_used,
            "total_signals": len(merged),
            "high_impact_count": sum(1 for x in merged if int(x.get("impact_score", 0)) >= 7),
            "short_term_count": sum(1 for x in merged if "Short" in x.get("horizon", "")),
            "long_term_count": sum(1 for x in merged if "Long" in x.get("horizon", "")),
        },
        "sector_matrix": build_sector_matrix(merged),
        "items": merged,
    }

    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"[3/3] Wrote {len(merged)} signals to {OUT_FILE}")


if __name__ == "__main__":
    main()
