# YouTube channel intelligence

Read-only local research for AI Web Auto. Private Studio extracts and generated reports belong under the ignored @downloads directory. Treat exports as confidential. The ScreenScape strategy is an analyst-authored baseline dated December 15, 2026. Future executions refresh the measurements, watchlist, ranking proxy, calculator and dashboard. They do not independently verify policy changes or rewrite the strategy.

## Run from this module directory

Use the project virtual environment with the root requirements, requests and Pillow. Put yt-dlp on PATH for public playlist metadata. The workbook uses Node and @oai/artifact-tool from the Codex runtime. Its node_modules junction is already configured on this machine. On machines without that dependency use --no-book. The JS smoke test also needs Playwright and Chrome.

```powershell
..\..\venv\Scripts\python.exe run.py https://www.youtube.com/@Screen-Scape --rebuild
..\..\venv\Scripts\python.exe run.py https://www.youtube.com/@Screen-Scape --hours 24 --peers 58
..\..\venv\Scripts\python.exe run.py https://www.youtube.com/@Viewscapes --depth 3 --peers 8 --query "landscape TV art" --no-book
```

- Accepts handles, custom paths, legacy user paths and channel IDs. Public channel identity must resolve. Other channels receive a measured inventory, audit, peer comparison, demand percentile by discovery query, outliers, scenarios and a dashboard. Their niche scores are not the ten-factor ScreenScape editorial scores. Supply repeated --query terms for better relevance. Generic results need human screening.
- Depth zero requests all listed uploads on Videos, Shorts and Live. A positive depth caps each tab. Compare recovered count against reported uploads. Inaccessible items stay missing. Public metadata and thumbnail reads use no owner cookies. Calls are paced, HTTP 429 stops the batch, error categories are in @downloads/errors.log. Respect site access limits. No video files are downloaded.
- Rerun an interrupted command to resume via per-URL cached measurements. --hours 0 requests fresh data. --rebuild uses the saved channel and peer set. Do not run multiple collections concurrently. Thumbnail samples are cached separately. Output is @downloads/runs/<channel ID>/<local time> with UTC observation fields. A rate requires two independently retrieved observations at least a day apart. --peers caps candidates before relevance screening. ScreenScape uses a curated cohort in sample.py unless custom queries are supplied.
- --studio 8767 explicitly enables the signed-in AI Web Auto extension on its configured WebSocket port. Use the owner's session only. The reader opens an isolated tab, verifies the requested channel path, reads English UI cards and closes only its own tab. It avoids general preflight repair and auto-dismissal on owner pages. The Studio adapter never handles passwords, cookies, OTPs or account switching. At a verification gate it stops. Previous private measurements retain their source dates. A missing metric is never an inferred zero.
- --chatgpt optionally asks the existing local ChatGPT bridge for a public-data critique. It requires the bridge health endpoint on 8767 and a connected extension. Use a separate AI Web Auto port if running both. Only channel URL and public counts enter the prompt. Never feed owner exports to the bridge. Its response is separate from fact tables. During this investigation the bridge was unavailable and analysis was performed in this ChatGPT session.
- The baseline 69 public entries, 36 selected channels, 15 modeled cases and five production briefs are validated by the commands below. A future snapshot will naturally differ. Read monitor.json and refresh-decisions.md before changing a plan. No scheduling or publishing is built in.

```powershell
..\..\venv\Scripts\python.exe ../module_kit.py check youtube-channel-intelligence
python test_research.py
python test_research.py <report-folder>
node dashboard.test.mjs <report-folder>/dashboard.html
```
The snapshot validation and browser assertions target the initial ScreenScape baseline. The dated playbook is kept separate from the observation cache. Rounding, query bias, optional Studio access and changing page layouts limit coverage.
