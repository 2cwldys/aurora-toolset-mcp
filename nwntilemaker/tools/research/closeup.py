"""Render a low-angle view through a doorway from the saved .blend, and of each door tile."""
import math
import os
import sys

import bpy

blend, out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=blend)
demo = bpy.data.scenes["Demo"]
bpy.context.window.scene = demo
demo.cycles.samples = 32
demo.render.resolution_x, demo.render.resolution_y = 1400, 800

cam = demo.camera
cam.data.lens = 28


def shot(location, target, name):
    cam.location = location
    d = [target[i] - location[i] for i in range(3)]
    yaw = math.atan2(-d[0], d[1])
    pitch = math.atan2(d[2], math.hypot(d[0], d[1]))
    cam.rotation_euler = (math.pi / 2 + pitch, 0.0, yaw)
    demo.render.filepath = os.path.join(out, name)
    bpy.ops.render.render(write_still=True, scene=demo.name)


# door between tiles (3,2) and (4,2) sits at x=20, y=-35 in demo coordinates
shot((20.0, -24.0, 5.5), (20.0, -35.0, 1.2), "door_from_room.jpg")
shot((26.0, -28.0, 13.0), (20.0, -35.0, 1.0), "door_from_above.jpg")
