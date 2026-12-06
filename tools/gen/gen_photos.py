"""Site photos: textures + shot list from spec.py, Blender renders them, then phone-camera finishing.

    python tools/gen/gen_photos.py            # prep -> blender -> finish
    python tools/gen/gen_photos.py --only 1,14  # re-render some shots (1-based index into spec.PHOTOS)

Every word on a nameplate, tag, crate or sign is drawn in code from spec.py, so the text in
each photo is exact and known. Output: evidence/kestrel-dc1/photos/IMG_<date>_<time>.jpg with
EXIF date/time and the device ID (PH-xx) as camera model. Free, deterministic, safe to rerun.
"""
import json, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

import spec as S

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE = os.path.join(ROOT, ".cache", "photos")
TEX = os.path.join(CACHE, "tex")
OUT = os.path.join(ROOT, "evidence", "kestrel-dc1", "photos")
BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
F = "C:/Windows/Fonts/"

ROOM_NAME = {r[1]: r[2] for r in S.ROOMS}
CATEGORY = {"SWG": "switchgear", "TX": "transformer", "GEN": "generator", "UPS": "ups", "BATT": "battery",
            "CH": "chiller", "CHWP": "pump", "CRAH": "crah"}
HEIGHT = {"switchgear": 2.2, "transformer": 2.3, "generator": 2.5, "ups": 2.0, "battery": 2.0, "chiller": 2.3,
          "pump": 0.9, "crah": 2.1}
COLOR = {"switchgear": (0.72, 0.73, 0.70), "transformer": (0.30, 0.38, 0.34), "generator": (0.80, 0.58, 0.10),
         "ups": (0.16, 0.16, 0.18), "battery": (0.12, 0.12, 0.13), "chiller": (0.80, 0.82, 0.84),
         "pump": (0.08, 0.25, 0.55), "crah": (0.90, 0.90, 0.88)}


def cat(tag):
    return CATEGORY[tag.split("-")[0]]


def fnt(name, size):
    return ImageFont.truetype(F + name, size)


def tex(name, img):
    os.makedirs(TEX, exist_ok=True)
    p = os.path.join(TEX, name + ".png")
    img.save(p)
    return p


def nameplate(tag):
    e = S.EQ[tag]
    model = S.NAMEPLATE_MODEL.get(tag, e["model"])
    img = Image.new("RGB", (900, 600), (205, 208, 210))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, 889, 589), outline=(40, 40, 40), width=6)
    for cx, cy in ((40, 40), (860, 40), (40, 560), (860, 560)):
        d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), fill=(120, 120, 120))
    d.text((70, 42), e["maker"].upper(), font=fnt("arialbd.ttf", 70), fill=(15, 15, 15))
    rows = [("MODEL", model), ("SERIAL No.", e["serial"]), ("RATING", S.RATING[model]), ("MFD", "2026-10")]
    for i, (k, v) in enumerate(rows):
        y = 150 + i * 92
        d.text((70, y + 12), k, font=fnt("arialbd.ttf", 40), fill=(20, 20, 20))
        d.text((330, y), v, font=fnt("courbd.ttf", 66), fill=(0, 0, 0))
    d.text((70, 535), "FICTIONAL SAMPLE PRODUCT", font=fnt("arial.ttf", 26), fill=(90, 90, 90))
    return tex(f"np_{tag}", img)


def tag_label(text):
    img = Image.new("RGB", (900, 260), (245, 200, 30))
    d = ImageDraw.Draw(img)
    d.rectangle((8, 8, 891, 251), outline=(0, 0, 0), width=10)
    f = fnt("bahnschrift.ttf", 170)
    w = d.textlength(text, font=f)
    d.text(((900 - w) / 2, 30), text, font=f, fill=(0, 0, 0))
    return tex(f"tag_{text.replace(' ', '_')}", img)


def room_sign(room):
    img = Image.new("RGB", (1200, 420), (20, 70, 140))
    d = ImageDraw.Draw(img)
    d.rectangle((14, 14, 1185, 405), outline=(255, 255, 255), width=8)
    f = fnt("arialbd.ttf", 190)
    w = d.textlength(room, font=f)
    d.text(((1200 - w) / 2, 30), room, font=f, fill=(255, 255, 255))
    name = ROOM_NAME[room].upper()
    f2 = fnt("arial.ttf", 70 if len(name) < 24 else 54)
    w = d.textlength(name, font=f2)
    d.text(((1200 - w) / 2, 270), name, font=f2, fill=(255, 255, 255))
    return tex(f"sign_{room}", img)


def bay_sign(bay):
    img = Image.new("RGB", (600, 600), (240, 240, 235))
    d = ImageDraw.Draw(img)
    d.rectangle((10, 10, 589, 589), outline=(200, 30, 30), width=24)
    d.text((95, 60), "STORE BAY", font=fnt("arialbd.ttf", 80), fill=(30, 30, 30))
    d.text((210, 170), bay, font=fnt("arialbd.ttf", 360), fill=(200, 30, 30))
    return tex(f"bay_{bay}", img)


def crate_stencil(tag, model=None, serial=None):
    e = dict(S.EQ[tag])
    if model:
        e["model"], e["serial"] = model, serial
    big = S.CRATE_STENCIL.get(tag, tag)
    img = Image.new("RGBA", (1000, 700), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ink = (25, 25, 25, 235)
    f = fnt("bahnschrift.ttf", 190)
    d.text(((1000 - d.textlength(big, font=f)) / 2, 20), big, font=f, fill=ink)
    lines = [f"{e['maker'].upper()}  {e['model']}", f"S/N {e['serial']}", f"{e['po']}  KESTREL DC-1", "THIS WAY UP  ^^"]
    for i, l in enumerate(lines):
        f2 = fnt("bahnschrift.ttf", 70)
        d.text(((1000 - d.textlength(l, font=f2)) / 2, 260 + i * 100), l, font=f2, fill=ink)
    return tex(f"crate_{tag}{'_' + model if model else ''}", img)


def unit(tag, x, y=0.0, plate=True, label=True, rot=0.0):
    c = cat(tag)
    w, dd = S.EQ[tag]["size"]
    if c == "chiller":
        w = 4.5  # shorter so one frame holds unit + sign
    if c in ("generator",):
        w = 5.0
    return {"type": "unit", "tag": tag, "cat": c, "x": x, "y": y, "w": w, "d": max(dd, 0.9), "h": HEIGHT[c],
            "color": COLOR[c], "plate": nameplate(tag) if plate else None,
            "label": tag_label(tag) if label else None, "rot": rot}


def crate(tag, x, y, rot=0.0, size=(1.6, 1.1, 1.2)):
    over = getattr(S, "GATE_CRATES", {}).get(tag) if tag.startswith("CRAH-30") and S.EQ[tag]["serial"] is None else None
    return {"type": "crate", "tag": tag, "x": x, "y": y, "w": size[0], "d": size[1], "h": size[2],
            "stencil": crate_stencil(tag, *(over or ())), "rot": rot}


def shot_for(i, when, device, room, kind, subjects):
    rng = random.Random(i * 7919)
    objs, cam = [], {}
    sign = {"tex": room_sign(room), "x": 0.0, "z": 3.0, "w": 1.3}
    if kind == "nameplate":
        u = unit(subjects[0], 0.0)
        objs.append(u)
        px = u["w"] / 2 - 0.75   # nameplate centre x on the front face
        sign["x"] = px + rng.uniform(-0.6, 0.2)
        sign["z"] = max(u["h"] + (1.7 if u["cat"] == "generator" else 1.05), 2.6)   # a generator is deep: lift its sign clear
        dist = {"pump": 2.2, "generator": 4.2}.get(u["cat"], 3.0)
        cam = {"loc": (px + rng.uniform(0.2, 0.7), -u["d"] / 2 - dist, 1.55 + rng.uniform(-0.1, 0.15)),
               "look": (px, 0.0, (1.25 + sign["z"]) / 2), "lens": 24}
    elif kind == "room" and subjects and subjects[0].startswith("CRAH"):
        xs = [-4.8, -1.6, 1.6, 4.8]
        slots = {"DH-201": ["CRAH-201", "CRAH-202", "CRAH-203", "CRAH-204"],
                 "DH-301": ["CRAH-301", "CRAH-302", "CRAH-303", "CRAH-304"]}[room]
        for x, t in zip(xs, slots):
            if t in subjects:
                objs.append(unit(t, x, plate=True))
            else:
                objs.append({"type": "stand", "x": x, "y": 0.0, "w": 2.5, "d": 1.0, "h": 0.45})
        sign["x"] = 0.0; sign["z"] = 3.0
        cam = {"loc": (rng.uniform(-0.5, 0.5), -9.0, 1.7), "look": (0.0, 0.0, 1.4), "lens": 24}
    elif kind == "room":  # battery room
        for k in range(5):
            objs.append({"type": "cabinet", "x": -3.2 + k * 1.6, "y": 0.0, "w": 1.5, "d": 0.9, "h": 2.0,
                         "color": COLOR["battery"]})
        objs.append({"type": "labelonly", "tex": tag_label(subjects[0]), "x": 0.0, "y": -0.46, "z": 1.75, "w": 0.9})
        sign["x"] = 2.4; sign["z"] = 2.9
        cam = {"loc": (-2.5, -6.0, 1.6), "look": (0.4, 0.0, 1.5), "lens": 24}
    elif kind == "crates":
        for k, t in enumerate(subjects):
            objs.append(crate(t, (-0.4 if len(subjects) == 1 else -2.2 + k * 2.2) + rng.uniform(-0.15, 0.15), rng.uniform(-0.3, 0.3),
                              rot=rng.uniform(-8, 8)))
        if room == "G-03":
            objs.append({"type": "post", "tex": bay_sign("C"), "x": 3.9, "y": 0.6})
            sign = None
        else:
            sign["x"] = -3.5; sign["z"] = 3.2
        cam = {"loc": (rng.uniform(-1.0, 1.0), -6.2, 1.75), "look": (0.0, 0.0, 0.8), "lens": 26}
    elif kind == "crate":
        objs.append(crate(subjects[0], 0.0, 0.0, size=(4.6, 1.9, 2.3)))
        objs.append(crate("GEN-02", 5.3, 0.9, size=(4.6, 1.9, 2.3)))
        sign["x"] = -2.8; sign["z"] = 3.2
        cam = {"loc": (1.2, -6.0, 1.7), "look": (0.0, 0.0, 1.4), "lens": 24}
    elif kind == "units":   # a few units set side by side, tag labels facing the camera
        n = len(subjects)
        for k, t in enumerate(subjects):
            objs.append(unit(t, (k - (n - 1) / 2) * 2.4, plate=True))
        sign["x"] = -0.2; sign["z"] = 2.4
        cam = {"loc": (rng.uniform(-0.3, 0.3), -4.6, 1.5), "look": (0.0, 0.0, 1.0), "lens": 24}
    elif kind == "bare":   # an empty room: only the sign and a cable tray
        objs.append({"type": "tray", "x": 0.0, "y": 0.0})
        sign["x"] = 0.8; sign["z"] = 1.85
        cam = {"loc": (0.6, -5.5, 1.6), "look": (0.0, 0.0, 1.3), "lens": 24}
    elif kind == "empty":
        objs.append({"type": "plinth", "x": 0.0, "y": 0.0, "w": 2.4, "d": 1.4, "h": 0.25})
        objs.append({"type": "pipestub", "x": -0.6, "y": 0.0})
        objs.append({"type": "pipestub", "x": 0.6, "y": 0.0})
        sign["x"] = 0.0; sign["z"] = 2.6
        cam = {"loc": (0.8, -5.0, 1.65), "look": (0.0, 0.0, 1.0), "lens": 26}
    outdoor = room in ("G-01", "T-101", "Y-101", "G-03")
    stamp = when.replace("-", "").replace(":", "").replace(" ", "_") + "00"
    return {"i": i, "stamp": stamp, "when": when, "device": device, "room": room, "kind": kind,
            "objects": objs, "sign": sign, "cam": cam, "outdoor": outdoor, "seed": i,
            "raw": os.path.join(CACHE, "raw", f"{i:02d}.png")}


def finish(shot):
    """Phone-camera look: slight tilt, noise, vignette, JPEG, EXIF."""
    rng = random.Random(shot["i"])
    img = Image.open(shot["raw"]).convert("RGB")
    img = img.rotate(rng.uniform(-1.8, 1.8), resample=Image.BICUBIC, expand=False)
    w, h = img.size
    img = img.crop((24, 18, w - 24, h - 18)).resize((w, h), Image.LANCZOS)
    img = ImageEnhance.Contrast(img).enhance(rng.uniform(0.95, 1.08))
    img = ImageEnhance.Color(img).enhance(rng.uniform(0.92, 1.05))
    noise = Image.effect_noise((w, h), 22).convert("RGB")
    img = Image.blend(img, noise, 0.035)
    vign = Image.radial_gradient("L").resize((w, h)).point(lambda v: 255 - int(v * 0.35))
    img = Image.composite(img, Image.new("RGB", (w, h), (0, 0, 0)), vign)
    exif = Image.Exif()
    exif[0x010F] = "SiteCam"
    exif[0x0110] = shot["device"]
    exif[0x0132] = shot["when"].replace("-", ":") + ":00"
    ifd = exif.get_ifd(0x8769)
    ifd[0x9003] = shot["when"].replace("-", ":") + ":00"
    ifd[0x9011] = "+05:30"
    os.makedirs(OUT, exist_ok=True)
    name = f"IMG_{shot['stamp']}.jpg"
    img.save(os.path.join(OUT, name), quality=86, exif=exif)
    return name


def missions():
    """Render the demo mission photos to assets/mission_photos/ (they are uploaded from the phone in the demo)."""
    global OUT
    OUT = os.path.join(ROOT, "assets", "mission_photos")
    shots = [shot_for(100 + i, *p) for i, p in enumerate(S.MISSION_PHOTOS)]
    os.makedirs(os.path.join(CACHE, "raw"), exist_ok=True)
    plan = os.path.join(CACHE, "shots.json")
    json.dump(shots, open(plan, "w"), indent=1)
    subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.join(os.path.dirname(__file__), "blender_scene.py"), "--", plan], check=True)
    for s in shots:
        print(s["room"], "->", finish(s))


def gate():
    """Storyboard A demo: the load photos for tickets DT-0462, DT-0465, DT-0466 (assets/gate_demo/)."""
    global OUT
    OUT = os.path.join(ROOT, "assets", "gate_demo")
    shots = [shot_for(200, *S.GATE_PHOTO)] + [shot_for(201 + i, *g["photo"]) for i, g in enumerate(S.GATE_MORE)]
    os.makedirs(os.path.join(CACHE, "raw"), exist_ok=True)
    plan = os.path.join(CACHE, "shots.json")
    json.dump(shots, open(plan, "w"), indent=1)
    subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.join(os.path.dirname(__file__), "blender_scene.py"), "--", plan], check=True)
    for s in shots:
        print(s["room"], "->", finish(s))


def main():
    if "--missions" in sys.argv:
        return missions()
    if "--gate" in sys.argv:
        return gate()
    only = {int(x) for x in sys.argv[sys.argv.index("--only") + 1].split(",")} if "--only" in sys.argv else None
    shots = [shot_for(i, *p) for i, p in enumerate(S.PHOTOS, 1)]
    todo = [s for s in shots if only is None or s["i"] in only]
    os.makedirs(os.path.join(CACHE, "raw"), exist_ok=True)
    plan = os.path.join(CACHE, "shots.json")
    json.dump(todo, open(plan, "w"), indent=1)
    script = os.path.join(os.path.dirname(__file__), "blender_scene.py")
    subprocess.run([BLENDER, "-b", "--factory-startup", "-P", script, "--", plan], check=True)
    for s in todo:
        print(s["i"], s["room"], s["kind"], ",".join(o.get("tag", "") for o in s["objects"] if o.get("tag")), "->", finish(s))


if __name__ == "__main__":
    main()
