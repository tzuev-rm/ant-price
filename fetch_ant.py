#!/usr/bin/env python3
"""Fetch the latest ANT close from Finnhub and write docs/ant.json.

Runs once per US trading day in GitHub Actions (.github/workflows/update.yml).
The blog post dario-amodei-net-worth reads docs/ant.json through GitHub Pages
and recomputes every price-dependent figure in the browser.

Standard library only. Token from the FINNHUB_TOKEN environment variable.
For an offline test, set FINNHUB_QUOTE_FILE to a JSON file shaped like the
Finnhub /quote response; no request is made then.

Exit codes: 0 written or unchanged, 1 bad data (file left as it was),
2 configuration or network error.
"""
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

SYMBOL = "ANT"
API = "https://finnhub.io/api/v1/quote?symbol={symbol}&token={token}"
OUT = pathlib.Path(__file__).resolve().parent / "docs" / "ant.json"
NY = ZoneInfo("America/New_York")

# A close more than 50% away from the last stored one is treated as bad data:
# the workflow fails and GitHub notifies the repo owner instead of publishing it.
MAX_JUMP = 0.5


def load_quote() -> dict:
    path = os.environ.get("FINNHUB_QUOTE_FILE")
    if path:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    token = os.environ.get("FINNHUB_TOKEN")
    if not token:
        sys.exit("FINNHUB_TOKEN is not set")
    url = API.format(symbol=SYMBOL, token=token)
    req = urllib.request.Request(url, headers={"User-Agent": "ant-price-fetcher"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.load(resp)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"Request failed: {exc}", file=sys.stderr)
        sys.exit(2)


def main() -> int:
    q = load_quote()
    close, ts = q.get("c"), q.get("t")
    # Finnhub returns zeros for a symbol it does not know.
    if not isinstance(close, (int, float)) or close <= 0 or not ts:
        print(f"No usable quote for {SYMBOL}: {q}", file=sys.stderr)
        return 1
    # The trading day in New York, so a run after midnight UTC keeps the right date.
    date = datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(NY).date().isoformat()
    close = round(float(close), 2)

    prev = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
    if prev:
        if date < prev["date"]:
            print(f"Quote date {date} is older than stored {prev['date']}", file=sys.stderr)
            return 1
        if date == prev["date"] and close == prev["close"]:
            print(f"Unchanged: {date} {close}")
            return 0
        jump = abs(close / prev["close"] - 1)
        if jump > MAX_JUMP:
            print(f"Close {close} is {jump:.0%} away from {prev['close']}, not written",
                  file=sys.stderr)
            return 1

    data = {
        "symbol": SYMBOL,
        "close": close,
        "date": date,
        "source": "Finnhub quote",
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Written: {date} {close}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
