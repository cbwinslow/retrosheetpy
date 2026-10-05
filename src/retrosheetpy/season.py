"""One unpacked season on disk: the event files, the team file and the rosters."""

import json
import shutil
import tempfile
from pathlib import Path

from retrosheetpy.client import iter_zip_members
from retrosheetpy.errors import SeasonNotFoundError

DONE = "season.json"  # written last, so a folder without it is a half-finished unpack


def _wanted(name: str, year: int) -> bool:
    """Is this archive member part of ``year``? (A decade zip holds ten seasons.)"""
    y = str(year)
    if "/" in name:  # Retrosheet's zips are flat; anything nested is not ours to unpack
        return False
    if name == f"TEAM{y}":
        return True
    if name.startswith(y) and name.endswith((".EVA", ".EVN")):
        return True
    return name.endswith(f"{y}.ROS")


class Season:
    """Read-only view of one cached season. Encapsulates the file layout, so callers never
    build paths: ask for the team list, the event files or the league of rosters."""

    def __init__(self, year: int, path: Path):
        self.year = year
        self.path = Path(path)

    @classmethod
    def unpack(cls, year: int, archive: Path, dest: Path) -> "Season":
        """Extract only ``year``'s files from ``archive`` into ``dest``, all or nothing."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        # Unpack beside the final folder, then rename, so a crash never leaves a partial season.
        stage = Path(tempfile.mkdtemp(dir=dest.parent, prefix=f".{dest.name}."))
        try:
            names = []
            for name, stream in iter_zip_members(archive):
                if _wanted(name, year):
                    (stage / name).write_bytes(stream.read())
                    names.append(name)
            if not any(n.endswith((".EVA", ".EVN")) for n in names):
                raise SeasonNotFoundError(f"{archive.name} holds no event files for {year}")
            (stage / DONE).write_text(json.dumps({"year": year, "files": sorted(names)}))
            if dest.exists():
                shutil.rmtree(dest)
            stage.replace(dest)
        except BaseException:
            shutil.rmtree(stage, ignore_errors=True)
            raise
        return cls(year, dest)

    @classmethod
    def open(cls, year: int, path: Path) -> "Season | None":
        """The season at ``path`` if it was fully unpacked, else ``None``."""
        return cls(year, path) if (Path(path) / DONE).is_file() else None

    def event_files(self) -> list[str]:
        """Names of the play-by-play files, sorted (one per team)."""
        return sorted(p.name for p in self.path.iterdir() if p.suffix in (".EVA", ".EVN"))

    def read(self, name: str) -> bytes | None:
        """Bytes of a file in the season, or ``None`` if absent (Chadwick skips missing rosters)."""
        if name != Path(name).name:
            raise ValueError(f"not a plain file name: {name!r}")
        target = self.path / name
        return target.read_bytes() if target.is_file() else None

    @property
    def team_file(self) -> bytes | None:
        """The ``TEAMyyyy`` file: team ids, leagues, cities."""
        return self.read(f"TEAM{self.year}")
