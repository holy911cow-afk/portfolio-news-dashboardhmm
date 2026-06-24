# Portfolio News Dashboard — GDELT Version

This version uses GDELT instead of Marketaux as the main source. It does not need an API key.

## Why this version exists

Marketaux Free is useful but request-limited. This GDELT version is better for a small personal dashboard because it can fetch more candidate articles and filter them locally.

## Features

- No API key required
- One company selector to avoid loading all companies at once
- Direct Company News section
- Sector News / Events Affecting the Company section
- 3-12 articles per section
- Recency filters
- Source quality modes:
  - Strict finance sources
  - Recommended balance
  - Maximum coverage
- Relevance score and "Why relevant?" column
- Red relevance text
- Optional article-page meta summaries

## Files

- `app.py` — Streamlit app
- `requirements.txt` — Python dependencies
- `.streamlit/config.toml` — theme settings

## Deploy on Streamlit

1. Upload these files to your GitHub repository:
   - `app.py`
   - `requirements.txt`
   - `.streamlit/config.toml`
   - `README.md`
2. In Streamlit Community Cloud, redeploy your app.
3. No secrets/API key are required for this GDELT version.

## Recommended app settings

Start with:

- Source quality mode: Recommended balance
- Only show selected trusted sources: OFF
- Articles per section: 5
- Recency window: 2w or 1m
- GDELT sort: HybridRel
- Try to fetch real page summaries: ON

If you get too many weak results, switch "Only show selected trusted sources" ON.
If you get too few results, use "Maximum coverage" and a longer recency window.
