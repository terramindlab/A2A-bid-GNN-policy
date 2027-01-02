# contracts/loader.py
# The only reader of the two spec files. It turns YAML into the frozen objects
# from contracts/schema.py, then runs the checks that need both files at once.

from pathlib import Path

import yaml

from contracts.schema import ArenaSpec, RobotSet, RobotSpec

SPEC_DIR = Path(__file__).resolve().parent / "specs"

def _read_yaml(path: Path) -> dict:
    """Read one YAML file from disk and return it as a plain dictionary."""
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle)

def load_arena() -> ArenaSpec:
    """Read arena_spec.yaml and validate it into a frozen ArenaSpec."""
    return ArenaSpec(**_read_yaml(SPEC_DIR / "arena_spec.yaml"))


def load_robots() -> RobotSet:
    """Read robot_spec.yaml and validate it into a frozen RobotSet."""
    return RobotSet(**_read_yaml(SPEC_DIR / "robot_spec.yaml"))

def fits_doorway(arena: ArenaSpec, robot: RobotSpec) -> bool:
    """True when the robot passes the doorway and keeps the side margin."""
    needed = robot.dims.width_m + 2 * arena.divider.clearance_margin_m
    return needed <= arena.divider.doorway_width

def check_doorway(arena: ArenaSpec, robots: RobotSet) -> None:
    """Raise if the doorway breaks the single-lane rule for this pair."""
    for name, robot in robots.robots.items():
        if not fits_doorway(arena, robot):
            raise ValueError(f"{name} cannot pass the doorway with its margin")
    together = sum(r.dims.width_m for r in robots.robots.values())
    together += 2 * arena.divider.clearance_margin_m
    if together <= arena.divider.doorway_width:
        raise ValueError("the doorway lets both robots through at once")

def check_starts(arena: ArenaSpec, robots: RobotSet) -> None:
    """Raise if a robot starts outside the room, inside a wall, or on a robot."""
    for name, robot in robots.robots.items():
        if not arena.room.holds(robot.start_box):
            raise ValueError(f"{name} starts outside the room")
        if any(robot.start_box.overlaps(wall) for wall in arena.wall_segments):
            raise ValueError(f"{name} starts inside the divider wall")
    names = list(robots.robots)
    for index, first in enumerate(names):
        for second in names[index + 1:]:
            if robots.robots[first].start_box.overlaps(robots.robots[second].start_box):
                raise ValueError(f"{first} and {second} start on top of each other")


def load_world() -> tuple[ArenaSpec, RobotSet]:
    """Load both specs, run the cross-file checks, and return the pair."""
    arena = load_arena()
    robots = load_robots()
    check_doorway(arena, robots)
    check_starts(arena, robots)
    return arena, robots