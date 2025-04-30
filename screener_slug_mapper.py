"""
Screener Slug Mapper — EQUITY_L.csv edition
============================================
Reads EQUITY_L.csv (NSE listed companies) and maps each to a Screener slug
using the search API. Uses NSE SYMBOL as the primary query for speed,
falls back to company name.

Output: screener_slug_map.json + screener_slug_map.csv
"""

import csv
import json
import os
import re
import time
import concurrent.futures
import requests

# ── Configuration ──────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(SCRIPT_DIR, "EQUITY_L.csv")
OUTPUT_JSON = os.path.join(SCRIPT_DIR, "screener_slug_map.json")
OUTPUT_CSV = os.path.join(SCRIPT_DIR, "screener_slug_map.csv")
FAILED_LOG = os.path.join(SCRIPT_DIR, "screener_failed.log")

SEARCH_URL = "https://www.screener.in/api/company/search/"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36"
    ),
    "X-Requested-With": "XMLHttpRequest",
}
REQUEST_DELAY = 0.3  # seconds between API calls


# ── Helpers ────────────────────────────────────────────────────────────────────

def extract_slug(url: str) -> str | None:
    m = re.search(r"/company/([^/]+)/", url)
    return m.group(1) if m else None


def search_screener(session: requests.Session, query: str) -> dict | None:
    """Call Screener search API and return best match."""
    try:
        resp = session.get(
            SEARCH_URL,
            params={"q": query, "v": "3", "fts": "1"},
            headers=HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        results = resp.json()
    except Exception:
        return None

    if not results:
        return None

    # Prefer exact name match
    q_lower = query.strip().lower()
    best = None
    for item in results:
        if item.get("name", "").strip().lower() == q_lower:
            best = item
            break
    if not best:
        best = results[0]

    slug = extract_slug(best.get("url", ""))
    if not slug:
        return None

    return {
        "slug": slug,
        "url": f"https://www.screener.in/company/{slug}/",
        "matched_name": best.get("name", ""),
    }


def read_equity_csv(filepath: str) -> list[dict]:
    """Read EQUITY_L.csv and return list of {symbol, name}."""
    companies = []
    seen = set()
    with open(filepath, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f, skipinitialspace=True)
        for row in reader:
            sym = row.get("SYMBOL", "").strip()
            name = row.get("NAME OF COMPANY", "").strip()
            if sym and sym not in seen:
                seen.add(sym)
                companies.append({"symbol": sym, "name": name})
    return companies


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Screener Slug Mapper — EQUITY_L.csv")
    print("=" * 60)

    companies = read_equity_csv(INPUT_FILE)
    print(f"\nLoaded {len(companies)} unique companies from EQUITY_L.csv\n")

    session = requests.Session()
    slug_map: dict[str, dict] = {}
    failed: list[str] = []
    total = len(companies)

    for idx, comp in enumerate(companies, 1):
        sym = comp["symbol"]
        name = comp["name"]

        # Try symbol first (Screener slug is usually the NSE symbol)
        result = search_screener(session, sym)

        # If symbol didn't work, try full company name
        if not result and name:
            result = search_screener(session, name)
            time.sleep(REQUEST_DELAY)

        if result:
            slug_map[name] = {
                "symbol": sym,
                "slug": result["slug"],
                "url": result["url"],
                "matched_name": result["matched_name"],
            }
            status = "✓"
            extra = result["slug"]
        else:
            slug_map[name] = {
                "symbol": sym,
                "slug": None,
                "url": None,
                "matched_name": None,
            }
            failed.append(f"{sym} | {name}")
            status = "✗"
            extra = "No match"

        if idx % 25 == 0 or idx == total or idx <= 5:
            print(f"  [{idx}/{total}]  {sym:20s}  {status} {extra}")

        time.sleep(REQUEST_DELAY)

    # ── Save outputs ───────────────────────────────────────────────────────
    print(f"\n{'─' * 40}")

    # JSON
    json_out = {}
    for name, data in slug_map.items():
        json_out[name] = {
            "symbol": data["symbol"],
            "slug": data["slug"],
            "url": data["url"],
        }
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(json_out, f, indent=2, ensure_ascii=False)
    print(f"✓ JSON: {OUTPUT_JSON}")

    # CSV
    with open(OUTPUT_CSV, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["company_name", "nse_symbol", "screener_slug", "screener_url", "matched_name"])
        for name, data in slug_map.items():
            writer.writerow([
                name,
                data["symbol"],
                data["slug"] or "",
                data["url"] or "",
                data["matched_name"] or "",
            ])
    print(f"✓ CSV:  {OUTPUT_CSV}")

    # Failed log
    if failed:
        with open(FAILED_LOG, "w", encoding="utf-8") as f:
            for line in failed:
                f.write(line + "\n")
        print(f"✓ Failed: {FAILED_LOG}  ({len(failed)} entries)")

    # Summary
    matched = sum(1 for v in slug_map.values() if v["slug"] is not None)
    print(f"\n{'=' * 40}")
    print(f"  Total : {len(slug_map)}")
    print(f"  Match : {matched}")
    print(f"  Fail  : {len(failed)}")
    print(f"{'=' * 40}")


if __name__ == "__main__":
    main()
