"""Sample disjoint 1-hour train/test spans from Site H conforming songs."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SONGS_CSV = (
    REPO_ROOT / "analysis" / "dict_HMM" / "find_songs" / "siteH_all_songs" / "conforming_songs.csv"
)

SPAN_SEC = 3600
WINDOW_SEC = 75
N_WINDOWS = SPAN_SEC // WINDOW_SEC  # 48


def resolve_wav(path_str: str) -> Path:
    p = Path(path_str)
    if p.exists():
        return p
    if path_str.startswith("/mnt/sda/"):
        alt = Path("/mnt/sdb/" + path_str[len("/mnt/sda/") :])
        if alt.exists():
            return alt
    if path_str.startswith("/mnt/sdb/"):
        alt = Path("/mnt/sda/" + path_str[len("/mnt/sdb/") :])
        if alt.exists():
            return alt
    raise FileNotFoundError(f"WAV not found: {path_str}")


def best_hour_for_file(
    starts: np.ndarray,
    ends: np.ndarray,
    dur: float,
    *,
    span_sec: float = SPAN_SEC,
) -> tuple[float, int, float]:
    """Return (best_start_sec, n_songs, song_sec_in_span) for one file."""
    if dur < span_sec:
        raise ValueError(f"file duration {dur} < span_sec {span_sec}")
    best_count = -1
    best_start = 0.0
    best_song_sec = 0.0
    for s0 in starts:
        t0 = max(0.0, min(float(s0) - 60.0, dur - span_sec))
        t1 = t0 + span_sec
        ov = np.maximum(0.0, np.minimum(ends, t1) - np.maximum(starts, t0))
        cnt = int(np.sum(ov > 0))
        tot_sec = float(np.sum(ov))
        if (cnt, tot_sec) > (best_count, best_song_sec):
            best_count = cnt
            best_start = t0
            best_song_sec = tot_sec
    return float(best_start), int(best_count), float(best_song_sec)


def mating_season_mask(dt: pd.Series, year: int) -> pd.Series:
    """True for timestamps in Oct(year-1) … May(year)."""
    y = int(year)
    start = pd.Timestamp(f"{y - 1}-10-01")
    end = pd.Timestamp(f"{y}-05-31 23:59:59")
    return (dt >= start) & (dt <= end)


def build_candidate_hours(
    songs_df: pd.DataFrame,
    *,
    year: int = 2022,
    span_sec: float = SPAN_SEC,
    wav_duration_sec: Callable[[str], float] | None = None,
    resolve: Callable[[str], Path] | None = None,
    use_mating_window: bool = True,
) -> pd.DataFrame:
    """One best ``span_sec`` window per WAV file in the season window.

    Default window is Oct(year-1) → May(year). Set ``use_mating_window=False``
    for calendar-year filtering (legacy simple_agent behavior).

    ``wav_duration_sec(wav_path)`` returns file duration in seconds. When omitted,
    uses ``resolve`` + ``spectro.wav_layout`` (live Site H path).
    """
    df = songs_df.copy()
    if "dt" not in df.columns:
        df["dt"] = pd.to_datetime(df["start_utc"])
    if use_mating_window:
        year_df = df[mating_season_mask(df["dt"], int(year))].copy()
    else:
        year_df = df[df["dt"].dt.year == int(year)].copy()
    if year_df.empty:
        raise ValueError(f"No conforming songs found for year={year}")

    resolve = resolve or resolve_wav
    if wav_duration_sec is None:

        def _dur(path_str: str) -> float:
            import sys

            find_songs = REPO_ROOT / "analysis" / "dict_HMM" / "find_songs"
            if str(find_songs) not in sys.path:
                sys.path.insert(0, str(find_songs))
            import spectro  # type: ignore

            real = resolve(path_str)
            _, rate, n_samples = spectro.wav_layout(real)
            return float(n_samples / rate)

        wav_duration_sec = _dur

    candidates: list[dict[str, Any]] = []
    for wav_path, grp in year_df.groupby("wav_path"):
        try:
            real_path = resolve(str(wav_path))
            dur = float(wav_duration_sec(str(wav_path)))
        except (FileNotFoundError, OSError, ValueError):
            continue
        if dur < span_sec:
            continue
        starts = grp["start_sec"].to_numpy(dtype=float)
        ends = grp["end_sec"].to_numpy(dtype=float)
        best_start, best_count, best_song_sec = best_hour_for_file(
            starts, ends, dur, span_sec=span_sec
        )
        first_row = grp.iloc[0]
        file_start_utc = pd.to_datetime(first_row["start_utc"]) - pd.to_timedelta(
            float(first_row["start_sec"]), unit="s"
        )
        span_utc = file_start_utc + pd.to_timedelta(best_start, unit="s")
        candidates.append(
            {
                "wav_path": str(real_path),
                "file": first_row["file"],
                "span_start_utc": span_utc,
                "start_sec": round(best_start, 2),
                "n_songs": best_count,
                "song_sec_in_span": round(best_song_sec, 1),
            }
        )

    if not candidates:
        raise ValueError(f"No usable {span_sec:.0f}s candidates for year={year}")
    return pd.DataFrame(candidates)


def split_train_test(
    candidates: pd.DataFrame,
    *,
    n_train: int = 10,
    n_test: int = 10,
    seed: int = 0,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Deterministic shuffle, take n_train+n_test, split into disjoint train/test."""
    need = n_train + n_test
    if len(candidates) < need:
        raise ValueError(
            f"Need at least {need} candidate hours, got {len(candidates)}"
        )
    rng = np.random.default_rng(seed)
    order = np.arange(len(candidates))
    rng.shuffle(order)
    picked = candidates.iloc[order[:need]].reset_index(drop=True)
    train = picked.iloc[:n_train].copy().reset_index(drop=True)
    test = picked.iloc[n_train:].copy().reset_index(drop=True)
    train["span_id"] = np.arange(len(train))
    test["span_id"] = np.arange(len(test))
    train["split"] = "train"
    test["split"] = "test"
    return train, test


def sample_train_test_hours(
    *,
    year: int = 2022,
    n_train: int = 10,
    n_test: int = 10,
    seed: int = 0,
    span_sec: float = SPAN_SEC,
    songs_csv: Path | None = None,
    songs_df: pd.DataFrame | None = None,
    wav_duration_sec: Callable[[str], float] | None = None,
    resolve: Callable[[str], Path] | None = None,
    use_mating_window: bool = True,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build candidate hours for ``year`` and return disjoint train/test DataFrames."""
    if songs_df is None:
        path = Path(songs_csv) if songs_csv is not None else DEFAULT_SONGS_CSV
        songs_df = pd.read_csv(path)
    candidates = build_candidate_hours(
        songs_df,
        year=year,
        span_sec=span_sec,
        wav_duration_sec=wav_duration_sec,
        resolve=resolve,
        use_mating_window=use_mating_window,
    )
    return split_train_test(candidates, n_train=n_train, n_test=n_test, seed=seed)


def write_hours_csv(df: pd.DataFrame, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    if "span_start_utc" in out.columns:
        out["span_start_utc"] = pd.to_datetime(out["span_start_utc"]).astype(str)
    out.to_csv(path, index=False)
