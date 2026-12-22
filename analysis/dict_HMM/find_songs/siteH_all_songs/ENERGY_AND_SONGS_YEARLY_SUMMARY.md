# Site H 20-year sweep: energy fraction and song detections by year

Yearly summary of the Site H 10 kHz scan (2007–2026, 6,795 recordings). Per-year
daily panels are in [`energy_and_songs_by_year.md`](energy_and_songs_by_year.md);
the pipeline is described in [`ENERGY_AND_SONGS_PROCESS.md`](ENERGY_AND_SONGS_PROCESS.md).

**Energy fraction** is the whitened 50–500 Hz share of total energy, averaged over
10-minute segments. It is recomputed here from the per-minute files in
`/home/yfreund/whale_processing/12TB_results/` because the sweep's
`energy_segments.csv` is no longer on disk. **Above gate** is the share of
10-minute segments at or above 0.15, the threshold the sweep used to decide
whether to run song detection on a file. **Songs** are conforming detections from
`conforming_songs.csv` (margin and order-shuffle tests).

| year | recordings | mean energy fraction | segments above gate | songs | song hours |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2007 | 64 | 0.105 | 2% | 0 | 0.0 |
| 2008 | 203 | 0.120 | 9% | 9 | 3.0 |
| 2009 | 301 | 0.115 | 10% | 6 | 2.4 |
| 2010 | 370 | 0.107 | 8% | 14 | 5.8 |
| 2011 | 375 | 0.107 | 4% | 4 | 1.7 |
| 2012 | 218 | 0.117 | 8% | 6 | 1.2 |
| 2013 | 274 | 0.163 | 30% | 6 | 1.8 |
| 2014 | 414 | 0.116 | 7% | 18 | 6.2 |
| 2015 | 403 | 0.110 | 7% | 25 | 7.1 |
| 2016 | 263 | 0.101 | 3% | 1 | 0.4 |
| 2017 | 342 | 0.108 | 6% | 16 | 6.0 |
| 2018 | 403 | 0.168 | 30% | 32 | 11.7 |
| 2019 | 404 | 0.115 | 12% | 62 | 17.9 |
| 2020 | 408 | 0.123 | 16% | 103 | 26.3 |
| 2021 | 460 | 0.120 | 14% | 84 | 21.0 |
| 2022 | 404 | 0.138 | 23% | 359 | 88.6 |
| 2023 | 383 | 0.153 | 29% | 968 | 211.3 |
| 2024 | 406 | 0.126 | 18% | 225 | 54.7 |
| 2025 | 404 | 0.127 | 18% | 181 | 49.1 |
| 2026 | 294 | 0.157 | 32% | 427 | 107.6 |
| **total** | **6,793** | | | **2,546** | |

## Observations

- **Songs follow the season.** In every year detections fall between roughly
  November and April, the same months in which the energy fraction rises above
  the gate. From May to October the energy fraction sits near 0.10–0.15 and
  almost no songs are detected.
- **Detections rise sharply from 2022.** No year before 2019 has more than 32
  songs; 2019–2021 have 62–103; then 359 (2022) and 968 (2023). Yearly totals are
  not directly comparable without checking which months each deployment covered.
- **2013 is the exception.** It has one of the highest energy fractions (30% of
  segments above the gate) but only 6 songs, so high 50–500 Hz energy there did
  not correspond to detected song.
- **2026 is partial** (294 recordings so far) yet already has 427 songs, second
  only to 2023.
- Recording count is 6,793 with usable minute-energy files, against 6,795
  completed files in the scan manifest.

## Sources

- `/home/yfreund/whale_processing/12TB_results/*minute_energy.csv` — per-minute energy ratios
- [`conforming_songs.csv`](conforming_songs.csv) — conforming song detections
- [`energy_and_songs_by_year.md`](energy_and_songs_by_year.md) — daily panels per year
