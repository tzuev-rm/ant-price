# ant-price

Daily ANT close for the post dario-amodei-net-worth. The post's script reads
`docs/ant.json` and recomputes every figure marked with `data-dam` in the
browser: values, the close price, the close date, shares of the total.

This directory is meant to be pushed as its own **public** GitHub repository:
GitHub Pages serves the JSON with open CORS, and the blog page fetches it.

## Setup, once

1. Create a public repository, push the contents of this directory to it.
2. Settings > Secrets and variables > Actions: add `FINNHUB_TOKEN`.
3. Settings > Pages: deploy from branch `main`, folder `/docs`.
   The file is then at `https://<owner>.github.io/<repo>/ant.json`.
4. Actions > Update ANT close > Run workflow, to check the first run.
5. Put that URL into `var SRC = '';` in the post's script, then paste BLOCK 1
   into WordPress again.

## How it runs

- `.github/workflows/update.yml` runs at 22:30 UTC, Monday to Friday, after
  the New York close in summer and winter time.
- `fetch_ant.py` writes the close and its New York trading date. It commits
  nothing on holidays (the date does not move).
- Bad data fails the run and leaves the file as it was: a zero quote (unknown
  symbol), a date older than the stored one, a move above 50%. GitHub emails
  the repo owner about a failed run.
- If the JSON cannot be loaded, the post shows the figures baked into its HTML.

## Offline test

```
FINNHUB_QUOTE_FILE=quote.json python fetch_ant.py
```

with `quote.json` shaped like the Finnhub response: `{"c": 121.35, "t": 1797022800}`.
