"""Run inside Blender (called by gen_photos.py): builds and renders each shot in shots.json."""
import json, math, sys
import bpy
from mathutils import Vector

shots = json.load(open(sys.argv[sys.argv.index("--") + 1]))


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, color, rough=0.6, metal=0.0, noise=0.0, scale=8.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if noise:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = 8
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = (*[c * (1 - noise) for c in color], 1)
        r.color_ramp.elements[1].color = (*[min(1, c * (1 + noise * 0.4)) for c in color], 1)
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*color, 1)
    return m


def img_mat(path, alpha=False):
    m = bpy.data.materials.new("img")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path)
    t.interpolation = "Cubic"
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if alpha:
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.45
    return m, t.image.size[:]


def box(x, y, z, w, d, h, m, rot=0.0):
    bpy.ops.mesh.primitive_cube_add(location=(x, y, z + h / 2))
    o = bpy.context.object
    o.scale = (w / 2, d / 2, h / 2)
    o.rotation_euler[2] = math.radians(rot)
    o.data.materials.append(m)
    return o


def plane(path, x, y, z, w, alpha=False, parent=None):
    m, (iw, ih) = img_mat(path, alpha)
    bpy.ops.mesh.primitive_plane_add(location=(x, y, z), rotation=(math.radians(90), 0, 0))
    o = bpy.context.object
    o.scale = (w / 2, w / 2 * ih / iw, 1)
    o.data.materials.append(m)
    if parent is not None:
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


def build(s):
    clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for dev in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dev
            prefs.get_devices()
            for d in prefs.devices:
                d.use = True
            sc.cycles.device = "GPU"
            break
        except Exception:
            continue
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 1200
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = s["raw"]

    world = bpy.data.worlds.new("w")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    out = s["outdoor"]
    bg.inputs["Color"].default_value = (0.62, 0.72, 0.88, 1) if out else (0.5, 0.5, 0.5, 1)
    bg.inputs["Strength"].default_value = 0.9 if out else 0.15

    concrete = mat("concrete", (0.46, 0.45, 0.43), rough=0.92, noise=0.35, scale=14)
    wall = mat("wall", (0.78, 0.77, 0.73) if not out else (0.6, 0.58, 0.55), rough=0.85, noise=0.12, scale=3)
    dark = mat("dark", (0.04, 0.04, 0.05), rough=0.5)
    wood = mat("wood", (0.55, 0.38, 0.2), rough=0.8, noise=0.45, scale=3)

    objs = s["objects"]
    back = max([o.get("y", 0) + o.get("d", 1) / 2 for o in objs] + [0.6]) + 0.45
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
    bpy.context.object.data.materials.append(concrete)
    box(0, back + 0.1, 0, 30, 0.2, 4.2 if not out else 3.6, wall)
    if not out:
        box(-9, 0, 0, 0.2, 30, 4.2, wall)
        box(9, 0, 0, 0.2, 30, 4.2, wall)
        box(0, 0, 4.2, 30, 30, 0.1, wall)
        for lx in (-3, 3):
            bpy.ops.object.light_add(type="AREA", location=(lx, -2.5, 4.0))
            L = bpy.context.object
            L.data.energy = 220
            L.data.size = 2.5
        bpy.ops.object.light_add(type="AREA", location=(0, -7, 3.5))
        bpy.context.object.data.energy = 160
        bpy.context.object.data.size = 4
        bpy.context.object.rotation_euler = (math.radians(60), 0, 0)
    else:
        bpy.ops.object.light_add(type="SUN", location=(0, 0, 10))
        sun = bpy.context.object
        sun.data.energy = 3.5
        sun.rotation_euler = (math.radians(50), math.radians(-20), math.radians(25))

    for o in objs:
        t = o["type"]
        if t == "unit":
            body = mat("body", tuple(o["color"]), rough=0.45, metal=0.25, noise=0.04, scale=40)
            u = box(o["x"], o["y"], 0, o["w"], o["d"], o["h"], body, o["rot"])
            box(o["x"], o["y"], 0, o["w"] + 0.06, o["d"] + 0.06, 0.12, dark)          # plinth/base rail
            fy = o["y"] - o["d"] / 2 - 0.006
            if o["cat"] in ("switchgear", "ups"):                                       # door seams
                n = max(2, int(o["w"] / 0.8))
                for k in range(1, n):
                    box(o["x"] - o["w"] / 2 + k * o["w"] / n, fy, 0.15, 0.02, 0.01, o["h"] - 0.3, dark)
            if o["cat"] in ("crah", "chiller", "generator", "transformer"):              # louvres
                for k in range(6):
                    box(o["x"] - o["w"] / 2 + 0.5, fy, o["h"] - 0.35 - k * 0.09, o["w"] * 0.35, 0.01, 0.03, dark)
            if o["cat"] == "pump":
                bpy.ops.mesh.primitive_cylinder_add(radius=0.28, depth=0.8, location=(o["x"] - 0.2, o["y"], o["h"] + 0.28),
                                                    rotation=(0, math.radians(90), 0))
                bpy.context.object.data.materials.append(body)
            px = o["x"] + o["w"] / 2 - 0.75 if o["cat"] != "pump" else o["x"] + 0.2
            if o["plate"]:
                pw = 0.56 if o["cat"] != "pump" else 0.34
                plane(o["plate"], px, fy - 0.02, 1.25 if o["cat"] != "pump" else 0.5, pw)
            if o["label"]:
                lw = 0.75 if o["cat"] not in ("pump",) else 0.45
                lz = min(o["h"] - 0.3, 1.75) if o["cat"] != "pump" else 0.78
                plane(o["label"], px, fy - 0.02, lz, lw)
        elif t == "crate":
            c = box(o["x"], o["y"], 0.12, o["w"], o["d"], o["h"], wood, o["rot"])
            pal = box(o["x"], o["y"], 0, o["w"] + 0.1, o["d"] + 0.1, 0.12, mat("pallet", (0.4, 0.3, 0.18), 0.9), o["rot"])
            st = plane(o["stencil"], o["x"], o["y"] - o["d"] / 2 - 0.03, 0.12 + o["h"] * 0.5, o["w"] * 0.82, alpha=True)
            # rotate stencil with the crate about the crate centre
            if o["rot"]:
                piv = Vector((o["x"], o["y"], 0))
                ang = math.radians(o["rot"])
                rel = st.location - piv
                st.location = piv + Vector((rel.x * math.cos(ang) - rel.y * math.sin(ang),
                                            rel.x * math.sin(ang) + rel.y * math.cos(ang), rel.z))
                st.rotation_euler[2] = ang
        elif t == "stand":
            frame = mat("frame", (0.3, 0.3, 0.32), 0.5, 0.6)
            for dx in (-1, 1):
                for dy in (-1, 1):
                    box(o["x"] + dx * (o["w"] / 2 - 0.05), o["y"] + dy * (o["d"] / 2 - 0.05), 0, 0.06, 0.06, o["h"], frame)
            box(o["x"], o["y"], o["h"], o["w"], o["d"], 0.05, frame)
        elif t == "cabinet":
            c = mat("cab", tuple(o["color"]), 0.5, 0.2)
            box(o["x"], o["y"], 0, o["w"] - 0.04, o["d"], o["h"], c)
            box(o["x"], o["y"] - o["d"] / 2 - 0.006, 1.7, 0.3, 0.01, 0.12, mat("led", (0.1, 0.5, 0.15), 0.3))
        elif t == "labelonly":
            plane(o["tex"], o["x"], o["y"] - 0.004, o["z"], o["w"])
        elif t == "plinth":
            box(o["x"], o["y"], 0, o["w"], o["d"], o["h"], mat("plinth", (0.6, 0.59, 0.57), 0.9, noise=0.2))
        elif t == "pipestub":
            bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=0.5, location=(o["x"], back - 0.15, 1.0),
                                                rotation=(math.radians(90), 0, 0))
            bpy.context.object.data.materials.append(mat("pipe", (0.7, 0.1, 0.1), 0.4, 0.3))
        elif t == "tray":   # cable tray along the back wall
            tr = mat("tray", (0.55, 0.56, 0.58), 0.4, 0.6)
            box(0, back - 0.35, 2.7, 8.0, 0.4, 0.06, tr)
            for dx in (-3.5, -1.2, 1.2, 3.5):
                box(dx, back - 0.35, 2.76, 0.04, 0.04, 1.3, tr)
        elif t == "post":
            box(o["x"], o["y"], 0, 0.08, 0.08, 2.2, mat("post", (0.9, 0.75, 0.1), 0.5))
            plane(o["tex"], o["x"], o["y"] - 0.05, 2.0, 0.7)
    if s["sign"]:
        plane(s["sign"]["tex"], s["sign"]["x"], back - 0.01, s["sign"]["z"], s["sign"]["w"])

    c = s["cam"]
    bpy.ops.object.camera_add(location=c["loc"])
    cam = bpy.context.object
    cam.data.lens = c["lens"]
    cam.rotation_euler = (Vector(c["look"]) - Vector(c["loc"])).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    bpy.ops.render.render(write_still=True)


for s in shots:
    build(s)
    print("rendered", s["i"], s["raw"], flush=True)
