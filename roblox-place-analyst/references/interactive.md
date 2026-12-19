# Interactive report

Use Python 3.10+ from the skill folder. Resolve paths from SKILL.md, including in Claude Code and Cursor. Keep files in a private work directory unless the user asks for publication. The HTML embeds the notes and optional PNG. Exclude private links, credentials, source code and unpublished material from shareable reports.

1. Research with the normal workflow. Use plain text in the user's language. For a quick comparison save roblox.py --batch output as UTF-8 JSON. For a full report write a curated JSON file following the example below. Avoid arbitrary fields. Only include public HTTPS links you checked.
2. Run `python scripts/report.py notes.json --out report.html`. Use a fresh output name. Add `--models models.json` for each roblox.py --models or match.py result. Add `--previews` to request thumbnail URLs from Roblox and `--cover illustration.png` for an original cover. The browser only requests Roblox images after Load previews. Store URLs remain usable when thumbnails expire. Refresh with --previews. Never claim a model was used from similarity alone.
3. Open and inspect the report. Compare the decisions, timing and tradeoffs. Check each observation against its own source. Include uncertainty and missing evidence. The first game is the focus for events, assets and the prototype. Raw batch input only compares metadata. To add an architecture and roadmap, supply ordered steps based on the proposed original implementation. Each step becomes one diagram node and one acceptance task. Include failure and reset behavior. Do not equate this sequence with recovered server logic.
4. Deliver the HTML with a short summary. Print / PDF includes every section. Clear filters before printing. Checked tasks reset on reload. Browser controls are English. When Python or HTML is unavailable, provide the Markdown report and state the limitation.

```json
{
  "title": "Station study",
  "subtitle": "How does a player choose a route?",
  "scope": "Creator description only",
  "games": [{"name":"Reference","source":"https://www.roblox.com/games/189707","choice":"Seek shelter","test":"Can players see the exit?"}],
  "events": [{"time":"Source","source":"https://www.roblox.com/games/189707","label":"Unknown","text":"Exact timing requires footage."}],
  "assets": [],
  "prototype": "Beacon run",
  "steps": [{"state":"Pickup","action":"Collect a battery","server":"Check distance and assign once","ui":"Mark holder","task":"Wire pickup","test":"Two touches produce one owner."}],
  "later": "Cosmetics"
}
```

Include assets as objects with id, name, creator, price, hasScripts, fit and optional preview. Use an integer ID and an HTTPS Roblox CDN preview. Use fit to explain visual differences, modifications and a fallback. Only supply hasScripts when metadata is available. Use a footer for check dates and coverage.
