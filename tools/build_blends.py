# -*- coding: utf-8 -*-
"""Build one .blend per Silksong tk2d unit: sprite meshes + visibility animations.

Run: blender.exe --background --python build_blends.py
Every animation clip becomes an Action; sprite visibility (hide_viewport/hide_render)
is keyframed at 60fps, mirroring tk2d frame-swap animation. Looping clips are baked
twice and marked cyclic. Atlas textures are packed into each .blend.
"""
import glob
import json
import math
import os

import bpy

WORK = r"E:\blender\丝之歌"
UNITS = os.path.join(WORK, "dump", "units")
OUT = os.path.join(WORK, "blend")
BAKE_FPS = 60
WRAP_LABELS = {0: "Default", 1: "Loop", 2: "Once", 3: "PingPong",
               4: "Forward", 5: "Reverse", 6: "LoopSection", 7: "PingPongSection"}
LOOPY_WRAPS = (1, 4, 6)  # wrap modes that loop


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_image(rel, cache):
    if rel in cache:
        return cache[rel]
    img = bpy.data.images.load(os.path.join(WORK, rel), check_existing=False)
    img.pack()
    cache[rel] = img
    return img


def get_material(coll_name, rel, cache):
    if rel in cache:
        return cache[rel]
    mat = bpy.data.materials.new("MAT_" + coll_name.strip()[:20] + "_" + os.path.basename(rel)[:16])
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    outn = nt.nodes["Material Output"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = get_image(rel, cache["images"])
    tex.interpolation = "Linear"
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(em.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], outn.inputs["Surface"])
    try:
        mat.blend_method = "BLEND"
    except Exception:
        pass
    try:
        mat.surface_render_method = "DITHERED"
    except Exception:
        pass
    cache[rel] = mat
    return mat


def build_mesh(name, spr, tex_size):
    verts = [(p["x"], -p["z"], p["y"]) for p in spr["positions"]]
    tris = []
    idx = spr["indices"]
    for i in range(0, len(idx), 3):
        a, b, c = idx[i], idx[i + 1], idx[i + 2]
        ax, ay, az = verts[a]
        bx, by, bz = verts[b]
        cx, cy, cz = verts[c]
        nx = (by - ay) * (cz - az) - (bz - az) * (cy - ay)
        ny = (bz - az) * (cx - ax) - (bx - ax) * (cz - az)
        nz = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if ny > 0:  # want normal facing -Y (front view)
            tris.append((a, c, b))
        else:
            tris.append((a, b, c))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], tris)
    uvl = me.uv_layers.new(name="UVMap")
    # this game's tk2d stores atlas uvs already normalized (0-1, y-up)
    uvs = spr.get("uvs") or []
    for loop in me.loops:
        u = uvs[loop.vertex_index]
        uvl.data[loop.index].uv = (u["x"], u["y"])
    me.update()
    return me


def clip_frames(clip):
    """Return list of (blender_frame, (coll_idx, sprite_idx) or None) for all loops."""
    fps = float(clip.get("fps") or 12.0)
    frames = clip["frames"]
    t = 0.0
    seq = []
    for f in frames:
        bf = int(round(t * BAKE_FPS)) + 1
        if seq and bf <= seq[-1][0]:
            bf = seq[-1][0] + 1
        coll = f.get("coll")
        sid = f.get("spriteId", -1)
        if coll is None or sid < 0:
            seq.append((bf, None))
        else:
            seq.append((bf, (coll, sid)))
        t += 1.0 / fps
    wrap = clip.get("wrapMode", 0)
    if wrap in LOOPY_WRAPS and seq:
        reps = 2
        base = [x[0] for x in seq]
        span = base[-1] - base[0] + 1 if len(base) > 1 else 1
        out = list(seq)
        for r in range(1, reps):
            out.extend((bf + r * span, st) for bf, st in seq)
        return out, wrap
    return seq, wrap


def transitions(seq):
    """seq -> [(bf, old_st, new_st)] state-change list."""
    states = []
    prev = None
    for bf, cur in seq:
        if cur != prev:
            states.append((bf, prev, cur))
            prev = cur
    return states


def make_slot(act, st, sprite_obj, slots):
    if st is None or st in slots:
        return
    obj = sprite_obj.get(st)
    if obj is None:
        return
    slot = act.slots.new(id_type="OBJECT", name=obj.name)
    ad = obj.animation_data_create()
    ad.action = act
    ad.action_slot = slot
    slots[st] = slot


def set_constant(act):
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


def build_action(name, seq, wrap, sprite_obj):
    """seq: [(bf, (collKey, spriteId)|None)] with collKey string from json.
    Returns (action, {spriteKey: slot})."""
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    slots = {}
    states = transitions(seq)
    for bf, old, new in states:
        for st in {old, new}:
            make_slot(act, st, sprite_obj, slots)
    # pin every involved sprite to its initial state at the action's first frame
    first_bf = seq[0][0]
    first_st = seq[0][1]
    for st, obj in ((s, sprite_obj[s]) for s in slots if s in sprite_obj):
        obj.animation_data.action_slot = slots[st]
        hidden = st != first_st
        obj.hide_viewport = hidden
        obj.hide_render = hidden
        obj.keyframe_insert("hide_viewport", frame=first_bf)
        obj.keyframe_insert("hide_render", frame=first_bf)
    # emit keys on transitions: turn old off, turn new on
    on = None
    for bf, old, new in states:
        if on is not None:
            _key(slots, sprite_obj, on, bf, True)
            on = None
        if new is not None:
            _key(slots, sprite_obj, new, bf, False)
            on = new
    set_constant(act)
    first = seq[0][0]
    last = seq[-1][0]
    act.frame_start = first
    act.frame_end = last if wrap in LOOPY_WRAPS else last + 2
    if wrap in LOOPY_WRAPS:
        try:
            act.use_cyclic = True
        except Exception:
            pass
    return act, slots


def build_master(name, clips_seq, sprite_obj):
    """Concatenate every clip onto one timeline.
    clips_seq: [(clip_name, seq, wrap)]. Returns (action, [(name, s, e)])."""
    act = bpy.data.actions.new(name)
    slots = {}
    gframe = 1
    ranges = []
    on = None
    for cname, seq, wrap in clips_seq:
        start = gframe
        span = seq[-1][0] - seq[0][0] + 1
        for bf, old, new in transitions(seq):
            g = start + bf - 1
            for st in {old, new}:
                make_slot(act, st, sprite_obj, slots)
            if on is not None and on != new:
                _key(slots, sprite_obj, on, g, True)
                on = None
            if new is not None and new != on:
                _key(slots, sprite_obj, new, g, False)
                on = new
        gframe = start + span + 1  # 1-frame hold gap between clips
        ranges.append((cname, start, gframe - 1))
    # pin every involved sprite at global frame 1 so pre-clip extrapolation is hidden
    t0 = transitions(clips_seq[0][1]) if clips_seq else []
    first_visible = t0[0][2] if t0 else None
    for st, obj in ((s, sprite_obj[s]) for s in slots if s in sprite_obj):
        obj.animation_data.action_slot = slots[st]
        hidden = st != first_visible
        obj.hide_viewport = hidden
        obj.hide_render = hidden
        obj.keyframe_insert("hide_viewport", frame=1)
        obj.keyframe_insert("hide_render", frame=1)
    set_constant(act)
    act.frame_start = 1
    act.frame_end = gframe - 1
    return act, ranges


def _key(slots, sprite_obj, st, bf, hide):
    obj = sprite_obj.get(st)
    if obj is None:
        return
    obj.animation_data.action_slot = slots[st]
    obj.hide_viewport = hide
    obj.hide_render = hide
    obj.keyframe_insert("hide_viewport", frame=bf)
    obj.keyframe_insert("hide_render", frame=bf)


def build_unit(json_path):
    d = json.load(open(json_path, encoding="utf-8"))
    name = d["name"]
    reset()
    scene = bpy.context.scene
    scene.render.fps = BAKE_FPS
    try:
        scene.view_settings.view_transform = "Standard"
    except Exception:
        pass
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    root["assetPath"] = d.get("assetPath", "")
    root["animBundle"] = d.get("animBundle", "")
    cache = {"images": {}, "mats": {}}
    multi = len(d["collections"]) > 1
    sprite_obj = {}
    sprite_names = []
    for ci, coll in enumerate(d["collections"]):
        cname = (coll.get("name") or f"coll{ci}").replace(" Cln.prefab", "")
        for si, spr in enumerate(coll["sprites"]):
            key = (coll["key"], si)
            base = spr.get("name") or f"spr{si}"
            obj_name = f"c{ci}_{base}" if multi else base
            if spr.get("complex") or not spr.get("positions") or not spr.get("indices"):
                continue
            matid = spr.get("materialId", 0) or 0
            tsz = coll.get("texSizes")[matid] if coll.get("texSizes") else None
            me = build_mesh("M_" + obj_name, spr, tsz)
            obj = bpy.data.objects.new(obj_name, me)
            obj.parent = root
            obj.hide_viewport = True
            obj.hide_render = True
            rel = coll["textures"][matid] if coll.get("textures") else None
            if rel:
                obj.data.materials.append(get_material(cname, rel, cache))
            scene.collection.objects.link(obj)
            sprite_obj[key] = obj
            sprite_names.append((key, obj_name))
    actions = []
    clips_seq = []
    for clip in d["clips"]:
        seq, wrap = clip_frames(clip)
        if not seq:
            continue
        act, slots = build_action(clip["name"], seq, wrap, sprite_obj)
        actions.append((clip, act, seq, wrap))
        clips_seq.append((clip["name"], seq, wrap))
    # master timeline: all clips concatenated; every object bound to it
    if clips_seq:
        master_act, ranges = build_master(name + " - all clips", clips_seq, sprite_obj)
    else:
        master_act, ranges = None, []
    # objects never involved in any animation: force hidden static
    involved = set()
    if master_act:
        for layer in master_act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    involved.add(bag.slot.identifier)
    for key, obj in sprite_obj.items():
        ad = obj.animation_data
        if master_act is None or ad is None or ad.action is not master_act:
            obj.hide_viewport = True
            obj.hide_render = True
    scene.frame_start = 1
    scene.frame_end = int(master_act.frame_end) if master_act else 1
    # metadata text
    txt = bpy.data.texts.new(name + " — clips")
    txt.write(f"Silksong tk2d unit: {name}\n")
    txt.write(f"source: {d.get('assetPath','')} [{d.get('animBundle','')}]\n")
    txt.write(f"sprites: {len(sprite_obj)}  blender fps: {BAKE_FPS}\n")
    txt.write(f"master action '{master_act.name}': frames 1-{master_act.frame_end}\n\n"
              if master_act else "no animation clips\n\n")
    for (cname, s, e) in ranges:
        txt.write(f"{cname}: {s}-{e}\n")
    txt.write("\nper-clip actions are also stored (one Action each).\n")
    root["clips_json"] = json.dumps(
        [{"name": c["name"], "fps": c.get("fps"), "wrapMode": c.get("wrapMode"),
          "frames": len(c["frames"]), "wrap": WRAP_LABELS.get(c.get("wrapMode", 0)),
          "master": [r[1], r[2]]}
         for c, r in zip([a[0] for a in actions], ranges)],
        ensure_ascii=False)
    # save
    ap = d.get("assetPath", "")
    parts = ap.split("/")
    cat = parts[2] if len(parts) > 3 else "(root)"
    if cat in ("Hornet Enemies", "Enemies", "Bosses"):
        sub = "怪物"
    elif cat in ("Hornet NPCs", "NPC"):
        sub = "NPC"
    else:
        sub = "其他"
    outdir = os.path.join(OUT, sub)
    os.makedirs(outdir, exist_ok=True)
    safe = os.path.splitext(os.path.basename(json_path))[0]
    outp = os.path.join(outdir, safe + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=outp, compress=True)
    return outp, len(sprite_obj), len(actions)


def main():
    import sys
    argv = sys.argv
    filt = ""
    if "--" in argv:
        rest = argv[argv.index("--") + 1:]
        if rest:
            filt = rest[0]
    pattern = os.path.join(UNITS, f"*{filt}*.json") if filt else os.path.join(UNITS, "*.json")
    files = sorted(glob.glob(pattern))
    print(f"building {len(files)} units (filter={filt!r})", flush=True)
    ok = fail = 0
    for i, fp in enumerate(files):
        try:
            outp, ns, na = build_unit(fp)
            ok += 1
            if i % 20 == 0 or i == len(files) - 1:
                print(f"[{i+1}/{len(files)}] {os.path.basename(outp)} sprites={ns} actions={na}", flush=True)
        except Exception as e:
            fail += 1
            import traceback
            print("FAIL", os.path.basename(fp), type(e).__name__, str(e)[:200], flush=True)
            traceback.print_exc()
            reset()
    print(f"DONE ok={ok} fail={fail}", flush=True)


if __name__ == "__main__":
    main()
