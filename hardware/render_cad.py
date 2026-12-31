"""Rebuild the presentation images and the colored thermal GLB from FW-01.scad.

Run with Python 3.9+ and OpenSCAD 2021.01 and Blender 4.3 on PATH.
The system Python process handles CAD exports. Blender handles GLB and PNG.
"""
from math import cos, radians, sin
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
PODS = ["thermal", "rgb", "multispectral", "relay"]
# Studio finishes for the CAD material groups. sRGB base, metalness and roughness.
PALETTE = {
    "shell": ("F6F3E9", .08, .32),
    "coal": ("202934", .31, .39),
    "graphite": ("404953", .54, .33),
    "orange": ("FF5006", .08, .30),
    "alloy": ("B2BDC4", .84, .26),
    "glass": ("092946", .39, .085),
    "iris": ("1A8BB7", .51, .13),
    "lamp": ("8AFFDF", .06, .2),
}
ABSENT = {"relay_glass", "relay_iris", "multispectral_lamp", "thermal_lamp"}


def export_stl(folder, tag):
    import subprocess
    group, tone = tag.split("_")
    part = "frame" if group == "frame" else "pod"
    pod = group if part == "pod" else "thermal"
    subprocess.run(
        ["openscad", "--hardwarnings", "--export-format", "binstl",
         "-o", str(folder / f"{tag}.stl"),
         "-D", f'part="{part}"', "-D", f'tone="{tone}"', "-D", f'pod="{pod}"',
         str(ROOT / "FW-01.scad")], check=True)


def build():
    import concurrent.futures
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp).resolve()
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            tasks = [pool.submit(export_stl, folder, f"{g}_{t}")
                     for g in ["frame"] + PODS for t in PALETTE
                     if f"{g}_{t}" not in ABSENT]
            for task in tasks:
                task.result()
        if "--refresh-viewer" in sys.argv:
            subprocess.run([sys.executable, str(ROOT.parent / "web" / "pack_cad.py"),
                            str(folder)], check=True)
        subprocess.run(
            ["blender", "-b", "--factory-startup", "--python-exit-code", "1",
             "--python", str(Path(__file__).resolve()), "--", str(folder), str(ROOT)],
            check=True)


def linear(srgb):
    def channel(c):
        return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return tuple(channel(c / 255) for c in bytes.fromhex(srgb)) + (1,)


def studio(folder, out, preview=False):
    import bpy
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.compression = 40
    scene.cycles.samples = 10 if preview else 64
    scene.cycles.max_bounces = 6
    scene.cycles.use_denoising = False
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    scene.view_settings.exposure = -1.25
    world = scene.world = bpy.data.worlds.new("Studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.62, .7, .84, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .92
    mats = {}
    for name, (hex_rgb, metallic, roughness) in PALETTE.items():
        mat = mats[name] = bpy.data.materials.new(name)
        mat.use_nodes = True
        shader = mat.node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = linear(hex_rgb)
        shader.inputs["Metallic"].default_value = metallic
        shader.inputs["Roughness"].default_value = roughness
        if name == "lamp":
            shader.inputs["Emission Color"].default_value = linear(hex_rgb)
            shader.inputs["Emission Strength"].default_value = .7

    groups = {g: [] for g in ["frame"] + PODS}
    for tag in sorted(g + "_" + t for g in groups for t in mats):
        if tag in ABSENT:
            continue
        group, tone = tag.split("_")
        bpy.ops.wm.stl_import(filepath=str(folder / (tag + ".stl")), global_scale=.001)
        obj = bpy.context.object
        obj.name = tag
        obj.data.materials.append(mats[tone])
        bpy.ops.object.shade_smooth_by_angle(angle=radians(31), keep_sharp_edges=False)
        groups[group].append(obj)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'renders').mkdir(exist_ok=True)
    if not preview:
        bpy.ops.object.select_all(action="DESELECT")
        for obj in groups["frame"] + groups["thermal"]:
            obj.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=str(out / "FW-01.glb"), export_format='GLB',
            use_selection=True, export_yup=True, export_animations=False)

    def light(loc, watts, size, tint):
        bpy.ops.object.light_add(type="AREA", location=loc)
        obj = bpy.context.object
        obj.data.shape = 'DISK'
        obj.data.size = size
        obj.data.energy = watts
        obj.data.color = tint
        obj.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    light((-.48, -.6, .84), 22, .77, (1, .92, .81))
    light((.62, -.48, .30), 14, .65, (.76, .86, 1))
    light((.08, .47, .59), 24, .5, (1, .97, .90))
    light((.22, -.4, -.55), 8, .35, (.75, .85, 1))
    bpy.ops.object.camera_add()
    camera = scene.camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.clip_start = .01
    camera.data.clip_end = 10

    def render(pod, detail, az, el, tag):
        u, v = radians(az), radians(el)
        visible = groups[pod] + ([] if detail else groups['frame'])
        for items in groups.values():
            for obj in items:
                obj.hide_render = obj not in visible
        direction = Vector((sin(u)*cos(v), -cos(u)*cos(v), sin(v)))
        rot = (-direction).to_track_quat("-Z", "Y")
        camera.rotation_euler = rot.to_euler()
        # Fit every projected vertex, leaving a narrow transparent safety margin.
        pts = [rot.inverted() @ (obj.matrix_world @ vert.co)
               for obj in visible for vert in obj.data.vertices]
        lo, hi = [Vector([fn(p[i] for p in pts) for i in range(3)]) for fn in [min, max]]
        camera.location = rot @ ((lo + hi) / 2) + 2 * direction
        aspect = 1.05 if detail else 1.9
        margin = 1.08 if detail else 1.035
        camera.data.ortho_scale = margin * max(hi.x-lo.x, aspect*(hi.y-lo.y))
        width = (440 if detail else 900) if preview else (720 if detail else 1568)
        scene.render.resolution_x = width
        scene.render.resolution_y = round(width/aspect)
        scene.render.resolution_percentage = 100
        scene.render.filepath = str(out / 'renders' / (tag + '.png'))
        bpy.ops.render.render(write_still=True)

    for pod in PODS[:1] if preview else PODS:
        render(pod, False, 16, 26, pod)
        render(pod, True, 24, 7, pod + '-pod')


if __name__ == '__main__':
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        studio(Path(args[0]), Path(args[1]), "--preview" in args)
    else:
        build()
