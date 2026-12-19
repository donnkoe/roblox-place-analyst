# Frame review

Choose the source the user specified. For a public place without a selected video, find a relevant playthrough, check the creator, game and update, and identify any edits. If the task is offline, work with the local recording only.

## Local file

Use the helper below. It reads the first video stream, never executes game scripts and needs no account. Use Python 3.10+ and install [optional dependencies](../requirements-video.txt) in a dedicated environment if missing. The helper also recognizes a per-user install at ~/.codex/roblox-place-analyst/pyXY for Python X.Y.

```sh
python -m pip install --only-binary=:all: -r requirements-video.txt
python -B scripts/video.py session.mp4 --out overview
python -B scripts/video.py session.mp4 --start 00:41.30 --end 00:41.62 --every-frame --out arrival
python -B scripts/video.py session.mp4 --start 41.3 --end 41.62 --roi 20,35,420,135 --png --every-frame --out hud
```

Use a new output directory each time, outside the skill. Choose the region from the user's actual video. Coordinates are x,y,width,height in encoded pixels, before player rotation or resizing. Supported local containers include MP4, MOV, M4V, AVI, MKV and WebM.

1. For a specified interval, start there. Otherwise scan the whole recording. The scanner decodes in display order from the beginning and includes timestamps in [start,end). Frame 0 is the first displayed image. Times are relative to its presentation timestamp. Never infer frame number from nominal frame rate. A missing summary indicates an incomplete run. Check warnings and window coverage.
2. Read summary.json and frames.csv. Each included frame has a global index, PTS, time base, seconds, brightness and mean absolute RGB change on a 96 × 54 sample. Changes can be caused by camera movement, compression, cuts or HUD changes. The first delta is zero by convention. A zero delta cannot establish identical pixels.
3. Inspect changes.jpg (first, last and up to ten high-change frames). Also sample quiet moments, different chapters, onboarding, failure and outcome. Long videos may need many sheets. For a full visual review use --every-frame and inspect **every** numbered page, in order, twelve tiles per page. For large recordings split into adjacent half-open windows and keep a coverage log. Estimate storage first. --png writes one native-resolution file per frame or crop. Use it for small text or to resolve near-identical frames.
4. For each important transition check the last frame before and the first after, plus the next stable state. Read timer labels, icons, units and status text together. Distinguish a flashing warning from a numeric threshold. Verify motion direction, pose, input cues and HUD response. Mark occlusion, cuts and missing observations. Confirm any audio claims separately. The scanner does not analyze audio.

## Hosted media

- For an attached video accessible to a video-understanding tool, use that tool's documented file workflow. Respect offline requests. Identify sampled timestamps and coverage. Do not pass an ordinary web URL as an attachment.
- For web-only video use the visible player. When available, pause and use its frame step controls (YouTube uses period and comma). Verify that the player time advances, the selected video is active, and the image has settled after a seek. Exclude ads, stale frames and buffering overlays. Recheck transitions backwards. Report player positions and measured step, not source frame IDs or exact engine timing. Review at least the opening, a middle action and outcome when available.
- If only a description or chapters are available, use them as navigation, never as visual proof. Do not download video to evade playback restrictions. If full coverage is requested but unsupported, explain the gap and request the accessible recording while continuing the rest.

## Evidence inside the report

Label each source and version. Report total decoded, interval, actually viewed ranges and gaps separately. For a sequence show time and index when known, visible before/after, interpretation, competing explanation and prototype test. Link to the public timestamp or local evidence sheet. A complete metric scan alone is not a full visual review. Never claim an exact input latency, animation asset ID or server implementation based only on video.
