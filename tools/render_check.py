# -*- coding: utf-8 -*-
"""Render check frames of a built blend to verify sprites + animation."""
import math
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
blend, frames = argv[0], [int(x) for x in argv[1].split(",")]
out_prefix = argv[2] if len(argv) > 2 else blend

bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene
scene.render.film_transparent = True
scene.render.resolution_x = 640
scene.render.resolution_y = 640
try:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
except Exception:
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except Exception:
        scene.render.engine = "CYCLES"

cam_data = bpy.data.cameras.new("Cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 14.0
cam = bpy.data.objects.new("Cam", cam_data)
cam.location = (0.0, -25.0, 2.0)
cam.rotation_euler = (math.radians(90.0), 0.0, 0.0)
scene.collection.objects.link(cam)
scene.camera = cam

for f in frames:
    scene.frame_set(f)
    scene.render.filepath = f"{out_prefix}_f{f}.png"
    bpy.ops.render.render(write_still=True)
    print("RENDERED", f, flush=True)
print("CHECK DONE")
