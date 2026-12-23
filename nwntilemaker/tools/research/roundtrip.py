"""Re-import each exported tile with NeverBlender and report what came back."""
import glob
import os
import sys

import bpy

models = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
bpy.ops.preferences.addon_enable(module="neverblender")
for path in sorted(glob.glob(os.path.join(models, "*.mdl"))):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="neverblender")
    result = bpy.ops.scene.nvb_mdlimport(filepath=path)
    kinds = {}
    for o in bpy.data.objects:
        k = o.type + ("/aabb" if o.type == "MESH" and o.nvb.meshtype == "aabb" else "")
        kinds[k] = kinds.get(k, 0) + 1
    print("ROUNDTRIP", os.path.basename(path), result, kinds)
