# visual_gates/gate_1_1_spec_view.py
# Gate 1.1: prints the arena numbers, draws an ASCII view and a 2D top-down plot.
# It reads only the loaded spec, so it proves the numbers before any simulator runs.

import matplotlib.patches as patches
import matplotlib.pyplot as plt

from contracts.loader import load_world
from contracts.schema import ArenaSpec, RobotSet

def floor_letter(arena: ArenaSpec, robots: RobotSet, x: float, y: float) -> str:
    """Return the letter of the floor feature at (x, y), or a dot."""
    for name, robot in robots.robots.items():
        if robot.start_box.contains(x, y):
            return name[0].upper()
    if arena.alcove.contains(x, y):
        return "o"
    for zone in arena.zones.values():
        if zone.contains(x, y):
            return zone.role[0].upper()
    return "."

def ascii_rows(arena: ArenaSpec, robots: RobotSet, step: float = 0.25) -> list[str]:
    """Build the top-down grid, one row per 0.25 m of depth."""
    rows = int(round(arena.arena.size_y / step))
    columns = int(round(arena.arena.size_x / step))
    wall_column = int(round((arena.divider.x_center - arena.room.x_min) / step - 0.5))
    lines = []
    for row in range(rows):
        y = arena.room.y_max - (row + 0.5) * step
        letters = [floor_letter(arena, robots, arena.room.x_min + (c + 0.5) * step, y)
                   for c in range(columns)]
        in_door = arena.divider.doorway_y_min <= y <= arena.divider.doorway_y_max
        letters[wall_column] = ":" if in_door else "#"
        lines.append("".join(letters))
    return lines

def print_ascii(arena: ArenaSpec, robots: RobotSet) -> None:
    """Print the arena as ASCII, with a border above and below."""
    lines = ascii_rows(arena, robots)
    edge = "+" + "-" * len(lines[0]) + "+"
    print(edge)
    for line in lines:
        print("|" + line + "|")
    print(edge)

def draw_floor(axis, arena: ArenaSpec) -> None:
    """Draw the room outline and the two solid wall pieces."""
    room = arena.room
    axis.add_patch(patches.Rectangle((room.x_min, room.y_min), room.size_x, room.size_y,
                                     fill=False, edgecolor="black", linewidth=2))
    for wall in arena.wall_segments:
        axis.add_patch(patches.Rectangle((wall.x_min, wall.y_min), wall.size_x, wall.size_y,
                                         facecolor="0.25", edgecolor="black"))

def draw_targets(axis, arena: ArenaSpec) -> None:
    """Draw the alcove bay and the two target zones with their labels."""
    axis.add_patch(patches.Rectangle((arena.alcove.x_min, arena.alcove.y_min),
                                     arena.alcove.size_x, arena.alcove.size_y,
                                     facecolor="tab:orange", alpha=0.35))
    for name, zone in arena.zones.items():
        axis.add_patch(patches.Rectangle((zone.x_min, zone.y_min), zone.size_x, zone.size_y,
                                         fill=False, edgecolor="tab:blue", linewidth=1.5))
        axis.text(zone.center[0], zone.center[1], f"{name}\n{zone.role}",
                  ha="center", va="center", color="tab:blue", fontsize=9)

def draw_robots(axis, robots: RobotSet) -> None:
    """Draw each robot's starting box and label it with its name."""
    colors = {"scout": "tab:green", "lifter": "tab:red"}
    for name, robot in robots.robots.items():
        box = robot.start_box
        axis.add_patch(patches.Rectangle((box.x_min, box.y_min), box.size_x, box.size_y,
                                         facecolor=colors.get(name, "gray"), alpha=0.6))
        axis.text(robot.initial_pose.x_m, robot.initial_pose.y_m, name,
                  ha="center", va="center", fontsize=9, weight="bold")

def draw_arena(arena: ArenaSpec, robots: RobotSet) -> None:
    """Build the 2D floor plan and save it as a PNG."""
    figure, axis = plt.subplots(figsize=(7, 7))
    draw_floor(axis, arena)
    draw_targets(axis, arena)
    draw_robots(axis, robots)
    axis.set_xlim(arena.room.x_min - 0.3, arena.room.x_max + 0.3)
    axis.set_ylim(arena.room.y_min - 0.3, arena.room.y_max + 0.3)
    axis.set_aspect("equal")
    axis.set_title("Gate 1.1 - arena spec, top down")
    figure.savefig("visual_gates/gate_1_1_spec_view.png", dpi=120)

def report_layout(arena: ArenaSpec) -> None:
    """Print the fixed sizes from the arena spec."""
    divider = arena.divider
    print("--- Gate 1.1 invariants ---")
    print(f"room      : {arena.room.size_x:.2f} x {arena.room.size_y:.2f} m")
    print(f"doorway   : {divider.doorway_width:.2f} m at y = {divider.doorway_y_center:.2f}")
    print(f"alcove    : x {arena.alcove.x_min:.2f}..{arena.alcove.x_max:.2f}, "
          f"y {arena.alcove.y_min:.2f}..{arena.alcove.y_max:.2f} m")
    camera = arena.overhead_camera
    print(f"camera    : sees {camera.horizontal_cover_m:.2f} x {camera.vertical_cover_m:.2f} m")

def report_fit(arena: ArenaSpec, robots: RobotSet) -> None:
    """Print the doorway fit and the start-box overlap checks."""
    divider = arena.divider
    for name, robot in robots.robots.items():
        needed = robot.dims.width_m + 2 * divider.clearance_margin_m
        print(f"{name:9s} : needs {needed:.2f} m, passes alone = {needed <= divider.doorway_width}")
    together = sum(r.dims.width_m for r in robots.robots.values())
    together += 2 * divider.clearance_margin_m
    print(f"together  : needs {together:.2f} m, fits together = {together <= divider.doorway_width}")
    boxes = [robot.start_box for robot in robots.robots.values()]
    overlap = any(a.overlaps(b) for i, a in enumerate(boxes) for b in boxes[i + 1:])
    print(f"start overlap: {overlap}")

def main() -> None:
    """Run Gate 1.1: print the numbers, print ASCII, show the plot."""
    arena, robots = load_world()
    report_layout(arena)
    report_fit(arena, robots)
    print()
    print_ascii(arena, robots)
    draw_arena(arena, robots)
    plt.show()


if __name__ == "__main__":
    main()