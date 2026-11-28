# -*- coding: utf-8 -*-
"""Final EN->CN name mapping with prioritized strategies.

Priority: manual overrides > exact journal key > fuzzy > prefix/suffix variants.
Writes dump/name_map.json
"""
import difflib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
from extract_names import read_topics, norm  # noqa: E402

DUMP = r"E:\blender\丝之歌\dump"

# well-known names confirmed via ZH_General / ZH_Titles / game usage
MANUAL = {
    "Hornet Boss": "大黄蜂",
    "Hornet Strung Up": "大黄蜂",
    "Mantis Lords": "螳螂领主",
    "Garmond NPC": "加蒙德",
    "Garmond Black Threaded": "失心加蒙德",
    "Seth NPC": "赛斯",
    "Seth Stand NPC": "赛斯",
    "Shakra Rest": "沙克拉",
    "Flower Boss": "尼莱斯",
}


def main():
    topics = read_topics()
    en_j = topics.get("EN_Journal", {})
    zh_j = topics.get("ZH_Journal", {})
    en_names = {k[5:]: v for k, v in en_j.items() if k.startswith("NAME_")}
    zh_names = {k[5:]: v for k, v in zh_j.items() if k.startswith("NAME_")}
    bynorm = {norm(k): k for k in en_names}

    units = {}
    for fn in sorted(os.listdir(os.path.join(DUMP, "units"))):
        if fn.endswith(".json"):
            d = json.load(open(os.path.join(DUMP, "units", fn), encoding="utf-8"))
            units[d["name"]] = d.get("assetPath", "")

    keys_n = list(bynorm.keys())
    mapping = {}
    matched = 0
    for uname in units:
        base = re.sub(r"\s*Anim$", "", uname)
        n = norm(base)
        zh = None
        jid = None
        en = None
        if base in MANUAL:
            zh = MANUAL[base]
        else:
            jid = bynorm.get(n)
            if jid:
                zh, en = zh_names.get(jid), en_names.get(jid)
            else:
                close = difflib.get_close_matches(n, keys_n, n=1, cutoff=0.8)
                if close:
                    jid = bynorm[close[0]]
                    zh, en = zh_names.get(jid), en_names.get(jid)
            if not zh:
                # variant matching: prefix or suffix either way, min 5 chars
                best = None
                for kn, k in bynorm.items():
                    if len(kn) < 4 or len(n) < 4:
                        continue
                    if n.startswith(kn) or kn.startswith(n) or n.endswith(kn) or kn.endswith(n):
                        if best is None or len(kn) > len(norm(best)):
                            best = k
                if best:
                    jid = best
                    zh, en = zh_names.get(jid), en_names.get(jid)
                    mapping[uname] = {"zh": zh, "en": en or base, "jid": jid, "variant": base}
                    if zh:
                        matched += 1
                    continue
        if zh:
            matched += 1
        mapping[uname] = {"zh": zh, "en": en or base, "jid": jid}

    print(f"units: {len(units)} with zh: {matched}")
    unmapped = [u for u, m in mapping.items() if not m["zh"]]
    mons = [u for u in unmapped
            if units[u].split("/")[2] in ("Hornet Enemies", "Enemies", "Bosses")]
    print("unmapped monsters:", len(mons))
    for u in mons:
        print("  ", u)
    with open(os.path.join(DUMP, "name_map.json"), "w", encoding="utf-8") as fh:
        json.dump({"topics": list(topics.keys()), "mapping": mapping}, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
