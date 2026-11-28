# -*- coding: utf-8 -*-
"""Full bundle scan: CAB->bundle map, containers, object type counts.
Usage: python -I scan_all.py <out_json>
"""
import json
import os
import sys
import time

import UnityPy
import UnityPy.config as cfg

cfg.FALLBACK_UNITY_VERSION = "6000.0.0f1"

BASE = (r"E:\SteamLibrary\steamapps\common\Hollow Knight Silksong"
        r"\Hollow Knight Silksong_Data\StreamingAssets\aa\StandaloneWindows64")


def main():
    out = sys.argv[1]
    files = sorted(f for f in os.listdir(BASE) if f.endswith(".bundle"))
    cab_map = {}      # CAB-xxx -> bundle file
    containers = {}   # bundle file -> {assetPath: {file_id, path_id}}
    type_counts = {}  # bundle file -> {typeName: count}
    t0 = time.time()
    for i, fn in enumerate(files):
        try:
            env = UnityPy.load(os.path.join(BASE, fn))
        except Exception as e:
            print("LOADFAIL", fn, type(e).__name__)
            continue
        cabs = []
        for obj in env.objects:
            tn = obj.type.name
            type_counts.setdefault(fn, {}).setdefault(tn, 0)
            type_counts[fn][tn] += 1
            if tn == "AssetBundle":
                try:
                    ab = obj.read()
                    cont = {}
                    for k, v in ab.m_Container:
                        ptr = v.asset
                        cont[k] = {
                            "fid": getattr(ptr, "file_id", getattr(ptr, "m_FileID", 0)),
                            "pid": getattr(ptr, "path_id", getattr(ptr, "m_PathID", 0)),
                        }
                    containers[fn] = cont
                except Exception as e:
                    print("ABFAIL", fn, type(e).__name__)
        # inner CAB names
        stack = list(env.files.values())
        while stack:
            f = stack.pop()
            for k in getattr(f, "files", {}) or {}:
                cabs.append(k)
            if getattr(f, "files", None):
                stack.extend(f.files.values())
        for c in cabs:
            cab_map.setdefault(c, fn)
        if i % 100 == 0:
            print(f"{i}/{len(files)}  {time.time()-t0:.1f}s", flush=True)
    data = {
        "cab_map": cab_map,
        "containers": containers,
        "type_counts": type_counts,
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)
    print("DONE", time.time() - t0, "s; cabs:", len(cab_map))


if __name__ == "__main__":
    main()
