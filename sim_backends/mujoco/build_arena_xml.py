# sim_backends/mujoco/build_arena_xml.py
# Builds the static MuJoCo arena from the loaded spec.
# The XML is generated, never typed by hand, so every number stays in one place.

from pathlib import Path

from contracts.loader import load_world
from contracts.schema import ArenaSpec, Rect

OUT_PATH = Path(__file__).resolve().parent / "arena.xml"

def box_geom(name: str, rect: Rect, height: float, material: str,
             collide: bool = True, bottom: float = 0.0) -> str:
    """Return one MuJoCo box geom line that fills a rectangle over a height."""
    center = (rect.center[0], rect.center[1], bottom + 0.5 * height)
    half = (0.5 * rect.size_x, 0.5 * rect.size_y, 0.5 * height)
    flags = "" if collide else ' contype="0" conaffinity="0" group="1"'
    return (f'    <geom name="{name}" type="box" material="{material}"'
            f' pos="{center[0]:.4f} {center[1]:.4f} {center[2]:.4f}"'
            f' size="{half[0]:.4f} {half[1]:.4f} {half[2]:.4f}"{flags}/>')

def outer_wall_rects(arena: ArenaSpec) -> list[Rect]:
    """Return the four outer wall rectangles, sitting outside the room."""
    room = arena.room
    thickness = arena.arena.wall_thickness
    return [
        Rect(x_min=room.x_min - thickness, x_max=room.x_min,
             y_min=room.y_min - thickness, y_max=room.y_max + thickness),
        Rect(x_min=room.x_max, x_max=room.x_max + thickness,
             y_min=room.y_min - thickness, y_max=room.y_max + thickness),
        Rect(x_min=room.x_min, x_max=room.x_max,
             y_min=room.y_min - thickness, y_max=room.y_min),
        Rect(x_min=room.x_min, x_max=room.x_max,
             y_min=room.y_max, y_max=room.y_max + thickness),
    ]

def material_lines(arena: ArenaSpec) -> list[str]:
    """Return the floor, wall, alcove and zone materials as XML lines."""
    zone_colors = {"pickup": "1.00 0.72 0.05 1", "dropoff": "0.05 0.80 0.45 1"}
    lines = [
        '    <material name="floor"  rgba="0.22 0.22 0.25 1"/>',
        '    <material name="wall"   rgba="0.82 0.82 0.86 1"/>',
        '    <material name="alcove" rgba="0.00 0.85 1.00 1"/>',
    ]
    for name, zone in arena.zones.items():
        lines.append(f'    <material name="{name}" rgba="{zone_colors[zone.role]}"/>')
    return lines

def wall_lines(arena: ArenaSpec) -> list[str]:
    """Return the four outer walls and the two divider wall pieces."""
    lines = [box_geom(f"outer_{i}", rect, arena.arena.wall_height, "wall")
             for i, rect in enumerate(outer_wall_rects(arena))]
    lines += [box_geom(f"divider_{i}", rect, arena.divider.height, "wall")
              for i, rect in enumerate(arena.wall_segments)]
    return lines

def mat_lines(arena: ArenaSpec) -> list[str]:
    """Return the visual floor mats for both zones and the alcove."""
    lines = [box_geom(f"mat_{name}", zone, 0.004, name, collide=False)
             for name, zone in arena.zones.items()]
    lines.append(box_geom("mat_alcove", arena.alcove, 0.004, "alcove",
                          collide=False, bottom=0.005))
    return lines

def axis_lines() -> list[str]:
    """Return three colored rods at the origin: X red, Y green, Z blue."""
    style = 'type="capsule" size="0.015" contype="0" conaffinity="0" group="1"'
    return [
        f'    <geom name="axis_x" {style} fromto="0 0 0.02 0.35 0 0.02" rgba="1 0 0 1"/>',
        f'    <geom name="axis_y" {style} fromto="0 0 0.02 0 0.35 0.02" rgba="0 1 0 1"/>',
        f'    <geom name="axis_z" {style} fromto="0 0 0.00 0 0 0.35" rgba="0 0 1 1"/>',
    ]

def body_lines(arena: ArenaSpec) -> list[str]:
    """Return every line inside <worldbody>: light, floor, camera, walls, mats, axes."""
    camera = arena.overhead_camera
    lines = [
        '    <light pos="0 0 4.5" dir="0 0 -1" directional="true"/>',
        f'    <geom name="floor" type="plane" size="3 3 0.05" material="floor"'
        f' friction="{arena.arena.floor_friction:.2f} 0.005 0.0001"/>',
        f'    <camera name="overhead" pos="{camera.position_m[0]} {camera.position_m[1]}'
        f' {camera.position_m[2]}" xyaxes="1 0 0 0 1 0" fovy="{camera.fov_vertical_deg}"/>',
    ]
    lines += wall_lines(arena) + mat_lines(arena) + axis_lines()
    return lines

def build_xml(arena: ArenaSpec) -> str:
    """Assemble the complete arena.xml text from the loaded spec."""
    parts = [f'<mujoco model="{arena.meta.name}">',
             f'  <option timestep="{arena.physics.timestep_s}"'
             f' gravity="0 0 -{arena.physics.gravity_m_s2}"/>',
             "  <asset>"]
    parts += material_lines(arena)
    parts += ["  </asset>", "  <worldbody>"]
    parts += body_lines(arena)
    parts += ["  </worldbody>", "</mujoco>"]
    return "\n".join(parts) + "\n"

def main() -> None:
    """Build arena.xml from the spec and report what was written."""
    arena, _ = load_world()
    text = build_xml(arena)
    OUT_PATH.write_text(text, encoding="utf-8")
    print(f"wrote: {OUT_PATH}")
    print(f"lines: {len(text.splitlines())}  geoms: {text.count('<geom')}")


if __name__ == "__main__":
    main()