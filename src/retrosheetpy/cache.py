"""The on-disk cache: downloaded zips, unpacked seasons and what is in them."""

import os
import shutil
from pathlib import Path

from retrosheetpy.catalog import Product, resolve
from retrosheetpy.client import Client, Fetch, http_fetch
from retrosheetpy.errors import IntegrityError
from retrosheetpy.season import Season

ENV = "RETROSHEETPY_HOME"


def default_home() -> Path:
    """``$RETROSHEETPY_HOME`` if set (read at call time), else ``~/.retrosheetpy``."""
    return Path(os.environ.get(ENV) or Path.home() / ".retrosheetpy")


class Cache:
    """Where downloaded Retrosheet files live. One instance per cache folder; no global state."""

    def __init__(self, home: str | Path | None = None, fetch: Fetch = http_fetch):
        self.home = Path(home) if home else default_home()
        self.client = Client(self.home / "downloads", fetch=fetch)

    def season_path(self, year: int) -> Path:
        return self.home / "seasons" / str(year)

    def season(self, year: int, *, refresh: bool = False) -> Season:
        """The unpacked ``year``, downloading and unpacking it only if it is not already here."""
        if not refresh:
            hit = Season.open(year, self.season_path(year))
            if hit is not None:
                return hit
        art = self.client.download(resolve(Product.EVENTS_DECADE, year), force=refresh)
        return Season.unpack(year, art.local_path, self.season_path(year))

    def seasons(self) -> list[int]:
        """Years that are fully unpacked, ascending."""
        root = self.home / "seasons"
        if not root.is_dir():
            return []
        found = (p for p in root.iterdir() if p.name.isdigit() and Season.open(int(p.name), p))
        return sorted(int(p.name) for p in found)

    def verify(self) -> list[str]:
        """Re-check every downloaded zip against its recorded SHA-256; return the problems found."""
        problems: list[str] = []
        root = self.home / "downloads"
        for meta in sorted(root.rglob("*.json")) if root.is_dir() else []:
            data = meta.with_suffix("")  # strip the ".json" that follows the zip's own name
            try:
                self.client.verify(data)
            except (IntegrityError, OSError, ValueError) as exc:
                problems.append(f"{data.name}: {exc}")
        return problems

    def clear(self) -> None:
        """Delete what we cached. Only our two subfolders go: ``RETROSHEETPY_HOME`` may point at a
        folder that holds other things, and a wrong setting must never wipe it."""
        for sub in ("downloads", "seasons"):
            shutil.rmtree(self.home / sub, ignore_errors=True)
