# -*- coding: utf-8 -*-
"""Decrypt localization TextAssets and build EN->CN name mapping for units.

Key: UKu52ePUBwetZ9wNX88o54dnfKRu0T1l (AES-256-ECB, base64 payload).
Outputs dump/name_map.json: {unitName: {"zh": ..., "en": ..., "matched": bool}}
"""
import base64
import json
import os
import re
import unicodedata
import xml.etree.ElementTree as ET

from Crypto.Cipher import AES
import UnityPy
import UnityPy.config as cfg

cfg.FALLBACK_UNITY_VERSION = "6000.0.0f1"

RES = (r"E:\SteamLibrary\steamapps\common\Hollow Knight Silksong"
       r"\Hollow Knight Silksong_Data\resources.assets")
KEY = b"UKu52ePUBwetZ9wNX88o54dnfKRu0T1l"
DUMP = r"E:\blender\丝之歌\dump"


def read_topics():
    out = {}
    env = UnityPy.load(RES)
    for o in env.objects:
        if o.type.name != "TextAsset":
            continue
        t = o.read()
        name = t.m_Name
        s = t.m_Script
        if isinstance(s, (bytes, bytearray)):
            s = s.decode("utf-8", "replace")
        s = s.strip()
        if not re.fullmatch(r"[A-Za-z0-9+/=\s]+", s[:200] if len(s) >= 200 else s):
            continue
        try:
            data = base64.b64decode(s)
        except Exception:
            continue
        try:
            pt = AES.new(KEY, AES.MODE_ECB).decrypt(data)
        except Exception:
            continue
        # PKCS7 unpad
        n = pt[-1] if pt else 0
        if 1 <= n <= 16 and pt[-n:] == bytes([n]) * n:
            pt = pt[:-n]
        if not pt.startswith(b"<entries"):
            continue
        pt = pt.rstrip(b"\n\x00").rstrip(b"\n")
        try:
            xml = pt.decode("utf-8")
            root = ET.fromstring(xml)
        except Exception as e:
            if "Journal" in name:
                print("XMLFAIL", name, e)
            continue
        entries = {}
        for e in root.findall("entry"):
            nm = e.get("name")
            if nm:
                entries[nm] = (e.text or "").strip()
        out[name] = entries
    return out


def norm(s):
    s = s.strip().lower()
    s = re.sub(r"[_\-]+", " ", s)
    s = re.sub(r"[^a-z0-9 ]+", "", s)
    s = re.sub(r"\s+", " ", s)
    return s


def main():
    topics = read_topics()
    print("decrypted topics:", len(topics))
    en_j = topics.get("EN_Journal", {})
    zh_j = topics.get("ZH_Journal", {})
    en_names = {k[5:]: v for k, v in en_j.items() if k.startswith("NAME_")}
    zh_names = {k[5:]: v for k, v in zh_j.items() if k.startswith("NAME_")}
    print("EN name entries:", len(en_names), "ZH name entries:", len(zh_names))
    for k in list(en_names)[:12]:
        print(" ", k, "=", en_names[k], "->", zh_names.get(k))

    # unit list
    units = {}
    for fn in sorted(os.listdir(os.path.join(DUMP, "units"))):
        if fn.endswith(".json"):
            d = json.load(open(os.path.join(DUMP, "units", fn), encoding="utf-8"))
            units[d["name"]] = fn

    bynorm = {norm(k): k for k in en_names}
    mapping = {}
    matched = 0
    for uname in units:
        base = re.sub(r"\s*Anim$", "", uname)
        n = norm(base)
        jid = bynorm.get(n)
        zh = zh_names.get(jid) if jid else None
        en = en_names.get(jid) if jid else None
        if zh:
            matched += 1
        mapping[uname] = {"zh": zh, "en": en or base, "jid": jid}
    print(f"units: {len(units)} matched: {matched}")
    unmapped = [u for u, m in mapping.items() if not m["zh"]]
    print("unmapped sample:", unmapped[:25])
    with open(os.path.join(DUMP, "name_map.json"), "w", encoding="utf-8") as fh:
        json.dump({"topics": list(topics.keys()), "mapping": mapping}, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
