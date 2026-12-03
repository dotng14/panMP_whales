# Spectrogram loading (overview + tiles)

How the web viewer draws long hybrid recordings without a giant `panel.bin`
and without blanking while you scroll.

## Layers

1. **Overview (base canvas)** — `GET /api/jobs/{id}/panel` returns a slim
   `panel.bin`: a properly pooled/strided whitened spectrogram (at most
   `HYBRID_MAX_OVERVIEW_COLS` columns, default 16384). The frontend paints this
   immediately and **keeps it painted**. Scrolling never clears it.
2. **Full-res tiles (overlay)** — when the overview is coarser than ~0.25 s/col
   (typical for multi-hour files), `SpectrogramCanvas` requests
   `GET /api/jobs/{id}/spectrogram-slice?startSec=&endSec=` for ~75 s tiles
   (610 frames at 0.12288 s/col, 736 frequency rows). Tiles paint on a
   transparent overlay above the overview. Missing or failed tiles leave the
   overview visible through the gap.
3. **Disk cache** — each tile is stored as `output/spec_tiles/tile_{k}.u8`.
   First visit to a region may compute then sharpen; revisits read disk.
   Hybrid jobs pre-warm the first `HYBRID_PREWARM_TILES` (default 8) tiles in
   a background thread so the initial viewport is sharp sooner.

```text
┌─────────────────────────────────────────────┐
│  scroll / playhead prefetch (4–12 tiles)    │
├─────────────────────────────────────────────┤
│  hi-res overlay (cached / on-demand tiles)  │
├─────────────────────────────────────────────┤
│  base overview panel.bin (always present)   │
└─────────────────────────────────────────────┘
```

## What the user sees

| Moment | Pixels |
| --- | --- |
| Job just completed | Coarse overview; first tiles may already be pre-warmed |
| Scroll into a new region | Overview stays; tiles fill in as they arrive |
| Revisit same region | Tiles come from `spec_tiles/` (fast) |
| Zoomed out on a short file | Overview alone if it is already near full-res |

Song / theme / placement overlays map through `audioDurationSec` and overview
`timeCols`; they do not require the full-res magnitude.

## Hybrid vs GPL

- **Hybrid (10 kHz Site H + GPU detector):** overview from Python pooling; no
  web use of C `--save-spec`. Full-res via `spec_tiles` + `/spectrogram-slice`.
- **GPL `process_v4`:** single overview `panel.bin` capped by
  `GPL_MAX_DISPLAY_COLS`. Tile cache is hybrid-only in this cut.

Offline, `song_detector --save-spec PATH` remains available for debugging; the
web pipeline does not call it.

## Related code

- Backend: `backend/app/services/hybrid_song_service.py`
- Frontend overlay: `frontend/src/components/SpectrogramViewer/SpectrogramCanvas.tsx`
- Panel decode: `frontend/src/api/panel.ts`
- API flow: `backend/README.md` (View section)
