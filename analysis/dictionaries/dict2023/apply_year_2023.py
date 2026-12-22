#!/usr/bin/env python3
"""Apply dict2023 to every 2023 SiteH df20 block; per-atom coverage + gap.

Thin wrapper over ``analysis.dictionary_learning_limited_overlap.scan.year``
(GPU whitening/explain + OpenMP C pursuit). Extra arguments pass through,
e.g. ``--max-blocks 100`` or ``--gpus 0``.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from analysis.dictionary_learning_limited_overlap.scan import year  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(
        year.main(
            ["--dict", str(HERE), "--year", "2023", "--out", str(HERE / "scan_2023"), *sys.argv[1:]]
        )
    )
