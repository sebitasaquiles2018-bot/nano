"""Render assembled, millimetre-scale CAD exports with Blender 5.2 (bpy).

    python render.py [--draft] [--source work/assembled] [--out .]

Use the STLs with their shared assembly coordinates, never the files rotated
for the print bed. The rendering changes shading only. It leaves the CAD and
the triangle positions untouched.
"""
import argparse
from math import radians
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np


ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source", type=Path, default=ROOT / "work" / "assembled")
parser.add_argument("--out", type=Path, default=ROOT)
parser.add_argument("--draft", action="store_true")
parser.add_argument("--cpu", action="store_true")
parser.add_argument("--only", choices=["hero", "views", "crest"])
parser.add_argument("--yaw", type=float, default=44)
parser.add_argument("--elevation", type=float, default=5)
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
args.out.mkdir(parents=True, exist_ok=True)
files = sorted(args.source.glob("*.stl"))
if not files:
    raise RuntimeError(f"No assembled STL files found in {args.source}")


def studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ([] if args.cpu else ["OPTIX", "CUDA", "METAL", "HIP"]):
        try:
            prefs.compute_device_type = backend
            devices = prefs.get_devices_for_type(backend)
            if not any(d.type == backend for d in devices):
                continue
            for device in devices:
                device.use = device.type == backend
            sc.cycles.device = "GPU"
            break
        except (TypeError, ValueError):
            pass
    sc.cycles.samples = 6 if args.draft else 56
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.05 if args.draft else 0.012
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 3
    sc.cycles.sample_clamp_indirect = 5
    sc.render.resolution_percentage = 40 if args.draft else 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "8"
    sc.render.image_settings.compression = 30
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.world = bpy.data.worlds.new("Soft ambient")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.45, 0.55, 0.68, 1)
    bg.inputs[1].default_value = 0.22
    return sc


def bronze():
    mat = bpy.data.materials.new("Satin bronze filament")
    mat.use_nodes = True
    n, link = mat.node_tree.nodes, mat.node_tree.links.new
    bsdf = n.get("Principled BSDF")
    occlusion = n.new("ShaderNodeAmbientOcclusion")
    occlusion.inputs["Distance"].default_value = 0.075
    occlusion.inputs["Color"].default_value = (0.365, 0.175, 0.067, 1)
    occlusion.samples = 6
    link(occlusion.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.67
    bsdf.inputs["Roughness"].default_value = 0.34
    # A sub-millimetre shader radius catches light at the edges of the STL.
    edge = n.new("ShaderNodeBevel")
    edge.inputs["Radius"].default_value = 0.0014
    edge.samples = 4
    tex = n.new("ShaderNodeTexCoord")
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 250
    noise.inputs["Detail"].default_value = 2.5
    bump = n.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.0005
    bump.inputs["Strength"].default_value = 0.22
    link(tex.outputs["Object"], noise.inputs["Vector"])
    link(noise.outputs["Fac"], bump.inputs["Height"])
    link(edge.outputs[0], bump.inputs["Normal"])
    link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def import_assembly(crest):
    mat = bronze()
    objects, points = [], []
    for path in files:
        if crest and not path.stem.startswith("crest-"):
            continue
        bpy.ops.wm.stl_import(filepath=str(path.resolve()), global_scale=0.01,
                             use_mesh_validate=True, use_facet_normal=False)
        ob = bpy.context.object
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        mesh = ob.data
        mesh.materials.append(mat)
        mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=bool))
        mesh.set_sharp_from_angle(angle=radians(22))
        p = np.empty(len(mesh.vertices)*3, dtype=np.float32)
        mesh.vertices.foreach_get("co", p)
        points.append(p.reshape((-1, 3)))
        objects.append(ob)
    return objects, np.vstack(points)


def background(wide):
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 9, 0),
                                    rotation=(radians(90), 0, 0))
    ob = bpy.context.object
    ob.name = "Slate cyclorama"
    ob.visible_diffuse = ob.visible_glossy = ob.visible_shadow = False
    ob.visible_transmission = ob.visible_volume_scatter = False
    mat = bpy.data.materials.new("Slate gradient")
    mat.use_nodes = True
    ob.data.materials.append(mat)
    n, link = mat.node_tree.nodes, mat.node_tree.links.new
    coord = n.new("ShaderNodeTexCoord")
    radial = n.new("ShaderNodeVectorMath")
    radial.operation = "DISTANCE"
    radial.inputs[1].default_value = (0.48 if wide else 0.36, 0.57, 0)
    ramp = n.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].color = (0.112, 0.145, 0.183, 1)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (0.010, 0.015, 0.023, 1)
    emit = n.new("ShaderNodeEmission")
    link(coord.outputs["Window"], radial.inputs[0])
    link(radial.outputs["Value"], ramp.inputs[0])
    link(ramp.outputs[0], emit.inputs[0])
    link(emit.outputs[0], n.get("Material Output").inputs[0])


def light(name, position, size, power, color, spread):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size, data.size_y = size[0]*spread, size[1]*spread
    data.energy = power*spread**2
    data.color = color
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    ob.location = Vector(position)*spread
    ob.rotation_euler = (-ob.location).to_track_quat("-Z", "Y").to_euler()


def pose(yaw, pitch):
    return Matrix.Rotation(radians(pitch), 4, "X") @ Matrix.Rotation(radians(-yaw), 4, "Z")


def render(view):
    wide = view == "views"
    crest = view == "crest"
    sc = studio()
    objects, points = import_assembly(crest)
    data = bpy.data.cameras.new("Studio camera")
    cam = bpy.data.objects.new(data.name, data)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    cam.rotation_euler = (radians(90), 0, 0)
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36
    if wide:
        data.type = "ORTHO"
        cam.location = (0, -15, 0)
        views = []
        for rotation in [pose(0, 0), pose(90, 0), pose(-30, -66)]:
            transformed = points @ np.array(rotation.to_3x3()).T
            center = (transformed.max(0)+transformed.min(0))/2
            views.append((rotation, center, np.ptp(transformed, axis=0)))
        height = max(d[2] for _, _, d in views)
        gap = 0.12*height
        width = sum(d[0] for _, _, d in views) + 2*gap
        left = -width/2
        for i, (rotation, center, dims) in enumerate(views):
            offset = Vector((left + dims[0]/2, 0, 0)) - Vector(center)
            for original in objects:
                ob = original if i == 0 else original.copy()
                if i:
                    bpy.context.collection.objects.link(ob)
                ob.matrix_world = Matrix.Translation(offset) @ rotation
            left += dims[0] + gap
        data.ortho_scale = width + 0.2*height
        sc.render.resolution_x = 2700
        sc.render.resolution_y = round(2700*height*1.18/data.ortho_scale)
    else:
        rotation = pose(69, -12) if crest else pose(args.yaw, args.elevation)
        transformed = points @ np.array(rotation.to_3x3()).T
        center = (transformed.max(0)+transformed.min(0))/2
        for ob in objects:
            ob.matrix_world = Matrix.Translation(-Vector(center)) @ rotation
        p = transformed - center
        width, _, height = np.ptp(p, axis=0)
        dist = max(width, height)*2.68
        cam.location = (0, -dist, 0)
        projected = p[:, [0, 2]]/(p[:, 1:2]+dist)
        middle = (projected.max(0)+projected.min(0))/2
        sx, sy = np.ptp(projected, axis=0)
        aspect = min(1.58, max(1.16, sx/sy)) if crest else min(1.05, max(0.78, sx/sy*1.15))
        data.lens = 36*0.868/max(sx, sy*aspect)
        data.shift_x, data.shift_y = middle*data.lens/36
        sc.render.resolution_y = 1300 if crest else 1800
        sc.render.resolution_x = round(sc.render.resolution_y*aspect)
    background(wide)
    spread = 2.8 if wide else 1.0
    light("Left softbox", (-4.2, -2.8, 3.4), (2.6, 4.5), 565, (1, .92, .85), spread)
    light("Cool fill", (4.3, -2.2, 0.5), (2.1, 4.6), 140, (.72, .84, 1), spread)
    light("Top strip", (.9, 1.4, 4.8), (1.7, 3.2), 300, (1, .92, .82), spread)
    light("Back edge", (2.1, 3.5, 1.1), (.9, 3.7), 265, (.64, .77, 1), spread)
    light("Low bounce", (-1.5, -2.4, -3.2), (3.8, 1.2), 40, (1, .86, .74), spread)
    if wide:
        light("Interior fill", (1.1, -4.0, -.4), (3.1, 3.7), 54, (.86, .91, 1), spread)
    name = "preview.png" if view == "hero" else f"preview-{view}.png"
    sc.render.filepath = str((args.out / name).resolve())
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    for target in ("hero", "views", "crest"):
        if args.only and args.only != target:
            continue
        if target == "crest" and not any(p.stem.startswith("crest-") for p in files):
            continue
        render(target)
