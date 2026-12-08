"""Immutable versioned SModel repository with atomic current pointer."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from .scorer import ScoreCard


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class RegistryEntry:
    model_type: str
    season: str
    version: int
    path: Path
    scorecard: ScoreCard | None
    manifest: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "model_type": self.model_type,
            "season": self.season,
            "version": self.version,
            "path": str(self.path),
            "scorecard": self.scorecard.to_dict() if self.scorecard else None,
            "manifest": dict(self.manifest),
        }


class ModelRegistry:
    """Stores snapshots under ``<store_root>/<model_type>/<season>/vNNNN/``."""

    def __init__(self, store_root: Path) -> None:
        self.store_root = Path(store_root)
        self.store_root.mkdir(parents=True, exist_ok=True)

    def season_dir(self, model_type: str, season: str) -> Path:
        return self.store_root / model_type / season

    def version_dir(self, model_type: str, season: str, version: int) -> Path:
        return self.season_dir(model_type, season) / f"v{version:04d}"

    def current_pointer_path(self, model_type: str, season: str) -> Path:
        return self.season_dir(model_type, season) / "current.json"

    def list_versions(self, model_type: str, season: str) -> list[int]:
        root = self.season_dir(model_type, season)
        if not root.exists():
            return []
        versions: list[int] = []
        for child in root.iterdir():
            if child.is_dir() and child.name.startswith("v") and child.name[1:].isdigit():
                versions.append(int(child.name[1:]))
        return sorted(versions)

    def latest_version(self, model_type: str, season: str) -> int | None:
        versions = self.list_versions(model_type, season)
        return versions[-1] if versions else None

    def read_current(self, model_type: str, season: str) -> dict[str, Any] | None:
        path = self.current_pointer_path(model_type, season)
        if not path.is_file():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def get_entry(self, model_type: str, season: str, version: int | None = None) -> RegistryEntry | None:
        if version is None:
            cur = self.read_current(model_type, season)
            if cur is None:
                return None
            version = int(cur["version"])
        path = self.version_dir(model_type, season, version)
        if not path.is_dir():
            return None
        scorecard = None
        sc_path = path / "scorecard.json"
        if sc_path.is_file():
            scorecard = ScoreCard.from_dict(json.loads(sc_path.read_text(encoding="utf-8")))
        manifest: dict[str, Any] = {}
        man_path = path / "manifest.json"
        if man_path.is_file():
            manifest = json.loads(man_path.read_text(encoding="utf-8"))
        return RegistryEntry(
            model_type=model_type,
            season=season,
            version=version,
            path=path / "model",
            scorecard=scorecard,
            manifest=manifest,
        )

    def export(
        self,
        *,
        model_type: str,
        season: str,
        source_model_dir: Path,
        scorecard: ScoreCard,
        rationale: str = "",
        parent_version: int | None = None,
        extra_manifest: dict[str, Any] | None = None,
        load_model: Callable[[Path, str, int], Any] | None = None,
    ) -> RegistryEntry:
        """Copy ``source_model_dir`` into a new version and atomically update ``current.json``."""
        season_root = self.season_dir(model_type, season)
        season_root.mkdir(parents=True, exist_ok=True)
        next_version = (self.latest_version(model_type, season) or 0) + 1
        dest = self.version_dir(model_type, season, next_version)
        model_dest = dest / "model"
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        shutil.copytree(source_model_dir, model_dest)

        manifest = {
            "model_type": model_type,
            "season": season,
            "version": next_version,
            "parent_version": parent_version,
            "created_at": _utc_now(),
            "rationale": rationale,
            **(extra_manifest or {}),
        }
        (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        (dest / "scorecard.json").write_text(
            json.dumps(scorecard.to_dict(), indent=2) + "\n", encoding="utf-8"
        )

        pointer = {
            "model_type": model_type,
            "season": season,
            "version": next_version,
            "path": str(model_dest),
            "updated_at": _utc_now(),
        }
        ptr_path = self.current_pointer_path(model_type, season)
        tmp = ptr_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(pointer, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, ptr_path)

        entry = RegistryEntry(
            model_type=model_type,
            season=season,
            version=next_version,
            path=model_dest,
            scorecard=scorecard,
            manifest=manifest,
        )
        if load_model is not None:
            # Optional hook for callers that want the loaded object; not required.
            load_model(model_dest, season, next_version)
        return entry

    def delete(self, model_type: str, season: str, version: int) -> dict[str, Any]:
        """Remove a stored version. If it was ``current``, retarget to the latest remaining."""
        dest = self.version_dir(model_type, season, version)
        if not dest.is_dir():
            raise FileNotFoundError(
                f"No version v{version:04d} for {model_type}/{season}"
            )
        shutil.rmtree(dest)

        remaining = self.list_versions(model_type, season)
        ptr_path = self.current_pointer_path(model_type, season)
        cur = self.read_current(model_type, season)
        was_current = cur is not None and int(cur["version"]) == version

        if not remaining:
            if ptr_path.is_file():
                ptr_path.unlink()
            return {
                "deleted_version": version,
                "was_current": was_current,
                "current_version": None,
                "remaining_versions": [],
            }

        if was_current or (cur is not None and int(cur["version"]) not in remaining):
            new_current = remaining[-1]
            model_dest = self.version_dir(model_type, season, new_current) / "model"
            pointer = {
                "model_type": model_type,
                "season": season,
                "version": new_current,
                "path": str(model_dest),
                "updated_at": _utc_now(),
            }
            tmp = ptr_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(pointer, indent=2) + "\n", encoding="utf-8")
            os.replace(tmp, ptr_path)
            return {
                "deleted_version": version,
                "was_current": was_current,
                "current_version": new_current,
                "remaining_versions": remaining,
            }

        return {
            "deleted_version": version,
            "was_current": False,
            "current_version": int(cur["version"]) if cur else remaining[-1],
            "remaining_versions": remaining,
        }

    def list_entries(self, model_type: str, season: str) -> list[dict[str, Any]]:
        """Compact listing of all versions (for LLM ``list_smodels``)."""
        cur = self.read_current(model_type, season)
        current_version = int(cur["version"]) if cur else None
        out: list[dict[str, Any]] = []
        for version in self.list_versions(model_type, season):
            entry = self.get_entry(model_type, season, version)
            if entry is None:
                continue
            metrics = entry.scorecard.metrics if entry.scorecard else {}
            out.append(
                {
                    "version": version,
                    "is_current": version == current_version,
                    "parent_version": entry.manifest.get("parent_version"),
                    "rationale": entry.manifest.get("rationale", ""),
                    "metrics": metrics,
                }
            )
        return out
