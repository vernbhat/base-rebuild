# coc-rebuild

Rebuilds a [Goofy Goblins](https://goofygoblins.gg) design URL inside the Clash of Clans layout editor by driving your Android phone or emulator over ADB. Once built, tap **Save** and **Share → Copy link** in the game to get the real `link.clashofclans.com/...OpenLayout` link (Supercell layout links are server-side IDs, so they can't be generated offline).

> **Risk:** Supercell's terms of service do not allow automating the game. Use a test account or emulator first, at your own risk.

## What's improved

- **Fast extraction:** `gg_extract.py` uses bundled `defs.json` first (< 1s instead of scraping JS chunks on every run).
- **One-shot browser tray labeler:** `cocbot.py learn` auto-scrolls through the **entire** tray, deduplicates every unique icon (including mixed Wall/building levels), and opens a single web page to label them all at once.
- **Auto-scroll during build:** `cocbot.py run` automatically sweeps the tray left ↔ right and handles mixed-level stacks (e.g. Wall Lv17 `x6`, Lv18 `x19`, Lv19 `x319`, Lv20 `x6`) disappearing and shifting left.
- **Color + grayscale matching:** distinguishes similar-silhouette buildings (e.g. Gold vs Elixir Storage).
- **Fast tap mode for walls:** `wall_mode: "tap"` selects a wall stack once and sends batched taps in a single ADB shell round-trip (5–10× faster than individual drags).
- **Resume support (`state.json`):** press Ctrl-C or lose Wi-Fi ADB anytime, then run again to continue where you left off.
- **Grid skew check & nudge:** `preview` draws 44×44 grid lines and warns if calibrated corners are skewed.

## Quick start (phone already calibrated once)

```bash
# 1. Connect wireless ADB (or plug in via USB)
.venv/bin/python cocbot.py connect <IP>:<PORT>

# 2. Extract any Goofy Goblins base URL
.venv/bin/python cocbot.py extract https://goofygoblins.gg/base/e0XFnQvRv0

# 3. Verify calibration (open Village Edit Mode, fully zoomed out, landscape)
.venv/bin/python cocbot.py preview
# If corners are shifted slightly: .venv/bin/python cocbot.py nudge --dx 0 --dy 0
# If skew warning > 4px, re-calibrate: .venv/bin/python cocbot.py calibrate

# 4. Verify tray scrolling works cleanly
.venv/bin/python cocbot.py test-scroll

# 5. Auto-scroll tray & label all icons once in the browser
.venv/bin/python cocbot.py learn

# 6. Test placement gesture (drag first, then optional fast tap test)
.venv/bin/python cocbot.py test-drag 20 20
.venv/bin/python cocbot.py test-tap 20 20

# 7. Run the full build (supports resume via state.json)
.venv/bin/python cocbot.py run
# Fast mode once test-tap works: .venv/bin/python cocbot.py run --mode tap
# Start fresh on a new empty layout slot: .venv/bin/python cocbot.py run --reset
```

Add `--mock` to any command to test offline against the built-in fake game:
```bash
.venv/bin/python cocbot.py --mock run --mode drag
.venv/bin/python cocbot.py --mock run --mode tap
```

## Key `config.json` options

- `serial`: ADB device serial or `IP:PORT` (auto-updated by `connect`).
- `place_mode` / `wall_mode`: `"drag"` (safe default) or `"tap"` (fast batch mode once verified with `test-tap`).
- `wall_batch`: number of wall tiles per tap batch (default `10`).
- `drag.mode`: `"motionevent"` (default, Android 11+), `"swipe"`, or `"draganddrop"`.
- `drop_offset`: `[dx, dy]` pixel tweak if placed buildings consistently land shifted.
- `match_threshold`: default `0.78`. Lower slightly (e.g. `0.72`) if icons show as `?`.
- `color_weight`: default `0.55` (blends BGR color and grayscale similarity).
- `tray.scroll_slots` / `tray.scroll_ms`: controls horizontal tray swipe distance/speed.
- `orientation` (0–7): rotates/mirrors the layout if `preview` doesn't match Goofy Goblins.

## Files

- `gg_extract.py` — downloads a Goofy Goblins base into `layout.json`
- `cocbot.py` — main CLI builder (auto-scroll, color matching, drag/tap, resume)
- `device.py` — ADB wrapper + scrollable multi-level `MockGame`
- `label_ui.py` — local web UI for one-shot tray icon labeling
- `defs.json` — bundled building sizes and categories
- `config.json` — your device calibration & tuning
- `templates/` — learned tray icon crops (reused across all future bases)
- `state.json` — resume checkpoint for the active base
