# Malaysia Law Audit · Scope Lab and Traceable Reasoning film

Research demonstration based on public, pinned repository evidence at
`e3801a5ce8e3774a48989d9cfa9ecfaeb27427da`. It is neither a current-law
determination, legal advice, nor legal approval. No corpus, source PDFs,
raw browser recordings, rendered MP4 or soundtrack asset is included.

## Interactive showcase

Open [app/index.html](app/index.html) in a local browser. See
[app/README.md](app/README.md) for exact source evidence, reproducible local
checks and UI test scope. UI and retained evidence files are unchanged;
the interactive case replays pinned observed count vectors. It exposes exact
Lean theorem source and historical source-pinned CI; no live Lean kernel or
legal conclusion is claimed.

## Regenerate the film

The production source uses 13 actual browser-rendered UI states and measured
geometry under `states/` (no document scans or corpus) and continuous
editorial camera motion, pointer, kinetic headings and annotations from
`render_film.py`. Their image bytes match the capture receipts.
The raw Chrome recording provenance and finished video are retained
separately by the owner, not in public Git history; click receipts provide
the original recorded action sequence and media hashes, not video bytes.

Python 3, Pillow, NumPy, FFmpeg/libx264 and suitable system fonts; no fonts
bundled. The renderer prefers Space Grotesk, Inter and DM Mono, with
DejaVu alternatives. Render representative samples first before the 90s
1080p/30fps production build.

```sh
python3 -B render_film.py --sample
python3 -B render_film.py
# Optional parallel exact-frame-range build; tune WORKERS to available CPU/RAM
WORKERS=6 python3 -B parallel_render.py
```

Use `python3 server.py --port 4173` in this directory for the localhost-only
recording harness. Select Capture actual UI states to recapture the 13
browser UI states; the recorded click clips can also be regenerated with
the three segment buttons. The longer earlier prototype is
`capture-continuous.js`. Browser timing and font differences may affect
reproduced rasters and encoded output. The final film is an edited motion
production from actually clicked UI states, not an uninterrupted real-time
screen recording.

See [sound/README.md](sound/README.md) for the original music and sound-cue
generator, FFmpeg mastering and mux steps. The code uses no external audio
samples and adds no voiceover. Exact visual/final-video hash and technical
QA are recorded in `VIDEO-QA.json` and `sound/scored-film-receipt.json`.
A new build may not be byte-identical across tool versions. Original
rendered files remain out of Git history.
