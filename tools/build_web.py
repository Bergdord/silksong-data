# -*- coding: utf-8 -*-
"""Build web viewer data: slim per-unit JSONs, index.json, gallery thumbnails.

Output (under 丝之歌/web/):
  data/index.json      - unit list: {id, zh, en, cat, thumb, data, src, texCount}
  data/units/<id>.json - slim unit data
  thumbs/<id>.png      - 192px gallery thumbnails
"""
import glob
import json
import os
import re

from PIL import Image

WORK = r"E:\blender\丝之歌"
UNITS = os.path.join(WORK, "dump", "units")
WEB = os.path.join(WORK, "web")
IMG = os.path.join(WORK, "图片")


def sanitize(s):
    s = re.sub(r"[^A-Za-z0-9_.-]+", "_", s)
    return s


def main():
    os.makedirs(os.path.join(WEB, "data", "units"), exist_ok=True)
    os.makedirs(os.path.join(WEB, "thumbs"), exist_ok=True)
    nmap = json.load(open(os.path.join(WORK, "dump", "name_map.json"), encoding="utf-8"))
    index = []
    files = sorted(glob.glob(os.path.join(UNITS, "*.json")))
    for fp in files:
        base = os.path.splitext(os.path.basename(fp))[0]
        d = json.load(open(fp, encoding="utf-8"))
        name = d["name"]
        nm = nmap.get(name) or {}
        zh = nm.get("zh") or ""
        en = nm.get("en") or re.sub(r"\s*Anim$", "", name)
        cat = nm.get("cat") or "其他"          # Boss / 小怪 / NPC / 其他
        boss = cat == "Boss"
        ap = d.get("assetPath", "")

        # global texture list
        texs = []
        colls = []
        for c in d["collections"]:
            for t in c.get("textures") or []:
                if t and t not in texs:
                    texs.append(t)
            sprites = []
            for s in c["sprites"]:
                q = []
                for p in s["positions"]:
                    q.extend((round(p["x"], 4), round(p["y"], 4)))
                uv = s.get("uvs") or []
                for u in uv:
                    q.extend((round(u["x"], 5), round(u["y"], 5)))
                sprites.append(q)
            colls.append({"tex0": None, "sp": sprites})
        # map materialId -> global texture index per collection (use first texture of mat)
        for ci, c in enumerate(d["collections"]):
            t0 = (c.get("textures") or [None])[0]
            colls[ci]["tex0"] = texs.index(t0) if t0 in texs else -1

        clips = []
        for clip in d["clips"]:
            frs = []
            for fr in clip["frames"]:
                coll = fr.get("coll")
                sid = fr.get("spriteId", -1)
                if coll is None or sid < 0:
                    frs.append([-1, -1])
                else:
                    ci = next((i for i, c2 in enumerate(d["collections"]) if c2["key"] == coll), -1)
                    frs.append([ci, sid])
            clips.append({"n": clip.get("name"), "fps": clip.get("fps") or 12,
                          "w": clip.get("wrapMode", 0), "f": frs})

        out = {"name": name, "zh": zh, "en": en, "cat": cat, "src": ap,
               "tex": texs, "colls": colls, "clips": clips}
        upath = os.path.join(WEB, "data", "units", base + ".json")
        with open(upath, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))

        # thumbnail from portrait (portraits were exported under old folders)
        thumb_rel = None
        sub = "怪物" if cat in ("Boss", "小怪") else ("NPC" if cat == "NPC" else "其他")
        disp = zh or en
        # find existing portrait: try sanitized stem variants
        pdir = os.path.join(IMG, sub)
        cand = None
        for fn in os.listdir(pdir):
            if fn[:-4] == (zh or en) or fn[:-4].startswith(f"{zh}（"):
                cand = os.path.join(pdir, fn)
                break
        if cand:
            img = Image.open(cand)
            img.thumbnail((192, 192), Image.LANCZOS)
            tpath = os.path.join(WEB, "thumbs", base + ".png")
            img.save(tpath)
            thumb_rel = f"thumbs/{base}.png"
        index.append({"id": base, "zh": zh, "en": en, "cat": cat,
                      "thumb": thumb_rel, "data": f"data/units/{base}.json",
                      "src": ap, "nclips": len(clips), "nspr": sum(len(c['sp']) for c in colls)})
    with open(os.path.join(WEB, "data", "index.json"), "w", encoding="utf-8") as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(",", ":"))
    print("units:", len(index))


if __name__ == "__main__":
    main()
