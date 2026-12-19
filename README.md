![Roblox Place Analyst](media/banner.png)

[![Stars](https://img.shields.io/github/stars/donnkoe/roblox-place-analyst?style=flat)](https://github.com/donnkoe/roblox-place-analyst/stargazers) [![Release](https://img.shields.io/github/v/release/donnkoe/roblox-place-analyst)](https://github.com/donnkoe/roblox-place-analyst/releases/latest) [![Tests](https://github.com/donnkoe/roblox-place-analyst/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/donnkoe/roblox-place-analyst/actions/workflows/test.yml) [![MIT](https://img.shields.io/badge/license-MIT-158677)](LICENSE) [![Install via Skills CLI](https://img.shields.io/badge/install-skills_CLI-146c94)](#install) [![Release downloads](https://img.shields.io/github/downloads/donnkoe/roblox-place-analyst/total)](https://github.com/donnkoe/roblox-place-analyst/releases)

**Turn a public Roblox link into a first playtest.** Compare player choices, find Creator Store alternatives and plan an original prototype in Studio.

[Download the interactive Hideout report](https://github.com/donnkoe/roblox-place-analyst/releases/download/v0.6.0/Hideout.html) · [Install](#install) · [Русский](README.ru.md)

![Illustrated Hideout observations and a playtest question](media/hideout.gif)

**Can players find fuel before the marker appears?** Follow the timestamps from a standard Hideout run. Compare three games, load three Store previews and test a different rescue mechanic with two players. The illustration summarizes earlier observations. It is not game footage.

## Showcase

| Study | What to look for |
|---|---|
| [Hideout field notes](examples/hideout-v03.ru.md) | The sign is visible before the door opens. |
| [Four games](examples/four-games.ru.md) | Compare a resource decision, card placement, defense and farming. |
| [Beacon Run](examples/island.md) | Design a route choice around a changing tide. |
| [Offline inspection](media/demo.gif) | Count model references in a synthetic file. |

## Interactive reports · v0.6

Open the downloaded HTML in a browser with JavaScript enabled. The report works offline except for external links and optional Roblox thumbnails. Use Print / PDF for all sections. Checkboxes reset on reload. From the repository root with Python 3.10+ run

```sh
python roblox-place-analyst/scripts/report.py examples/hideout.json --cover media/pine-creek.png --out report.html
```

For live comparisons pass UTF-8 JSON from `roblox.py --batch` as input. For model cards append `--models models.json --previews` using output from `roblox.py --models`. Raw metadata alone cannot identify decisions. [Add sourced events and original design steps](roblox-place-analyst/references/interactive.md) to generate the system diagram and playtest roadmap.

### Agent setup

Use the install command below with `-a codex`, `-a claude-code` or `-a cursor`. The Skills CLI installation paths and Python helpers were tested on Windows. Full conversations in Claude Code and Cursor remain untested. Browser and Studio access depend on the host.

> **You** · “I like Natural Disaster Survival. I have a small island and no art budget. What should I build first?”
>
> **First test** · Give players a battery to deliver. Build a short pier and a longer ridge. Change the tide signal halfway to the fork. Do players switch routes before the pier floods?

| What you get | Example from the [island report](examples/island.md) |
|---|---|
| A sourced player journey | A hazard warning changes which route looks safe. The guide and its limits are linked. |
| A model shortlist | [Classic Trees Pack](https://create.roblox.com/store/asset/2031925980) is a possible replacement. The original pack remains unknown. |
| A Studio plan | The server owns the battery. Two simultaneous delivery requests should award one point. |
| A decision before investing in art | Test the warning with grey blocks. Move it earlier if players miss the turn. |

## Four games, one comparison · v0.4

[Russian field report](examples/four-games.ru.md) · [Test cases](tests/place_ids.json) · [Live results](examples/benchmark-v04.json) · [Verification workflow](roblox-place-analyst/references/verification.md)

From the repository root, try any of these commands. Batch and preview matching call Roblox. The evidence audit works offline. Matching uses Pillow from the optional video dependencies.

```sh
python -B roblox-place-analyst/scripts/roblox.py --batch 126585979330205 125039473548047 94217045453265 72297563441708
python -B roblox-place-analyst/scripts/match.py --image-id 138238208677416 --roi 0,48,237,157 --models tractor --free --no-scripts
python -B roblox-place-analyst/scripts/evidence.py roblox-place-analyst/examples/evidence.json
python -B tests/benchmark.py
```

- Compare up to 25 public game links or IDs with separate errors and evidence per input. The batch command preserves order and reuses duplicate requests.
- Rank model previews against a local crop or a public game image. Review silhouette and function before choosing. Color and layout alone ranked a billboard first for trading cards in our test.
- Audit original source counts and draw a Mermaid route from manually annotated video observations. Dotted edges show time order only.
- Ask for a read-only comparison with a selected project when the Roblox Studio connector is available.

The opt-in benchmark compares the expected root ID with the first eight search results for 20 titles. Both tested versions returned the expected first result for all 20 titles on December 18, 2026. This is a fixed retrieval sample. It cannot measure gameplay interpretation or original asset attribution. Live results may vary.

## Install

With Node.js and npx installed, run this in your project directory.

```sh
npx skills add donnkoe/roblox-place-analyst --skill roblox-place-analyst -a codex
```

For manual installation, copy the [roblox-place-analyst](roblox-place-analyst) directory into your project's `.agents/skills/` folder. Start a new Codex session. The core Roblox helper requires **Python 3.10+** and uses only the standard library. The agent can also research public pages without Python.

## Ask your agent

```text
$roblox-place-analyst https://www.roblox.com/games/189707/Natural-Disaster-Survival
```

A title also works. The agent answers in your language. Add constraints when they matter.

- “Compare the first five minutes of two games. Which loop can I test solo this weekend?”
- “Which packs are credited by the developer? Show free alternatives with no reported scripts.”
- “Here is my island screenshot. Where should players see the exit for the first time?”
- “Inspect my .rbxlx locally. Which assets repeat, and which branches contain scripts?”

Full reports separate **verified claims**, **inferences**, **similar assets** and **unknowns**. They connect the player journey to level layout, presentation, progression, server responsibilities and a playtest checklist.

## Public share links and video · v0.3

Paste a public Roblox **ExperienceDetails** link directly into the agent. The helper also accepts the full quoted link with `--place`. It discards tracking parameters and sends the share code only to Roblox. If the page provides no direct game redirect, it compares public title and description with the candidate universe and root IDs. Ambiguous results require a public game URL or a title. Do not use private invitations.

The video helper runs locally. Use a virtual environment with Python 3.10+ and a new output directory. Replace session.mp4 with your recording.

```sh
python -m pip install --only-binary=:all: -r roblox-place-analyst/requirements-video.txt
python -B roblox-place-analyst/scripts/video.py session.mp4 --out overview
python -B roblox-place-analyst/scripts/video.py session.mp4 --start 41.3 --end 41.62 --every-frame --out arrival
```

Open `changes.jpg` and the numbered contact sheets. The CSV gives one row per decoded frame in the interval, including presentation timestamps. Use `--roi x,y,width,height` to isolate the HUD and `--png` for full-resolution local frames. A complete visual review requires inspecting the sheets. For streaming video, the agent can use a supported player's frame controls and must state the actual coverage. [How to read the evidence](roblox-place-analyst/references/video.md) · [Hideout field test, in Russian](examples/hideout-v03.ru.md).

## Try it offline

From the repository root, no account, API key, Studio installation or agent required.

```sh
python -B roblox-place-analyst/scripts/roblox.py --inspect examples/island.rbxmx
```

Expect **5 instances · 1 ModuleScript · 2 unique asset IDs**. The [fixture](examples/island.rbxmx) is synthetic. Two mesh properties reference ID 101. An ID inside script text is ignored. The inspector reads XML up to 64 MiB, skips Luau source and makes no network requests. It reports class paths and common URL references. It cannot infer runtime behavior, reconstruct a map or parse binary place files.

## Public lookups

```sh
python -B roblox-place-analyst/scripts/roblox.py --search "Natural Disaster Survival"
python -B roblox-place-analyst/scripts/roblox.py --place 189707
python -B roblox-place-analyst/scripts/roblox.py --models "classic trees pack" --free --no-scripts
```

The helper prints JSON evidence. The agent writes the report. Online commands send the supplied title, public ID or model keywords to Roblox. Do not send private links. Web and video coverage depends on the agent's available tools. Roblox endpoints can change or rate-limit requests. Check `errors` for partial results and `unresolvedIds` for missing model details.

The filters check up to ten search results. They depend on Store metadata. Inspect scripts and dependencies in an isolated project before use. A matching mesh does not establish pack provenance. The tool never purchases, imports or executes models and cannot retrieve private scripts.

## Contribute

Install the optional video dependencies above to include video tests. Run `python -B -m unittest discover -s tests -v` for offline regression tests. Include a small synthetic example and expected behavior with parser fixes. For research issues, include a public URL and identify the claim that needs correction. Keep private maps, credentials and server codes out of issues.

[MIT](LICENSE) · Independent community project. Roblox and Creator Store assets retain their respective terms.
