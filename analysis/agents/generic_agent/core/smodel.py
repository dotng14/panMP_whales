"""SModel protocol: versioned statistical models the agent improves."""

from __future__ import annotations

import shutil
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class SModel(ABC):
    """One versioned statistical model on disk."""

    model_type: str
    season: str
    version: int
    path: Path

    @abstractmethod
    def describe(self) -> dict[str, Any]:
        """Compact JSON summary injected into the LLM prompt."""

    @abstractmethod
    def validate(self) -> list[str]:
        """Cheap structural checks; empty list means OK."""

    @abstractmethod
    def clone_to(self, staging_dir: Path) -> SModel:
        """Create an isolated mutable copy for one proposal cycle."""

    def copy_tree(self, dest: Path) -> Path:
        """Copy ``self.path`` into ``dest`` (replacing it). Returns ``dest``."""
        dest = Path(dest)
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(self.path, dest)
        return dest
