"""Scan a fixed dictionary over a calendar year of df20 WAVs (GPU + OpenMP).

Pipeline per 1 h block (48 x 75 s windows, as in dictionary eval):

  reader thread(s)  raw int16 from disk (sequential per file)
  GPU worker(s)     whitening + all-motif explain maps, float64 (one+ per GPU)
  same worker       OpenMP C per-window masks/greedy, block merge (eps), tau

Placements are identical to ``learn._pursuit`` with the dictionary's knobs.
Coverage counts only placements that pass ``tau`` (as in dictionary eval).

Outputs under ``--out``:
  hours.jsonl          one record per block (resume key: ``hour_id``)
  parts/part_*.npz     all eps-accepted placements (``unexplained`` kept so tau
                       can be re-applied), with runner-up and diversity gaps
  aggregate.json, per_atom.json, SUMMARY.md

Example:
  python -m analysis.dictionary_learning_limited_overlap.scan.year \\
      --dict analysis/dictionaries/dict2023 --year 2023 \\
      --out analysis/dictionaries/dict2023/scan_2023
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import queue
import re
import sys
import threading
import time
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from analysis.dict_HMM.find_songs import spectro  # noqa: E402
from analysis.dictionary_learning_limited_overlap.learn import Motif  # noqa: E402
from analysis.dictionary_learning_limited_overlap.scan import native  # noqa: E402

N_ROWS = 736
WINDOW_SEC = 75
BLOCK_SEC = 3600
DEFAULT_WAV_GLOB = "/mnt/sdb/SiteH/*/*_df20/*_df20.x.wav"
WAV_TIME_RE = re.compile(r"_(\d{2})(\d{2})(\d{2})_(\d{2})(\d{2})(\d{2})_df20\.x\.wav$")
PART_RE = re.compile(r"part_(\d+)\.npz$")


@dataclass(frozen=True)
class Block:
    wav: str
    deployment: str
    start_sec: int
    n_windows: int
    utc_start: str
    hour_id: str
    data_offset: int


def load_dictionary(path: Path) -> tuple[list[Motif], dict]:
    """Motifs and summary from ``<dict>/dictionary`` (or the dictionary dir itself)."""
    root = path / "dictionary" if (path / "dictionary" / "summary.json").is_file() else path
    summary = json.loads((root / "summary.json").read_text())
    name = str(summary.get("name", root.parent.name))
    motifs: list[Motif] = []
    for row in summary["motifs"]:
        mid = int(row["motif_id"])
        data = np.load(root / "atoms" / f"template_{mid:03d}.npy")
        mean_p = root / "atoms" / f"mean_{mid:03d}.npy"
        motifs.append(
            Motif(
                motif_id=mid,
                data=data,
                window_id=name,
                t_start=0,
                mean=np.load(mean_p) if mean_p.exists() else None,
                frozen=bool(row.get("is_length_stats") or row.get("frozen")),
            )
        )
    return motifs, summary


def wav_start(path: Path) -> datetime | None:
    m = WAV_TIME_RE.search(path.name)
    if not m:
        return None
    yy, mo, dd, hh, mi, ss = (int(x) for x in m.groups())
    return datetime(2000 + yy, mo, dd, hh, mi, ss)


def enumerate_blocks(wav_globs: list[str], year: int | None, *, max_blocks: int | None = None) -> list[Block]:
    """1 h blocks (plus each file's trailing partial block) whose UTC start is in ``year``."""
    paths: set[Path] = set()
    for pattern in wav_globs:
        paths.update(Path(p) for p in glob.glob(pattern))
    files = []
    for p in paths:
        start = wav_start(p)
        if start is None:
            continue
        if year is not None and not (datetime(year - 1, 12, 1) <= start < datetime(year + 1, 1, 1)):
            continue
        files.append((start, p))
    files.sort()

    win_samples = WINDOW_SEC * spectro.SOURCE_RATE
    blocks: list[Block] = []
    for start, p in files:
        rate, offset, n_samples = spectro.wav_layout(p)
        if rate != spectro.SOURCE_RATE:
            print(f"skip {p}: {rate} Hz", flush=True)
            continue
        n_win_file = n_samples // win_samples
        per_block = BLOCK_SEC // WINDOW_SEC
        for first in range(0, n_win_file, per_block):
            n_win = min(per_block, n_win_file - first)
            start_sec = first * WINDOW_SEC
            utc = start + timedelta(seconds=start_sec)
            if year is not None and utc.year != year:
                continue
            blocks.append(
                Block(
                    wav=str(p),
                    deployment=p.parent.parent.name,
                    start_sec=start_sec,
                    n_windows=n_win,
                    utc_start=utc.strftime("%Y-%m-%d %H:%M:%S"),
                    hour_id=f"{p.name.removesuffix('.x.wav')}__{start_sec:06d}",
                    data_offset=offset,
                )
            )
            if max_blocks is not None and len(blocks) >= max_blocks:
                return blocks
    return blocks


def read_block(block: Block) -> np.ndarray:
    n = block.n_windows * WINDOW_SEC * spectro.SOURCE_RATE
    first = block.start_sec * spectro.SOURCE_RATE
    raw = np.fromfile(block.wav, dtype="<i2", count=n, offset=block.data_offset + 2 * first)
    if raw.size < n:
        raw = np.pad(raw, (0, n - raw.size))
    return raw


# --------------------------------------------------------------------------- pipeline


class _Stop(Exception):
    pass


def _reader(blocks, out_q: queue.Queue, stop: threading.Event, errors: list) -> None:
    try:
        for b in blocks:
            if stop.is_set():
                return
            raw = read_block(b)
            while not stop.is_set():
                try:
                    out_q.put((b, raw), timeout=0.5)
                    break
                except queue.Full:
                    continue
    except BaseException as exc:  # noqa: BLE001
        errors.append(exc)
        stop.set()


def _gpu_worker(
    device: int,
    motifs: list[Motif],
    layout: native.DictLayout,
    knobs: dict,
    in_q: queue.Queue,
    out_q: queue.Queue,
    stop: threading.Event,
    errors: list,
    shared: dict,
    lock: threading.Lock,
    omp_threads: int,
) -> None:
    try:
        import cupy as cp

        from analysis.dictionary_learning_limited_overlap.scan import gpu

        with cp.cuda.Device(device):
            with lock:
                key = ("models", device)
                if key not in shared:
                    whitener = gpu.GpuWhitener(N_ROWS, WINDOW_SEC * spectro.SOURCE_RATE)
                    err = whitener.resample.check_against_scipy()
                    if err > 1e-12:
                        raise RuntimeError(f"GPU resampler differs from scipy (rel {err:.2e})")
                    explainer = gpu.GpuExplainer(motifs, n_time=whitener.n_frames)
                    shared[key] = (whitener, explainer)
                whitener, explainer = shared[key]
            stream = cp.cuda.Stream(non_blocking=True)
            with stream:
                while not stop.is_set():
                    try:
                        item = in_q.get(timeout=0.5)
                    except queue.Empty:
                        continue
                    if item is None:
                        return
                    block, raw = item
                    t0 = time.time()
                    x = cp.asarray(raw).astype(cp.float64) / 32768.0
                    x = x.reshape(block.n_windows, -1)
                    spec = whitener(x)
                    frac, expl = explainer(spec)
                    frac_h = cp.asnumpy(frac)
                    expl_h = cp.asnumpy(expl)
                    del x, spec, frac, expl
                    t_gpu = time.time() - t0
                    rec, arrays = _pursue_block(block, frac_h, expl_h, layout, knobs, omp_threads)
                    rec["gpu_sec"] = round(t_gpu, 4)
                    rec["device"] = device
                    out_q.put((rec, arrays))
    except BaseException as exc:  # noqa: BLE001
        errors.append(exc)
        stop.set()


def _pursue_block(block: Block, frac, expl, layout: native.DictLayout, knobs: dict, omp_threads: int):
    picks = native.scan_windows(
        frac, expl, layout,
        gap=knobs["gap"], tau_bg=knobs["tau_bg"], runner_shift=knobs["runner_shift"],
        n_threads=omp_threads,
    )
    idx = native.merge_block(picks, eps=knobs["eps"])
    unexplained = 1.0 - picks.score[idx]
    keep = unexplained <= knobs["tau"]
    motif = picks.motif[idx]
    widths = layout.widths[motif]
    n_bins_total = int(block.n_windows * frac.shape[2])
    covered = int(widths[keep].sum())
    counts = np.bincount(motif[keep], minlength=layout.widths.size)
    rec = {
        **{k: v for k, v in asdict(block).items() if k != "data_offset"},
        "n_bins_total": n_bins_total,
        "n_bins_covered": covered,
        "coverage": covered / n_bins_total if n_bins_total else 0.0,
        "n_placements": int(keep.sum()),
        "n_placements_before_tau": int(idx.size),
        "n_by_motif": {str(int(layout.motif_ids[i])): int(c) for i, c in enumerate(counts) if c},
    }
    arrays = {
        "window": picks.window[idx].astype(np.int16),
        "motif_id": layout.motif_ids[motif].astype(np.int16),
        "t_start": picks.start[idx].astype(np.int16),
        "unexplained": unexplained.astype(np.float32),
        "gap": picks.gap[idx].astype(np.float32),
        "div": picks.div[idx].astype(np.float32),
    }
    return rec, arrays


class _Sink:
    """Buffers block results; writes an npz part, then appends hours.jsonl."""

    def __init__(self, out_dir: Path, flush_every: int):
        self.out_dir = out_dir
        self.parts = out_dir / "parts"
        self.parts.mkdir(parents=True, exist_ok=True)
        self.hours_path = out_dir / "hours.jsonl"
        self.flush_every = flush_every
        used = [int(m.group(1)) for p in self.parts.iterdir() if (m := PART_RE.match(p.name))]
        self.next_part = max(used, default=-1) + 1
        self.recs: list[dict] = []
        self.arrays: list[dict] = []

    def add(self, rec: dict, arrays: dict) -> None:
        self.recs.append(rec)
        self.arrays.append(arrays)
        if len(self.recs) >= self.flush_every:
            self.flush()

    def flush(self) -> None:
        if not self.recs:
            return
        hour_ids = np.array([r["hour_id"] for r in self.recs])
        cat = {k: np.concatenate([a[k] for a in self.arrays]) for k in self.arrays[0]}
        cat["hour_index"] = np.concatenate(
            [np.full(a["window"].size, i, dtype=np.int32) for i, a in enumerate(self.arrays)]
        )
        name = f"part_{self.next_part:05d}"
        tmp = self.parts / f"{name}.tmp.npz"
        np.savez(tmp, hour_ids=hour_ids, **cat)
        os.replace(tmp, self.parts / f"{name}.npz")
        with self.hours_path.open("a") as f:
            for r in self.recs:
                f.write(json.dumps({**r, "part": name}) + "\n")
        self.next_part += 1
        self.recs.clear()
        self.arrays.clear()


def read_hours(out_dir: Path) -> dict[str, dict]:
    path = out_dir / "hours.jsonl"
    by_id: dict[str, dict] = {}
    if path.is_file():
        for line in path.read_text().splitlines():
            if line.strip():
                rec = json.loads(line)
                by_id[rec["hour_id"]] = rec
    return by_id


def run(
    blocks: list[Block],
    motifs: list[Motif],
    knobs: dict,
    out_dir: Path,
    *,
    devices: list[int],
    workers_per_gpu: int,
    readers: int,
    prefetch: int,
    flush_every: int,
    omp_threads: int,
) -> None:
    layout = native.DictLayout.from_motifs(motifs)
    sink = _Sink(out_dir, flush_every)
    raw_q: queue.Queue = queue.Queue(maxsize=prefetch)
    res_q: queue.Queue = queue.Queue()
    stop = threading.Event()
    errors: list[BaseException] = []
    shared: dict = {}
    lock = threading.Lock()

    by_file: dict[str, list[Block]] = defaultdict(list)
    for b in blocks:
        by_file[b.wav].append(b)
    files = list(by_file)
    reader_lists = [[b for f in files[i::readers] for b in by_file[f]] for i in range(readers)]
    reader_threads = [
        threading.Thread(target=_reader, args=(lst, raw_q, stop, errors), daemon=True)
        for lst in reader_lists
    ]
    gpu_threads = [
        threading.Thread(
            target=_gpu_worker,
            args=(d, motifs, layout, knobs, raw_q, res_q, stop, errors, shared, lock, omp_threads),
            daemon=True,
        )
        for d in devices
        for _ in range(workers_per_gpu)
    ]
    for t in reader_threads + gpu_threads:
        t.start()

    t0 = time.time()
    done = 0
    n_bins = n_cov = 0
    try:
        while done < len(blocks):
            if errors:
                raise errors[0]
            try:
                rec, arrays = res_q.get(timeout=1.0)
            except queue.Empty:
                if not any(t.is_alive() for t in gpu_threads):
                    raise RuntimeError("all GPU workers exited early") from (errors[0] if errors else None)
                continue
            sink.add(rec, arrays)
            done += 1
            n_bins += rec["n_bins_total"]
            n_cov += rec["n_bins_covered"]
            if done % 50 == 0 or done == len(blocks):
                el = time.time() - t0
                rate = done / el
                print(
                    f"[{done}/{len(blocks)}] {rate:.2f} blocks/s  eta {(len(blocks) - done) / rate / 60:.1f} min  "
                    f"cov so far {n_cov / max(1, n_bins):.4f}  last {rec['utc_start']} "
                    f"(gpu {rec['gpu_sec']:.2f}s dev {rec['device']})  rawq {raw_q.qsize()}",
                    flush=True,
                )
    finally:
        stop.set()
        sink.flush()
        for _ in gpu_threads:
            try:
                raw_q.put_nowait(None)
            except queue.Full:
                pass


# --------------------------------------------------------------------------- aggregate


def load_placements(out_dir: Path, hours: dict[str, dict]) -> dict[str, np.ndarray]:
    """Placements of recorded hours, taking each hour from the part its record names."""
    want: dict[str, set[str]] = defaultdict(set)
    for hid, rec in hours.items():
        want[rec["part"]].add(hid)
    cols: dict[str, list[np.ndarray]] = defaultdict(list)
    for part, hids in sorted(want.items()):
        with np.load(out_dir / "parts" / f"{part}.npz") as z:
            ids = z["hour_ids"]
            ok = np.array([h in hids for h in ids])
            sel = ok[z["hour_index"]]
            for k in ("window", "motif_id", "t_start", "unexplained", "gap", "div"):
                cols[k].append(z[k][sel])
            cols["hour_id"].append(ids[z["hour_index"][sel]])
    return {k: np.concatenate(v) if v else np.zeros(0) for k, v in cols.items()}


def aggregate(out_dir: Path, motifs: list[Motif], knobs: dict) -> dict:
    hours = read_hours(out_dir)
    pl = load_placements(out_dir, hours)
    keep = pl["unexplained"] <= knobs["tau"] if pl["unexplained"].size else np.zeros(0, bool)
    n_bins_total = sum(h["n_bins_total"] for h in hours.values())
    n_bins_covered = sum(h["n_bins_covered"] for h in hours.values())

    def med(a):
        a = a[np.isfinite(a)]
        return float(np.median(a)) if a.size else None

    per_atom = []
    for m in motifs:
        sel = keep & (pl["motif_id"] == m.motif_id)
        n = int(sel.sum())
        per_atom.append(
            {
                "motif_id": m.motif_id,
                "width": m.width,
                "is_length_stats": bool(m.is_length_stats),
                "n_placements": n,
                "coverage": n * m.width / n_bins_total if n_bins_total else 0.0,
                "median_gap": med(pl["gap"][sel].astype(np.float64)),
                "median_diversity_gap": med(pl["div"][sel].astype(np.float64)),
                "median_unexplained": med(pl["unexplained"][sel].astype(np.float64)),
            }
        )
    learned = sorted((r for r in per_atom if not r["is_length_stats"]), key=lambda r: -r["coverage"])

    def group(key):
        acc: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
        for h in hours.values():
            g = acc[key(h)]
            g[0] += 1
            g[1] += h["n_windows"]
            g[2] += h["n_bins_total"]
            g[3] += h["n_bins_covered"]
        return [
            {"key": k, "n_blocks": v[0], "hours": v[1] * WINDOW_SEC / 3600, "coverage": v[3] / v[2] if v[2] else 0.0}
            for k, v in sorted(acc.items())
        ]

    learned_sel = keep & np.isin(pl["motif_id"], [m.motif_id for m in motifs if not m.is_length_stats])
    return {
        "n_blocks": len(hours),
        "audio_hours": sum(h["n_windows"] for h in hours.values()) * WINDOW_SEC / 3600,
        "n_bins_total": n_bins_total,
        "n_bins_covered": n_bins_covered,
        "coverage": n_bins_covered / n_bins_total if n_bins_total else 0.0,
        "n_placements": int(keep.sum()),
        "n_placements_before_tau": int(pl["unexplained"].size),
        "median_gap_learned": med(pl["gap"][learned_sel].astype(np.float64)),
        "median_diversity_gap_learned": med(pl["div"][learned_sel].astype(np.float64)),
        "utc_first": min((h["utc_start"] for h in hours.values()), default=None),
        "utc_last": max((h["utc_start"] for h in hours.values()), default=None),
        "by_month": group(lambda h: h["utc_start"][:7]),
        "by_deployment": group(lambda h: h["deployment"]),
        "per_atom": per_atom,
        "learned_by_coverage": learned,
    }


def write_summary(agg: dict, out_dir: Path, *, title: str, knobs: dict) -> None:
    def f4(x):
        return "—" if x is None else f"{x:.4f}"

    lines = [
        f"# {title}",
        "",
        "Pursuit identical to `learn._pursuit` with the dictionary's knobs (GPU float64 explain, "
        "OpenMP C per-window greedy). Coverage counts placements with `unexplained <= tau`.",
        "",
        "## Overall",
        "",
        "| field | value |",
        "| --- | ---: |",
        f"| blocks (≤1 h) | {agg['n_blocks']} |",
        f"| audio hours | {agg['audio_hours']:.1f} |",
        f"| coverage | **{agg['coverage']:.4f}** |",
        f"| placements (after tau / before) | {agg['n_placements']} / {agg['n_placements_before_tau']} |",
        f"| median gap, learned | {f4(agg['median_gap_learned'])} |",
        f"| median diversity gap, learned | {f4(agg['median_diversity_gap_learned'])} |",
        f"| first / last block (UTC) | {agg['utc_first']} / {agg['utc_last']} |",
        f"| gap / tau_bg / k / eps / tau | `{knobs['gap']}` / `{knobs['tau_bg']}` / `{knobs['k']}` / "
        f"`{knobs['eps']}` / `{knobs['tau']}` |",
        "",
        "Atom coverage = placements × width / total bins. Gap = winner − best other atom within "
        f"±{knobs['runner_shift']} columns; diversity gap = vs other learned atoms only.",
        "",
        "## Learned atoms",
        "",
        "| atom | width | placements | coverage | median gap | median diversity gap | median unexplained |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in agg["learned_by_coverage"]:
        lines.append(
            f"| {r['motif_id']} | {r['width']} | {r['n_placements']} | {r['coverage']:.4f} | "
            f"{f4(r['median_gap'])} | {f4(r['median_diversity_gap'])} | {f4(r['median_unexplained'])} |"
        )
    for name, key in (("Deployment", "by_deployment"), ("Month", "by_month")):
        lines += ["", f"## By {name.lower()}", "", f"| {name.lower()} | audio hours | coverage |", "| --- | ---: | ---: |"]
        lines += [f"| {g['key']} | {g['hours']:.1f} | {g['coverage']:.4f} |" for g in agg[key]]
    (out_dir / "SUMMARY.md").write_text("\n".join(lines) + "\n")


# --------------------------------------------------------------------------- CLI


def _default_devices() -> list[int]:
    try:
        import cupy as cp

        return list(range(cp.cuda.runtime.getDeviceCount()))
    except Exception:  # noqa: BLE001
        return []


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dict", type=Path, required=True, help="dictionary dir (with dictionary/summary.json)")
    p.add_argument("--year", type=int, default=None, help="keep blocks whose UTC start is in this year")
    p.add_argument("--wav-glob", action="append", default=None, help=f"repeatable (default {DEFAULT_WAV_GLOB})")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--max-blocks", type=int, default=None, help="smoke-test cap")
    p.add_argument("--gpus", type=str, default=None, help="comma list of device ids (default: all)")
    p.add_argument("--workers-per-gpu", type=int, default=2)
    p.add_argument("--readers", type=int, default=1, help="disk reader threads (1 suits a single HDD)")
    p.add_argument("--prefetch", type=int, default=12, help="raw blocks buffered in RAM")
    p.add_argument("--flush-every", type=int, default=64)
    p.add_argument("--omp-threads", type=int, default=4, help="OpenMP threads per C pursuit call")
    p.add_argument("--aggregate-only", action="store_true")
    for k in ("gap", "tau_bg", "eps", "tau"):
        p.add_argument(f"--{k.replace('_', '-')}", type=float, default=None, help="override dictionary knob")
    p.add_argument("--runner-shift", type=int, default=None)
    args = p.parse_args(argv)

    motifs, summary = load_dictionary(args.dict)
    dk = summary.get("knobs", {})
    knobs = {
        "k": int(dk.get("k", 1)),
        "eps": float(dk.get("eps", 0.01)),
        "tau": float(dk.get("tau", 0.7)),
        "gap": float(dk.get("gap", 0.05)),
        "tau_bg": float(dk.get("tau_bg", -0.12)),
        "runner_shift": int(dk.get("runner_shift", 3)),
    }
    for k in ("gap", "tau_bg", "eps", "tau", "runner_shift"):
        if getattr(args, k) is not None:
            knobs[k] = type(knobs[k])(getattr(args, k))
    if knobs["k"] != 1:
        raise SystemExit(f"scan supports k=1 only (dictionary has k={knobs['k']})")
    if not bool(dk.get("normalize_patches", True)):
        raise SystemExit("scan supports normalize_patches=True only")

    out_dir: Path = args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    name = str(summary.get("name", args.dict.name))
    blocks = enumerate_blocks(args.wav_glob or [DEFAULT_WAV_GLOB], args.year, max_blocks=args.max_blocks)
    meta = {"dictionary": str(args.dict.resolve()), "name": name, "year": args.year,
            "wav_globs": args.wav_glob or [DEFAULT_WAV_GLOB], "knobs": knobs, "n_blocks": len(blocks)}
    meta_path = out_dir / "scan.json"
    if meta_path.is_file():
        old = json.loads(meta_path.read_text())
        if old.get("knobs") != knobs or old.get("dictionary") != meta["dictionary"]:
            raise SystemExit(f"{out_dir} holds a scan with different dictionary/knobs; use a new --out")
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")

    if not args.aggregate_only:
        done = read_hours(out_dir)
        todo = [b for b in blocks if b.hour_id not in done]
        devices = [int(x) for x in args.gpus.split(",")] if args.gpus else _default_devices()
        if not devices:
            raise SystemExit("no CUDA devices")
        print(
            f"{name}: blocks={len(blocks)} done={len(done)} todo={len(todo)} gpus={devices} "
            f"workers/gpu={args.workers_per_gpu} readers={args.readers} knobs={knobs}",
            flush=True,
        )
        t0 = time.time()
        if todo:
            run(todo, motifs, knobs, out_dir, devices=devices, workers_per_gpu=args.workers_per_gpu,
                readers=args.readers, prefetch=args.prefetch, flush_every=args.flush_every,
                omp_threads=args.omp_threads)
        print(f"scan wall {time.time() - t0:.1f}s", flush=True)

    have = read_hours(out_dir)
    missing = sum(1 for b in blocks if b.hour_id not in have)
    agg = aggregate(out_dir, motifs, knobs)
    agg["n_blocks_missing"] = missing
    (out_dir / "aggregate.json").write_text(json.dumps(agg, indent=2) + "\n")
    (out_dir / "per_atom.json").write_text(json.dumps(agg["learned_by_coverage"], indent=2) + "\n")
    title = f"{name} applied to {args.year if args.year else 'all'} df20"
    if missing:
        title += f" (partial: {missing} blocks missing)"
    write_summary(agg, out_dir, title=title, knobs=knobs)
    print(f"coverage {agg['coverage']:.4f} over {agg['audio_hours']:.1f} h, "
          f"{agg['n_placements']} placements, missing {missing} → {out_dir / 'SUMMARY.md'}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
