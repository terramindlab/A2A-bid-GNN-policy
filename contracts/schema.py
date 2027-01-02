# contracts/schema.py
# Strict, frozen data objects for the two spec files.
# Every field name matches the YAML exactly, and an unknown key is an error.
# Units are SI: metres, kilograms, radians, seconds, newtons.

from pydantic import BaseModel, ConfigDict, Field, model_validator
import math



"""site arena schema rules"""

class StrictModel(BaseModel):
    """Base for all spec models. No unknown keys, and the object is frozen after it is built."""   
    model_config = ConfigDict(frozen=True, extra="forbid") 

class Rect(StrictModel):
    """Axis-aligned rectangle in metres, given by its two opposite corners."""

    x_min: float
    x_max: float
    y_min: float
    y_max: float

    @model_validator(mode="after")
    def check_order(self) -> "Rect":
        """Reject a box whose minimum is not strictly below its maximum."""
        if self.x_min >= self.x_max or self.y_min >= self.y_max:
            raise ValueError("rectangle needs x_max > x_min and y_max > y_min")
        return self

    @property
    def size_x(self) -> float:
        """Width of the box along x, in metres."""
        return self.x_max - self.x_min

    @property
    def center(self) -> tuple[float, float]:
        """Middle point of the box, in metres."""
        return (0.5 * (self.x_min + self.x_max), 0.5 * (self.y_min + self.y_max))

    @property
    def size_y(self) -> float:
        """Depth of the box along y, in metres."""
        return self.y_max - self.y_min

    def overlaps(self, other: "Rect") -> bool:
        """True when the two boxes share area. Touching edges do not count."""
        return (self.x_min < other.x_max and other.x_min < self.x_max
                and self.y_min < other.y_max and other.y_min < self.y_max)

    def contains(self, x: float, y: float) -> bool:
        """True when the point (x, y) in metres lies inside the box."""
        return self.x_min <= x <= self.x_max and self.y_min <= y <= self.y_max

    def holds(self, other: "Rect") -> bool:
        """True when the other box lies completely inside this one."""
        return (self.x_min <= other.x_min and other.x_max <= self.x_max
                and self.y_min <= other.y_min and other.y_max <= self.y_max)

class MetaSpec(StrictModel):
    """Name, version and a one-line description of a spec file."""

    name: str
    version: int
    description: str = ""

class DividerSpec(StrictModel):
    """The middle wall and the single doorway cut into it."""

    x_center: float
    thickness: float = Field(gt=0)
    height: float = Field(gt=0)
    doorway_y_center: float
    doorway_width: float = Field(gt=0)
    clearance_margin_m: float = Field(ge=0)

    @property
    def wall_x_min(self) -> float:
        """Left face of the wall, in metres."""
        return self.x_center - 0.5 * self.thickness

    @property
    def wall_x_max(self) -> float:
        """Right face of the wall, in metres."""
        return self.x_center + 0.5 * self.thickness

    @property
    def doorway_y_min(self) -> float:
        """Bottom edge of the doorway opening, in metres."""
        return self.doorway_y_center - 0.5 * self.doorway_width

    @property
    def doorway_y_max(self) -> float:
        """Top edge of the doorway opening, in metres."""
        return self.doorway_y_center + 0.5 * self.doorway_width

class ArenaDims(StrictModel):
    """The room itself: inner size, wall size and floor friction."""

    size_x: float = Field(gt=0)
    size_y: float = Field(gt=0)
    wall_height: float = Field(gt=0)
    wall_thickness: float = Field(gt=0)
    floor_friction: float = Field(gt=0, le=2.0)

class OverheadCameraSpec(StrictModel):
    """Pose and lens of the camera that watches the whole arena from above."""

    position_m: tuple[float, float, float]
    looks_at_m: tuple[float, float, float]
    up_axis: tuple[float, float, float]
    fov_vertical_deg: float = Field(gt=0, lt=180)
    width_px: int = Field(gt=0)
    height_px: int = Field(gt=0)

    @property
    def vertical_cover_m(self) -> float:
        """Height of the floor patch seen by the camera, in metres."""
        half_angle = math.radians(self.fov_vertical_deg) / 2.0
        return 2.0 * self.position_m[2] * math.tan(half_angle)

    @property
    def horizontal_cover_m(self) -> float:
        """Width of the floor patch seen by the camera, in metres."""
        return self.vertical_cover_m * (self.width_px / self.height_px)

class PhysicsSpec(StrictModel):
    """Numbers that both simulators must read from the same place."""

    timestep_s: float = Field(gt=0)
    gravity_m_s2: float = Field(gt=0)

class ZoneSpec(Rect):
    """A target rectangle that also carries its job: pickup or dropoff."""

    role: str

class ArenaSpec(StrictModel):
    """The whole arena: room, divider, alcove, zones, camera and physics."""

    meta: MetaSpec
    arena: ArenaDims
    divider: DividerSpec
    alcove: Rect
    zones: dict[str, ZoneSpec]
    overhead_camera: OverheadCameraSpec
    physics: PhysicsSpec

    @property
    def room(self) -> Rect:
        """The room interior as one rectangle, centred on the origin."""
        half_x = 0.5 * self.arena.size_x
        half_y = 0.5 * self.arena.size_y
        return Rect(x_min=-half_x, x_max=half_x, y_min=-half_y, y_max=half_y)

    @property
    def wall_segments(self) -> tuple[Rect, Rect]:
        """The two solid pieces of the divider wall, below and above the doorway."""
        lower = Rect(x_min=self.divider.wall_x_min, x_max=self.divider.wall_x_max,
                     y_min=self.room.y_min, y_max=self.divider.doorway_y_min)
        upper = Rect(x_min=self.divider.wall_x_min, x_max=self.divider.wall_x_max,
                     y_min=self.divider.doorway_y_max, y_max=self.room.y_max)
        return lower, upper

    @model_validator(mode="after")
    def check_room_bounds(self) -> "ArenaSpec":
        """The doorway and the divider wall must sit strictly inside the room."""
        room = self.room
        if room.y_min >= self.divider.doorway_y_min or self.divider.doorway_y_max >= room.y_max:
            raise ValueError("the doorway must sit strictly inside the room")
        if room.x_min >= self.divider.wall_x_min or self.divider.wall_x_max >= room.x_max:
            raise ValueError("the divider wall must sit strictly inside the room")
        return self

    @model_validator(mode="after")
    def check_no_wall_overlap(self) -> "ArenaSpec":
        """The alcove and every zone must stay inside the room and off the solid wall."""
        boxes = {"alcove": self.alcove, **self.zones}
        for name, box in boxes.items():
            if not self.room.holds(box):
                raise ValueError(f"{name} leaves the room")
            for wall in self.wall_segments:
                if box.overlaps(wall):
                    raise ValueError(f"{name} overlaps the divider wall")
        return self






"""robot schema rules"""

class Dims(StrictModel):
    """The robot bounding box: width, length and height in metres."""

    width_m: float = Field(gt=0)
    length_m: float = Field(gt=0)
    height_m: float = Field(gt=0)

class Pose(StrictModel):
    """A pose on the floor: two positions in metres and one yaw in radians."""

    x_m: float
    y_m: float
    yaw_rad: float

class Motion(StrictModel):
    """The kinematic limits of one robot."""

    max_speed_m_s: float = Field(gt=0)
    max_accel_m_s2: float = Field(gt=0)
    max_yaw_rate_rad_s: float = Field(gt=0)

class Actuators(StrictModel):
    """The hard limits of the motors and the gripper."""

    drive_force_max_n: float = Field(gt=0)
    wheel_torque_max_nm: float = Field(gt=0)
    grip_force_max_n: float = Field(gt=0)

class Contact(StrictModel):
    """How much grip the wheels have on the floor."""

    wheel_friction: float = Field(gt=0, le=2.0)

class Battery(StrictModel):
    """The charge a robot starts the episode with, in percent."""

    start_percent: float = Field(ge=0, le=100)

class Capability(StrictModel):
    """What the robot can do, used later when robots bid on tasks."""

    payload_kg: float = Field(ge=0)
    has_gripper: bool

class SensorSpec(StrictModel):
    """One camera on the robot body: where it sits and how wide it sees."""

    position_m: tuple[float, float, float]
    euler_rad: tuple[float, float, float]
    fov_horizontal_deg: float = Field(gt=0, lt=180)

class RobotSpec(StrictModel):
    """One full robot: body, limits, charge, capability and sensors."""

    role: str
    dims: Dims
    mass_kg: float = Field(gt=0)
    initial_pose: Pose
    motion: Motion
    actuators: Actuators
    contact: Contact
    battery: Battery
    capability: Capability
    sensors: dict[str, SensorSpec]

    def footprint_at(self, pose: Pose) -> Rect:
        """Axis-aligned box around the robot at a given pose, in metres."""
        reach_x = 0.5 * (self.dims.length_m * abs(math.cos(pose.yaw_rad))
                         + self.dims.width_m * abs(math.sin(pose.yaw_rad)))
        reach_y = 0.5 * (self.dims.length_m * abs(math.sin(pose.yaw_rad))
                         + self.dims.width_m * abs(math.cos(pose.yaw_rad)))
        return Rect(x_min=pose.x_m - reach_x, x_max=pose.x_m + reach_x,
                    y_min=pose.y_m - reach_y, y_max=pose.y_m + reach_y)

    @property
    def start_box(self) -> Rect:
        """The footprint box at the starting pose, ready for overlap checks."""
        return self.footprint_at(self.initial_pose)

class RobotSet(StrictModel):
    """The robot file: metadata plus every robot, keyed by its name."""

    meta: MetaSpec
    robots: dict[str, RobotSpec]