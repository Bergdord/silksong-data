# -*- coding: utf-8 -*-
"""Rebuild 图片/名单.csv from name_map + units + files on disk."""
import csv
import json
import os
import re

WORK = r"E:\blender\丝之歌"
OUT = os.path.join(WORK, "图片")

nmap = json.load(open(os.path.join(WORK, "dump", "name_map.json"), encoding="utf-8"))["mapping"]


def sanitize(s):
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', "", s).strip().rstrip(".")
    return s or "unnamed"


rows = []
for sub in ("怪物", "NPC", "其他"):
    d = os.path.join(OUT, sub)
    if not os.path.isdir(d):
        continue
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".png"):
            continue
        stem = fn[:-4]
        # find unit by chinese display name
        uname = None
        for u, m in nmap.items():
            zh = m.get("zh") or m.get("en")
            en = m.get("en") or u
            if stem in (sanitize(zh or ""), sanitize(f"{zh}（{en}）" if zh and en else ""),
                        sanitize(f"{zh}（{en}） 2" if zh and en else "")):
                uname = u
                break
        if uname is None:
            # fallback: match by english name
            for u, m in nmap.items():
                en = m.get("en") or u
                if stem == en.replace(" Anim", ""):
                    uname = u
                    break
        zh = en = ap = ""
        if uname:
            m = nmap[uname]
            zh = m.get("zh") or ""
            en = m.get("en") or uname
            safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", uname)
            uj = os.path.join(WORK, "dump", "units", safe + ".json")
            if os.path.exists(uj):
                ap = json.load(open(uj, encoding="utf-8")).get("assetPath", "")
        rows.append({"分类": sub, "中文名": zh, "英文名": en, "文件": fn, "来源": ap})

with open(os.path.join(OUT, "名单.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=["分类", "中文名", "英文名", "文件", "来源"])
    w.writeheader()
    w.writerows(rows)
print("rows:", len(rows))
