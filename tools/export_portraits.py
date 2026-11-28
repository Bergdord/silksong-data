# -*- coding: utf-8 -*-
"""Export one 'main image' portrait per unit, named in Chinese.

Frame choice: first visible frame of 'Idle' clip (else first clip).
Output: 图片/<怪物|NPC|其他>/<中文名>.png  (640x640 transparent PNG)
Plus 图片/名单.csv index.
"""
import csv
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_blends as B  # noqa: E402
import bpy  # noqa: E402
from math import radians  # noqa: E402
import mathutils  # noqa: E402

WORK = r"E:\blender\丝之歌"
UNITS = os.path.join(WORK, "dump", "units")
OUT = os.path.join(WORK, "图片")
RES = 640

# units whose Idle frames are effect art: use a specific sprite instead
MANUAL_SPRITE = {
    "Hornet Boss Anim": "stun_ground0000",
}


def sanitize(name):
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', "", name).strip().rstrip(".")
    return s or "unnamed"


def pick_clip(d):
    clips = d.get("clips") or []
    if not clips:
        return None
    exact = [c for c in clips if (c.get("name") or "").strip().lower() == "idle"]
    starts = [c for c in clips if (c.get("name") or "").strip().lower().startswith("idle")]
    cont = [c for c in clips if "idle" in (c.get("name") or "").lower()]
    return (exact or starts or cont or clips)[0]


def first_valid_frame(d, clip):
    sprite_keys = {(c["key"], i) for c in d["collections"] for i in range(len(c["sprites"]))}
    for fr in clip.get("frames") or []:
        coll = fr.get("coll")
        sid = fr.get("spriteId", -1)
        if coll is None or sid < 0:
            continue
        if (coll, sid) in sprite_keys:
            return (coll, sid)
    return None


def main():
    nmap = json.load(open(os.path.join(WORK, "dump", "name_map.json"), encoding="utf-8"))["mapping"]
    files = sorted(glob.glob(os.path.join(UNITS, "*.json")))
    filt = ""
    if "--" in sys.argv:
        rest = sys.argv[sys.argv.index("--") + 1:]
        if rest:
            filt = rest[0]
    if filt:
        files = [f for f in files if filt.lower() in os.path.basename(f).lower()]
    print(f"exporting portraits for {len(files)} units", flush=True)

    used = {"怪物": set(), "NPC": set(), "其他": set()}
    rows = []
    ok = fail = 0
    for i, fp in enumerate(files):
        base = os.path.splitext(os.path.basename(fp))[0]
        try:
            d = json.load(open(fp, encoding="utf-8"))
            name = d["name"]
            ap = d.get("assetPath", "")
            cat_folder = ap.split("/")[2] if len(ap.split("/")) > 3 else "(root)"
            sub = ("怪物" if cat_folder in ("Hornet Enemies", "Enemies", "Bosses")
                   else "NPC" if cat_folder in ("Hornet NPCs", "NPC") else "其他")
            nm = nmap.get(name) or {}
            zh = nm.get("zh") or nm.get("en") or base
            disp = sanitize(zh)
            if disp in used[sub]:
                disp2 = sanitize(f"{zh}（{nm.get('en') or base}）")
                if disp2 in used[sub]:
                    n = 2
                    while f"{disp2} {n}" in used[sub]:
                        n += 1
                    disp2 = f"{disp2} {n}"
                disp = disp2
            used[sub].add(disp)

            B.reset()
            scene = bpy.context.scene
            scene.render.fps = 60
            try:
                scene.view_settings.view_transform = "Standard"
            except Exception:
                pass
            cache = {"images": {}, "mats": {}}
            multi = len(d["collections"]) > 1
            sprite_obj = {}
            for ci, coll in enumerate(d["collections"]):
                cname = (coll.get("name") or f"coll{ci}").replace(" Cln.prefab", "")
                for si, spr in enumerate(coll["sprites"]):
                    key = (coll["key"], si)
                    base_n = spr.get("name") or f"spr{si}"
                    obj_name = f"c{ci}_{base_n}" if multi else base_n
                    if spr.get("complex") or not spr.get("positions") or not spr.get("indices"):
                        continue
                    matid = spr.get("materialId", 0) or 0
                    tsz = coll.get("texSizes")[matid] if coll.get("texSizes") else None
                    me = B.build_mesh("M_" + obj_name, spr, tsz)
                    obj = bpy.data.objects.new(obj_name, me)
                    obj.hide_viewport = True
                    obj.hide_render = True
                    rel = coll["textures"][matid] if coll.get("textures") else None
                    if rel:
                        obj.data.materials.append(B.get_material(cname, rel, cache))
                    scene.collection.objects.link(obj)
                    sprite_obj[key] = obj

            clip = pick_clip(d)
            key = first_valid_frame(d, clip) if clip else None
            if name in MANUAL_SPRITE:
                found = None
                for c2 in d["collections"]:
                    for i2, s2 in enumerate(c2["sprites"]):
                        if s2.get("name") == MANUAL_SPRITE[name]:
                            found = (c2["key"], i2)
                            break
                    if found:
                        break
                if found:
                    key = found
            if key is None:
                for c2 in d.get("clips") or []:
                    key = first_valid_frame(d, c2)
                    if key:
                        break
            if key is None or key not in sprite_obj:
                print("NOFRAME", base, flush=True)
                fail += 1
                continue
            obj = sprite_obj[key]
            obj.hide_viewport = False
            obj.hide_render = False

            # fit camera to sprite bbox
            xs = [v.co[0] for v in obj.data.vertices]
            ys = [v.co[2] for v in obj.data.vertices]  # blender z = unity y
            cx = (min(xs) + max(xs)) / 2
            cz = (min(ys) + max(ys)) / 2
            span = max(max(xs) - min(xs), max(ys) - min(ys), 0.001) * 1.14
            cam_data = bpy.data.cameras.new("Cam")
            cam_data.type = "ORTHO"
            cam_data.ortho_scale = span
            cam = bpy.data.objects.new("Cam", cam_data)
            cam.location = (cx, -30.0, cz)
            cam.rotation_euler = (radians(90.0), 0.0, 0.0)
            scene.collection.objects.link(cam)
            scene.camera = cam
            scene.render.resolution_x = RES
            scene.render.resolution_y = RES
            scene.render.film_transparent = True
            try:
                scene.render.engine = "BLENDER_EEVEE_NEXT"
            except Exception:
                try:
                    scene.render.engine = "BLENDER_EEVEE"
                except Exception:
                    scene.render.engine = "CYCLES"
            outdir = os.path.join(OUT, sub)
            os.makedirs(outdir, exist_ok=True)
            outp = os.path.join(outdir, disp + ".png")
            scene.render.filepath = outp
            bpy.ops.render.render(write_still=True)
            ok += 1
            rows.append({"分类": sub, "中文名": zh if nm.get("zh") else "",
                         "英文名": nm.get("en") or base, "文件": os.path.basename(outp),
                         "来源": ap})
            if i % 25 == 0 or i == len(files) - 1:
                print(f"[{i+1}/{len(files)}] {disp}.png", flush=True)
        except Exception as e:
            fail += 1
            import traceback
            print("FAIL", base, type(e).__name__, str(e)[:150], flush=True)
            traceback.print_exc()
            B.reset()
    # index csv
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "名单.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["分类", "中文名", "英文名", "文件", "来源"])
        w.writeheader()
        w.writerows(rows)
    print(f"DONE ok={ok} fail={fail}", flush=True)


if __name__ == "__main__":
    main()
