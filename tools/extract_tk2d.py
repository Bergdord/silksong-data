# -*- coding: utf-8 -*-
"""Extract tk2d sprite collections + sprite animations from Silksong bundles.

Per animation library (= one creature/prop unit):
  - dump/units/<Unit>.json  : sprites (quad verts/tris/uvs), materials, clips
  - texture/<Unit>/xxx.png  : atlas textures (alpha-unpremultiplied if needed)

Usage: python -I extract_tk2d.py [unit_filter]
"""
import json
import os
import re
import sys
import time

import UnityPy
import UnityPy.config as cfg

cfg.FALLBACK_UNITY_VERSION = "6000.0.0f1"

BASE = (r"E:\SteamLibrary\steamapps\common\Hollow Knight Silksong"
        r"\Hollow Knight Silksong_Data\StreamingAssets\aa\StandaloneWindows64")
WORK = r"E:\blender\丝之歌"
DUMP = os.path.join(WORK, "dump")
TEXDIR = os.path.join(WORK, "texture")

_env_cache = {}


def load_bundle(name):
    if name not in _env_cache:
        _env_cache[name] = UnityPy.load(os.path.join(BASE, name))
    return _env_cache[name]


def get_file(env, bundle_name):
    """Return the main SerializedFile of a bundle env."""
    for f in env.files.values():
        for g in (f.files or {}).values():
            if hasattr(g, "externals"):
                return g
        if hasattr(f, "externals"):
            return f
    raise RuntimeError("no serialized file in " + bundle_name)


def resolve_ptr(cab_map, bundle_name, fid, pid):
    """Resolve {m_FileID, m_PathID} -> (bundle_file, path_id). None if same-file.

    fileID==0 -> same file; 1..n -> externals[n-1] CAB -> bundle via cab_map.
    """
    if fid == 0:
        return None, pid
    env = load_bundle(bundle_name)
    sf = get_file(env, bundle_name)
    ext = sf.externals[fid - 1]
    cab = ext.path.rsplit("/", 1)[-1]  # archive:/CAB-xxx/CAB-xxx -> CAB-xxx
    target = cab_map.get(cab)
    if target is None:
        raise KeyError(f"cab {cab} not in map (from {bundle_name})")
    return target, pid


class Collection:
    def __init__(self, bundle, pid, data, gname):
        self.bundle = bundle
        self.pid = pid
        self.name = gname
        self.data = data
        self.premult = bool(data.get("premultipliedAlpha", 0))
        mats = data.get("materials") or []
        if not mats:
            m = data.get("material")
            mats = [m] if m and m.get("m_PathID", 0) else []
        self.mat_ptrs = [(m.get("m_FileID", 0), m.get("m_PathID", 0)) for m in mats]
        self.materials = []   # [{texture: (bundle,pid) or None}]
        self.textures = []    # per material: exported png relpath
        self.tex_sizes = []   # per material: (w,h) or None

    def resolve_materials(self, cab_map, tex_exporter):
        mb = load_bundle(self.bundle)
        for fid, pid in self.mat_ptrs:
            tex_ptr = None
            if pid:
                tb, tpid = (None, pid) if fid == 0 else resolve_ptr(cab_map, self.bundle, fid, pid)
                benv = load_bundle(tb) if tb else mb
                for o in benv.objects:
                    if o.path_id == tpid and o.type.name == "Material":
                        try:
                            md = o.read_typetree()
                        except Exception:
                            break
                        texs = md.get("m_SavedProperties", {}).get("m_TexEnvs", [])
                        for kv in texs:
                            if isinstance(kv, (list, tuple)):
                                nm, props = kv[0], kv[1]
                            else:
                                nm, props = kv.get("first"), (kv.get("second") or {})
                            if not isinstance(props, dict):
                                continue
                            if nm not in ("_MainTex", "mainTex", "_MainTexName"):
                                continue
                            p = props.get("m_Texture") or props
                            if p.get("m_PathID", 0):
                                tb2, pid2 = (None, p["m_PathID"]) if p.get("m_FileID", 0) == 0 \
                                    else resolve_ptr(cab_map, tb or self.bundle, p["m_FileID"], p["m_PathID"])
                                tex_ptr = (tb2 if tb2 else (tb or self.bundle), pid2)
                            if tex_ptr:
                                break
                        break
            self.materials.append({"texture": tex_ptr})
            rel = tex_exporter(tex_ptr) if tex_ptr else None
            self.textures.append(rel)
            self.tex_sizes.append(tex_exporter.sizes.get(tex_ptr) if (tex_ptr and rel) else None)

    def sprites(self):
        """Return list of sprite dicts with quad geometry."""
        out = []
        for s in self.data.get("spriteDefinitions", []):
            idx = s.get("indices") or []
            out.append({
                "name": s.get("name"),
                "positions": s.get("positions"),
                "indices": idx,
                "uvs": s.get("uvs"),            # pixel coords in atlas (y-up)
                "uvLocal": s.get("normalizedUvs"),  # 0-1 within sprite rect
                "materialId": s.get("materialId", 0),
                "flipped": s.get("flipped", 0),
                "complex": bool(s.get("complexGeometry", 0)),
                "colliderVerts": s.get("colliderVertices"),
                "colliderTris": s.get("colliderIndicesFwd"),
            })
        return out


class TexExporter:
    def __init__(self, outdir):
        self.outdir = outdir
        self.done = {}  # (bundle,pid) -> relpath
        self.sizes = {}  # (bundle,pid) -> (w,h)
        self.fails = set()

    def __call__(self, ptr):
        if ptr is None:
            return None
        if ptr in self.done:
            return self.done[ptr]
        bundle, pid = ptr
        env = load_bundle(bundle)
        for o in env.objects:
            if o.path_id == pid and o.type.name == "Texture2D":
                tex = o.read()
                try:
                    img = tex.image
                except Exception as e:
                    self.fails.add(tex.m_Name)
                    print(f"  TEXFAIL {tex.m_Name}: {type(e).__name__}", flush=True)
                    self.done[ptr] = None
                    return None
                safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", tex.m_Name or "tex")
                fn = f"{safe}_{pid % 100000}.png"
                path = os.path.join(self.outdir, fn)
                os.makedirs(self.outdir, exist_ok=True)
                img.save(path)
                self.sizes[ptr] = img.size
                rel = os.path.relpath(path, WORK).replace("\\", "/")
                self.done[ptr] = rel
                return rel
        self.done[ptr] = None
        return None


def main():
    filt = sys.argv[1] if len(sys.argv) > 1 else None
    with open(os.path.join(DUMP, "index.json"), encoding="utf-8") as fh:
        idx = json.load(fh)
    cab_map = idx["cab_map"]
    containers = idx["containers"]

    exporter = TexExporter(os.path.join(TEXDIR, "shared"))
    collections = {}  # (bundle,pid) -> Collection

    def get_collection(ptr):
        if ptr not in collections:
            bundle, pid = ptr
            env = load_bundle(bundle)
            data = None
            gname = None
            for o in env.objects:
                if o.path_id == pid and o.type.name == "MonoBehaviour":
                    d = o.read_typetree()
                    if "spriteDefinitions" not in d:
                        return None
                    data = d
                    gp = (d.get("m_GameObject") or {}).get("m_PathID", 0)
                    for key, v in containers.get(bundle, {}).items():
                        if v["pid"] == gp and v["fid"] == 0:
                            gname = os.path.basename(key)
                            break
                    break
            if data is None:
                return None
            coll = Collection(bundle, pid, data, gname or "?")
            coll.resolve_materials(cab_map, exporter)
            collections[ptr] = coll
        return collections[ptr]

    os.makedirs(os.path.join(DUMP, "units"), exist_ok=True)
    anim_bundles = sorted(b for b in containers if b.startswith("tk2danimations"))
    units_done, units_skip = 0, 0
    t0 = time.time()
    for abn in anim_bundles:
        env = load_bundle(abn)
        # map GameObject pathID -> unit name from container
        gonames = {}
        for key, v in containers[abn].items():
            if v["fid"] == 0 and key.endswith(".prefab"):
                gonames[v["pid"]] = os.path.basename(key)[:-7]
        goassets = {}
        for key, v in containers[abn].items():
            if v["fid"] == 0 and key.endswith(".prefab"):
                goassets[v["pid"]] = key
        for o in env.objects:
            if o.type.name != "MonoBehaviour":
                continue
            try:
                d = o.read_typetree()
            except Exception:
                continue
            if "clips" not in d:
                continue
            gp = (d.get("m_GameObject") or {}).get("m_PathID", 0)
            unit = gonames.get(gp) or os.path.basename(d.get("m_Name") or "unknown")
            if filt and filt.lower() not in unit.lower():
                continue
            clips_out = []
            coll_ptrs = set()
            for clip in d["clips"]:
                frames_out = []
                for fr in clip.get("frames") or []:
                    p = fr.get("spriteCollection") or {}
                    fid, pid = p.get("m_FileID", 0), p.get("m_PathID", 0)
                    if pid == 0:
                        frames_out.append({"coll": None, "spriteId": -1,
                                           "event": fr.get("eventInfo") or None,
                                           "eventInt": fr.get("eventInt", 0)})
                        continue
                    ptr = (None, pid) if fid == 0 else resolve_ptr(cab_map, abn, fid, pid)
                    ptr = (abn, ptr[1]) if ptr[0] is None else ptr
                    coll_ptrs.add(ptr)
                    frames_out.append({
                        "coll": f"{ptr[0]}#{ptr[1]}",
                        "spriteId": fr.get("spriteId", -1),
                        "event": fr.get("eventInfo") or None,
                        "eventInt": fr.get("eventInt", 0),
                    })
                clips_out.append({
                    "name": clip.get("name"),
                    "fps": clip.get("fps", 12.0),
                    "wrapMode": clip.get("wrapMode", 0),
                    "loopStart": clip.get("loopStart", 0),
                    "frames": frames_out,
                })
            if not clips_out:
                units_skip += 1
                continue
            unit_json = {"name": unit, "animBundle": abn, "assetPath": goassets.get(gp, ""),
                         "clips": clips_out, "collections": []}
            for ptr in sorted(coll_ptrs):
                coll = get_collection(ptr)
                if coll is None:
                    print(f"  COLLFAIL {ptr}")
                    continue
                key = f"{ptr[0]}#{ptr[1]}"
                unit_json["collections"].append({
                    "key": key,
                    "name": coll.name,
                    "premultiplied": coll.premult,
                    "textures": coll.textures,
                    "texSizes": coll.tex_sizes,
                    "sprites": coll.sprites(),
                })
            safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", unit)
            outp = os.path.join(DUMP, "units", f"{safe}.json")
            n = 2
            while os.path.exists(outp):
                with open(outp, encoding="utf-8") as fh:
                    prev = json.load(fh)
                if prev.get("animBundle") == abn and abs(len(prev.get("clips") or []) - len(clips_out)) <= 0:
                    outp = None
                    break
                outp = os.path.join(DUMP, "units", f"{safe}_{n}.json")
                n += 1
            if outp:
                with open(outp, "w", encoding="utf-8") as fh:
                    json.dump(unit_json, fh, ensure_ascii=False)
            units_done += 1
        _env_cache.pop(abn, None)  # free memory
    print(f"DONE {units_done} units, {units_skip} skipped, {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
