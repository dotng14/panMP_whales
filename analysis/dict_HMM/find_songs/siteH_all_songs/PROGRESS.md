# Site H hybrid detection — progress

**Updated:** 2026-11-29 16:40:55  
**Status:** done  
**Mode:** energy (CPU) → song only if any 600 s ratio ≥ 0.15

```
[··················································]   0.0%
```

| | |
|---|---:|
| Eligible 10 kHz wavs | 0 |
| Completed | 0 |
| Already done at resume | 0 |
| Done this session | 0 |
| Failed | 0 |
| Ineligible | 2473 |
| Song detector runs | 0 |
| Energy-only (song skipped) | 0 |
| Conforming songs so far | 2546 |
| Elapsed this session | 0.00 h |
| Mean s / file this session | — |
| ETA | … |
| Last file seconds | — |

**Current file**  
`—`

**Last completed**  
`—`

**Last error**  
`—`

## Outputs

- `conforming_songs.csv` — conforming songs (extractable spans)
- `energy_segments.csv` — 600 s whitened 50–500 Hz ratios (new files only)
- `manifest.csv` — per-file status (`ok_song` / `ok_energy_only` / `fail`)
- `placements/` — kept when a file yields conforming songs
- `done_stems.txt` — completed stems (song-only history + hybrid)

Reload this file in an editor to watch progress. Restarting `hybrid_run.py`
resumes from `done_stems.txt` and ignores those files.
