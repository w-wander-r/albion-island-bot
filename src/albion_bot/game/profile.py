"""
An IslandProfile describes everything needed to operate on one island
LAYOUT (not necessarily one specific island -- the idea is that many
islands sharing the same tier/template can reuse the same profile).

Structure:
  - waypoints: movement clicks (with a settle delay after each) to walk
    from the TP spawn point to wherever the yard becomes visible. Can be
    empty if the yard is already visible right at spawn.
  - points: the calibrated plot_1..plot_9 + bank coordinates, as offsets
    from the window origin, recorded from wherever the waypoints leave
    the character standing.

Multiple profiles live in config/profiles/*.json. The bot tries each in
turn on a new island and uses whichever one VERIFIES successfully (see
game/verification.py) -- since we can't be sure a profile matches a given
island just because it's saved, only because clicking its plot_1 actually
produces a real popup.
"""
import json
from dataclasses import dataclass, field
from pathlib import Path

PROFILES_DIR = Path(__file__).resolve().parents[3] / "config" / "profiles"


@dataclass
class Point:
    rel_x: int
    rel_y: int


@dataclass
class Waypoint:
    rel_x: int
    rel_y: int
    wait_seconds: float = 2.0


@dataclass
class IslandProfile:
    name: str
    waypoints: list[Waypoint]
    points: dict[str, Point]

    @property
    def zone_points(self) -> list[Point]:
        """The 9 yard zones, in order."""
        return [self.points[f"plot_{i}"] for i in range(1, 10) if f"plot_{i}" in self.points]

    @property
    def bank_point(self) -> Point | None:
        return self.points.get("bank")


def load_profile(path: Path) -> IslandProfile:
    data = json.loads(path.read_text())
    waypoints = [Waypoint(**w) for w in data.get("waypoints", [])]
    points = {name: Point(**vals) for name, vals in data.get("points", {}).items()}
    return IslandProfile(name=path.stem, waypoints=waypoints, points=points)


def list_profiles() -> list[IslandProfile]:
    if not PROFILES_DIR.exists():
        return []
    return [load_profile(p) for p in sorted(PROFILES_DIR.glob("*.json"))]


def save_profile(name: str, waypoints: list[Waypoint], points: dict[str, Point]):
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    data = {
        "waypoints": [{"rel_x": w.rel_x, "rel_y": w.rel_y, "wait_seconds": w.wait_seconds} for w in waypoints],
        "points": {name: {"rel_x": p.rel_x, "rel_y": p.rel_y} for name, p in points.items()},
    }
    path = PROFILES_DIR / f"{name}.json"
    path.write_text(json.dumps(data, indent=2))
    return path
