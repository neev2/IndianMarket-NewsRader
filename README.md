# India Market Radar

Automated, zero-API-key Indian stock market news intelligence platform.
Pulls live news from verified Indian financial media and official regulators (RBI, SEBI, PIB), performs deep short-term and long-term impact analysis, maps affected NSE sectors and stocks, and publishes an interactive dashboard on GitHub Pages.

## Features
- **Zero External API Keys Required:** Uses GitHub Actions' built-in `GITHUB_TOKEN` with GitHub Models (`openai/gpt-4o-mini`) + automatic local Indian Market Knowledge Graph fallback.
- **Full Catalyst Coverage:** Corporate earnings, order wins, M&A, block deals, RBI monetary policy, SEBI circulars, government policy/PLI/capex, commodities, and global macro.
- **Short-Term & Long-Term Views:** Separates tactical 1–15 day trading catalysts from multi-quarter structural shifts.
- **Direct TradingView Integration:** Click any NSE ticker badge on the dashboard to open its chart on TradingView.
- **Auto-Updated 4x Daily (IST):** Scheduled on trading days at 08:00 AM, 11:30 AM, 04:00 PM, and 08:00 PM IST.

## Quick Deploy on GitHub Pages
1. Upload all files (including `.github/workflows/radar.yml`) to a **public** GitHub repository.
2. Go to **Settings → Actions → General → Workflow permissions** → choose **Read and write permissions** → Save.
3. Go to **Settings → Pages → Build and deployment → Source** → choose **GitHub Actions**.
4. Go to **Actions → India Market Radar Pipeline & Deploy → Run workflow**.
5. Open your live site at `https://<your-username>.github.io/<your-repo-name>/`.

## Local Run
```bash
pip install -r requirements.txt
python src/main.py
python -m http.server 8000 -d docs
```
Then open `http://localhost:8000`.

*Disclaimer: For educational and market research purposes only. Not SEBI-registered investment advice.*
