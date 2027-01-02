# sim_backends/mujoco/view_arena.py
# Opens the static arena in the interactive MuJoCo 3D viewer.
# Drag with the mouse to orbit, scroll to zoom, and pick 'overhead' in the camera list.

import time
from pathlib import Path

import mujoco
import mujoco.viewer

XML_PATH = Path(__file__).resolve().parent / "arena.xml"

def main() -> None:
    """Load arena.xml and keep the window alive until you close it."""
    model = mujoco.MjModel.from_xml_path(str(XML_PATH))
    data = mujoco.MjData(model)
    with mujoco.viewer.launch_passive(model, data) as viewer:
        viewer.cam.lookat[:] = [0.0, 0.0, 0.0]
        viewer.cam.distance = 9.0
        viewer.cam.azimuth = 135.0
        viewer.cam.elevation = -35.0
        while viewer.is_running():
            mujoco.mj_step(model, data)
            viewer.sync()
            time.sleep(0.01)