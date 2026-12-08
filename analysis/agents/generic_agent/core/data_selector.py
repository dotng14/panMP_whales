"""Select train/test hours by mating-season year, counts, and energy gate."""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from analysis.agents.core.tools import REPO_ROOT

DEFAULT_SPANS_CSV = (
    REPO_ROOT
    / "analysis"
    / "dict_HMM"
    / "improve_scan_dictionary"
    / "selected_2023_spans.csv"
)

DEFAULT_ENERGY_CSV = (
    REPO_ROOT
    / "analysis"
    / "dict_HMM"
    / "find_songs"
    / "siteH_all_songs"
    / "energy_segments.csv"
)

DEFAULT_ENERGY_THRESHOLD = 0.15


@dataclass(frozen=True)
class Span:
    span_id: int
    wav_path: str
    file: str
    start_sec: float
    n_songs: int = 0
    song_sec_in_span: float = 0.0
    span_start_utc: str = ""
    mean_energy: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "span_id": self.span_id,
            "wav_path": self.wav_path,
            "file": self.file,
            "start_sec": self.start_sec,
            "n_songs": self.n_songs,
            "song_sec_in_span": self.song_sec_in_span,
            "span_start_utc": self.span_start_utc,
            "mean_energy": self.mean_energy,
        }


@dataclass
class DataSplit:
    season: str
    sample_size: int
    seed: int
    train: list[Span]
    test: list[Span]
    source_csv: str = ""
    dataset_id: str = ""
    year: int | None = None
    n_train: int | None = None
    n_test: int | None = None
    energy_threshold: float = DEFAULT_ENERGY_THRESHOLD
    window_start: str = ""
    window_end: str = ""

    def __post_init__(self) -> None:
        if not self.dataset_id:
            payload = json.dumps(
                {
                    "season": self.season,
                    "year": self.year,
                    "sample_size": self.sample_size,
                    "n_train": self.n_train,
                    "n_test": self.n_test,
                    "energy_threshold": self.energy_threshold,
                    "seed": self.seed,
                    "train": [s.span_id for s in self.train],
                    "test": [s.span_id for s in self.test],
                    "source": self.source_csv,
                },
                sort_keys=True,
            )
            self.dataset_id = hashlib.sha1(payload.encode()).hexdigest()[:12]

    def to_dict(self) -> dict[str, Any]:
        return {
            "season": self.season,
            "year": self.year,
            "sample_size": self.sample_size,
            "n_train": self.n_train,
            "n_test": self.n_test,
            "energy_threshold": self.energy_threshold,
            "seed": self.seed,
            "dataset_id": self.dataset_id,
            "source_csv": self.source_csv,
            "window_start": self.window_start,
            "window_end": self.window_end,
            "train": [s.to_dict() for s in self.train],
            "test": [s.to_dict() for s in self.test],
        }


def mating_season_window(year: int) -> tuple[date, date]:
    """October of previous year through end of May of ``year``."""
    y = int(year)
    return date(y - 1, 10, 1), date(y, 5, 31)


def _parse_span_date(span: Span) -> date | None:
    if span.span_start_utc:
        text = str(span.span_start_utc).strip().replace("Z", "+00:00")
        try:
            return datetime.fromisoformat(text).date()
        except ValueError:
            pass
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(text[:19], fmt).date()
            except ValueError:
                continue
    # Fallback: SOCAL stamps like _230102_ (YYMMDD) in file / path.
    blob = f"{span.file} {span.wav_path}"
    import re

    m = re.search(r"_(\d{2})(\d{2})(\d{2})_", blob)
    if not m:
        return None
    yy, mm, dd = (int(m.group(1)), int(m.group(2)), int(m.group(3)))
    year = 2000 + yy if yy < 70 else 1900 + yy
    try:
        return date(year, mm, dd)
    except ValueError:
        return None


def load_spans_csv(path: Path) -> list[Span]:
    path = Path(path)
    rows: list[Span] = []
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for i, row in enumerate(reader):
            span_id = int(row["span_id"]) if row.get("span_id") not in (None, "") else i
            mean_energy = None
            if row.get("mean_energy") not in (None, ""):
                mean_energy = float(row["mean_energy"])
            elif row.get("ratio") not in (None, ""):
                mean_energy = float(row["ratio"])
            rows.append(
                Span(
                    span_id=span_id,
                    wav_path=str(row.get("wav_path") or ""),
                    file=str(row.get("file") or ""),
                    start_sec=float(row.get("start_sec") or 0.0),
                    n_songs=int(float(row.get("n_songs") or 0)),
                    song_sec_in_span=float(row.get("song_sec_in_span") or 0.0),
                    span_start_utc=str(row.get("span_start_utc") or ""),
                    mean_energy=mean_energy,
                )
            )
    return rows


def filter_spans_by_season(spans: list[Span], season: str) -> list[Span]:
    """Keep spans whose file / UTC stamp looks like the given calendar year (e.g. ``2023``).

    Prefer :func:`filter_spans_by_mating_window` for the Oct→May contract.
    """
    season = str(season).strip()
    if not season:
        return list(spans)
    yy = season[-2:] if len(season) >= 4 else season
    kept: list[Span] = []
    for span in spans:
        blob = f"{span.file} {span.span_start_utc} {span.wav_path}"
        if season in blob or f"_{yy}" in blob:
            kept.append(span)
    return kept


def filter_spans_by_mating_window(spans: list[Span], year: int) -> list[Span]:
    """Keep spans whose date falls in Oct(year-1) … May(year)."""
    start, end = mating_season_window(int(year))
    kept: list[Span] = []
    for span in spans:
        d = _parse_span_date(span)
        if d is None:
            # If undated, keep only when calendar-year filter would (legacy spans).
            if str(year) in f"{span.file} {span.wav_path} {span.span_start_utc}":
                kept.append(span)
            continue
        if start <= d <= end:
            kept.append(span)
    return kept


def load_energy_means_by_file(
    energy_csv: Path,
    *,
    year: int | None = None,
) -> dict[str, float]:
    """Mean whitened 50–500 Hz energy fraction per filename from energy_segments.csv."""
    path = Path(energy_csv)
    if not path.is_file() or path.stat().st_size < 32:
        return {}
    means: dict[str, list[float]] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if year is not None and row.get("year") not in (None, ""):
                try:
                    if int(float(row["year"])) not in (int(year), int(year) - 1):
                        continue
                except ValueError:
                    pass
            name = str(row.get("filename") or row.get("file") or "").strip()
            if not name:
                continue
            try:
                ratio = float(row.get("ratio") or 0.0)
            except ValueError:
                continue
            means.setdefault(name, []).append(ratio)
    return {k: (sum(v) / len(v) if v else 0.0) for k, v in means.items()}


def attach_energy_means(spans: list[Span], energy_means: dict[str, float]) -> list[Span]:
    if not energy_means:
        return list(spans)
    out: list[Span] = []
    for span in spans:
        if span.mean_energy is not None:
            out.append(span)
            continue
        key = Path(span.file).name if span.file else Path(span.wav_path).name
        # energy_segments filename is often stem without .wav
        candidates = [
            key,
            Path(key).stem,
            Path(span.wav_path).name,
            Path(span.wav_path).stem,
        ]
        mean = None
        for c in candidates:
            if c in energy_means:
                mean = energy_means[c]
                break
            # fuzzy: any key that contains stem
            stem = Path(c).stem
            for ek, ev in energy_means.items():
                if stem and stem in ek:
                    mean = ev
                    break
            if mean is not None:
                break
        out.append(
            Span(
                span_id=span.span_id,
                wav_path=span.wav_path,
                file=span.file,
                start_sec=span.start_sec,
                n_songs=span.n_songs,
                song_sec_in_span=span.song_sec_in_span,
                span_start_utc=span.span_start_utc,
                mean_energy=mean,
            )
        )
    return out


def filter_spans_by_energy(
    spans: list[Span],
    energy_threshold: float,
    *,
    require_energy: bool = False,
) -> list[Span]:
    """Keep spans with mean_energy > threshold.

    Spans without energy are kept unless ``require_energy`` is True (so unit
    tests / span CSVs without energy columns still work).
    """
    thr = float(energy_threshold)
    kept: list[Span] = []
    for span in spans:
        if span.mean_energy is None:
            if not require_energy:
                kept.append(span)
            continue
        if span.mean_energy > thr:
            kept.append(span)
    return kept


def _deterministic_sample(pool: list[Span], n: int, seed: int) -> list[Span]:
    keyed = sorted(
        pool,
        key=lambda s: (hashlib.md5(f"{seed}:{s.span_id}".encode()).hexdigest(), s.span_id),
    )
    return keyed[: min(n, len(keyed))]


def select_train_test(
    *,
    season: str | None = None,
    year: int | str | None = None,
    sample_size: int | None = None,
    n_train: int | None = None,
    n_test: int | None = None,
    energy_threshold: float = DEFAULT_ENERGY_THRESHOLD,
    seed: int = 0,
    spans_csv: Path | None = None,
    energy_csv: Path | None = None,
    test_fraction: float = 0.3,
    spans: list[Span] | None = None,
    require_energy: bool = False,
    use_mating_window: bool = True,
) -> DataSplit:
    """Build a fixed train/test split for one agent run.

    Preferred inputs (Generic / dictionary-improvement plan):
      ``year``, ``n_train``, ``n_test``, ``energy_threshold`` (default 0.15).

    Legacy inputs still accepted: ``season`` (= year label), ``sample_size``
    with ``test_fraction`` split.
    """
    if year is None and season is not None:
        year = season
    if year is None:
        year = "2023"
    year_int = int(year)
    season_label = str(year_int)

    if n_train is None and n_test is None:
        if sample_size is None:
            sample_size = 10
        if sample_size < 1:
            raise ValueError("sample_size must be >= 1")
        if not 0.0 <= test_fraction < 1.0:
            raise ValueError("test_fraction must be in [0, 1)")
    else:
        n_train = int(n_train if n_train is not None else 0)
        n_test = int(n_test if n_test is not None else 0)
        if n_train < 0 or n_test < 0 or (n_train + n_test) < 1:
            raise ValueError("n_train + n_test must be >= 1")
        sample_size = n_train + n_test

    source = Path(spans_csv) if spans_csv is not None else DEFAULT_SPANS_CSV
    pool = list(spans) if spans is not None else load_spans_csv(source)

    win_start, win_end = mating_season_window(year_int)
    if use_mating_window:
        pool = filter_spans_by_mating_window(pool, year_int)
    else:
        pool = filter_spans_by_season(pool, season_label)

    energy_path = Path(energy_csv) if energy_csv is not None else DEFAULT_ENERGY_CSV
    energy_means = load_energy_means_by_file(energy_path, year=year_int)
    if energy_means:
        pool = attach_energy_means(pool, energy_means)
        pool = filter_spans_by_energy(
            pool, energy_threshold, require_energy=require_energy
        )
    elif require_energy:
        raise ValueError(f"No energy data found in {energy_path}")

    if not pool:
        raise ValueError(
            f"No spans found for year={year_int} window "
            f"{win_start.isoformat()}…{win_end.isoformat()} in {source}"
        )

    if n_train is not None and n_test is not None and (n_train > 0 or n_test > 0):
        need = n_train + n_test
        chosen = _deterministic_sample(pool, need, seed)
        if len(chosen) < need:
            # Undersized pool: assign as many as possible, prefer train.
            train = chosen[: min(n_train, len(chosen))]
            test = chosen[len(train) : len(train) + n_test]
            if not test and train:
                test = train[-1:]
            if not train and test:
                train = test[:1]
        else:
            train = chosen[:n_train]
            test = chosen[n_train : n_train + n_test]
    else:
        chosen = _deterministic_sample(pool, int(sample_size), seed)
        if len(chosen) == 1:
            train, test = chosen, chosen
        else:
            n_te = max(1, int(round(len(chosen) * test_fraction)))
            n_te = min(n_te, len(chosen) - 1)
            test = chosen[:n_te]
            train = chosen[n_te:]
        n_train = len(train)
        n_test = len(test)

    return DataSplit(
        season=season_label,
        year=year_int,
        sample_size=len(train) + len(test),
        n_train=len(train),
        n_test=len(test),
        energy_threshold=float(energy_threshold),
        seed=seed,
        train=train,
        test=test,
        source_csv=str(source),
        window_start=win_start.isoformat(),
        window_end=win_end.isoformat(),
    )
