# -*- coding: utf-8 -*-
"""Match monster/NPC units against title keys -> boss candidates + zh names."""
import json
import os
import re
import sys

sys.path.insert(0, r"E:\blender\丝之歌\tools")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
from extract_names import read_topics, norm  # noqa: E402

DUMP = r"E:\blender\丝之歌\dump"
topics = read_topics()
en_t = topics.get("EN_Titles", {})
zh_t = topics.get("ZH_Titles", {})

SUF = (r"_(MAIN|SUB|SUPER|BT|BC|NPC|TALK|MEET|FAIL|WIN|ALT|OLD|NEW|INTRO|OUTRO|Q|P\d|0\d|DEFEATED)$")
tgroups = {}
for k in en_t:
    base = re.sub(SUF, "", k)
    tgroups.setdefault(norm(base), base)
tnorm2zh = {}
for kn, base in tgroups.items():
    zhv = zh_t.get(base + "_MAIN") or zh_t.get(base + "_SUB") or zh_t.get(base) or ""
    tnorm2zh[kn] = (base, zhv)

nmap = json.load(open(os.path.join(DUMP, "name_map.json"), encoding="utf-8"))["mapping"]
units = {}
for fn in sorted(os.listdir(os.path.join(DUMP, "units"))):
    if fn.endswith(".json"):
        d = json.load(open(os.path.join(DUMP, "units", fn), encoding="utf-8"))
        units[d["name"]] = d.get("assetPath", "")

for uname in sorted(units):
    ap = units[uname]
    catf = ap.split("/")[2] if len(ap.split("/")) > 3 else "(root)"
    if catf not in ("Hornet Enemies", "Enemies", "Bosses", "Hornet NPCs", "NPC"):
        continue
    base = re.sub(r"\s*Anim$", "", uname)
    n = norm(base)
    m = nmap.get(uname, {})
    hit = None
    if n in tnorm2zh:
        hit = tnorm2zh[n]
    else:
        for kn, v in tnorm2zh.items():
            if len(kn) >= 5 and (n.startswith(kn) or kn.startswith(n) or n.endswith(kn) or kn.endswith(n)):
                hit = v
                break
    if hit:
        tag = "TITLE"
        print(f"{tag} {uname:36s} -> {hit[0]:28s} zh_title={hit[1]!r:16s} zh_map={m.get('zh')!r}")
