# -*- coding: utf-8 -*-
"""Mine ZH_Titles keys for boss classification and extra NPC names."""
import json
import re
import sys

sys.path.insert(0, r"E:\blender\丝之歌\tools")
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
from extract_names import read_topics, norm  # noqa: E402

topics = read_topics()
en_t = topics.get("EN_Titles", {})
zh_t = topics.get("ZH_Titles", {})

# group title keys by base (strip _MAIN/_SUB/_SUPER/_BT/_BC/_NPC/_01...)
groups = {}
for k in en_t:
    base = re.sub(r"_(MAIN|SUB|SUPER|BT|BC|NPC|TALK|MEET|FAIL|WIN|ALT|OLD|NEW|INTRO|OUTRO|Q|P\d|0\d)$", "", k)
    groups.setdefault(base, []).append(k)

print("title groups:", len(groups))
for base in sorted(groups)[:80]:
    zhv = zh_t.get(base + "_MAIN") or zh_t.get(base + "_SUB") or ""
    print(f"  {base:42s} zh={zhv[:20]!r}")
